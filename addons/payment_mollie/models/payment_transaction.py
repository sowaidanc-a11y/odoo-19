# Part of Odoo. See LICENSE file for full copyright and licensing details.

from werkzeug.urls import url_decode, url_parse

from odoo import _, api, models
from odoo.exceptions import ValidationError
from odoo.tools import urls

from odoo.addons.payment.const import CURRENCY_MINOR_UNITS
from odoo.addons.payment.logging import get_payment_logger
from odoo.addons.payment_mollie import const
from odoo.addons.payment_mollie.controllers.main import MollieController

_logger = get_payment_logger(__name__)


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    def _get_specific_rendering_values(self, processing_values):
        """ Override of payment to return Mollie-specific rendering values.

        Note: self.ensure_one() from `_get_processing_values`

        :param dict processing_values: The generic and specific processing values of the transaction
        :return: The dict of provider-specific rendering values
        :rtype: dict
        """
        if self.provider_code != 'mollie':
            return super()._get_specific_rendering_values(processing_values)

        payload = self._mollie_prepare_payment_request_payload(processing_values)
        try:
            payment_data = self._send_api_request('POST', '/payments', json=payload)
        except ValidationError as error:
            self._set_error(str(error))
            return {}

        # The provider reference is set now to allow fetching the payment status after redirection
        self.provider_reference = payment_data.get('id')

        # Extract the checkout URL from the payment data and add it with its query parameters to the
        # rendering values. Passing the query parameters separately is necessary to prevent them
        # from being stripped off when redirecting the user to the checkout URL, which can happen
        # when only one payment method is enabled on Mollie and query parameters are provided.
        checkout_url = payment_data['_links']['checkout']['href']
        parsed_url = url_parse(checkout_url)
        url_params = url_decode(parsed_url.query)
        return {'api_url': checkout_url, 'url_params': url_params}

    def _mollie_prepare_payment_request_payload(self, processing_values=None):
        """ Create the payload for the payment request based on the transaction values.

        :return: The request payload
        :rtype: dict
        """
        user_lang = self.env.context.get('lang')
        base_url = self.provider_id.get_base_url()
        redirect_url = urls.urljoin(base_url, MollieController._return_url)
        webhook_url = urls.urljoin(base_url, MollieController._webhook_url)
        decimal_places = CURRENCY_MINOR_UNITS.get(
            self.currency_id.name, self.currency_id.decimal_places
        )

        payload = {
            'description': self.reference,
            'amount': {
                'currency': self.currency_id.name,
                'value': f"{self.amount:.{decimal_places}f}",
            },
            'locale': user_lang if user_lang in const.SUPPORTED_LOCALES else 'en_US',
            'method': [const.PAYMENT_METHODS_MAPPING.get(
                self.payment_method_code, self.payment_method_code
            )],
            # Since Mollie does not provide the transaction reference when returning from
            # redirection, we include it in the redirect URL to be able to match the transaction.
            'redirectUrl': f'{redirect_url}?ref={self.reference}',
            'webhookUrl': f'{webhook_url}?ref={self.reference}',
        }

        save_token = bool(processing_values and processing_values.get('should_tokenize'))
        self.tokenize = save_token

        if self.token_id:
            payload['sequenceType'] = 'recurring'
            customer_id = self._mollie_get_or_create_customer(silent=True)
            if customer_id:
                payload['customerId'] = customer_id
            payload['mandateId'] = self.token_id.provider_ref

        elif save_token:
            payload['sequenceType'] = 'first'
            payload['customerId'] = self._mollie_get_or_create_customer()

        else:
            payload['sequenceType'] = 'oneoff'

        return payload

    def _send_payment_request(self):
        """Override of `payment` to send a payment request to Mollie."""
        if self.provider_code != 'mollie':
            return super()._send_payment_request()

        payload = self._mollie_prepare_payment_request_payload()
        payload.pop('method')
        try:
            payment_data = self._send_api_request('POST', '/payments', json=payload)
        except ValidationError as error:
            self._set_error(str(error))
        else:
            self._process('mollie', payment_data)

    @api.model
    def _extract_reference(self, provider_code, payment_data):
        """Override of `payment` to extract the reference from the payment data."""
        if provider_code != 'mollie':
            return super()._extract_reference(provider_code, payment_data)
        return payment_data.get('ref')

    def _extract_amount_data(self, payment_data):
        """Override of `payment` to extract the amount and currency from the payment data."""
        if self.provider_code != 'mollie':
            return super()._extract_amount_data(payment_data)

        amount_data = payment_data.get('amount', {})
        amount = amount_data.get('value')
        currency_code = amount_data.get('currency')
        return {
            'amount': float(amount),
            'currency_code': currency_code,
        }

    def _apply_updates(self, payment_data):
        """Override of `payment` to update the transaction based on the payment data."""
        if self.provider_code != 'mollie':
            super()._apply_updates(payment_data)
            return

        # Update the payment method.
        payment_method_type = payment_data.get('method', '')
        if payment_method_type == 'creditcard':
            payment_method_type = payment_data.get('details', {}).get('cardLabel', '').lower()
        payment_method = self.env['payment.method']._get_from_code(
            payment_method_type, mapping=const.PAYMENT_METHODS_MAPPING
        )
        self.payment_method_id = payment_method or self.payment_method_id

        # Update the payment state.
        payment_status = payment_data.get('status')
        if payment_status in ('pending', 'open'):
            self._set_pending()
        elif payment_status == 'authorized':
            self._set_authorized()
        elif payment_status == 'paid':
            if not self.token_id and self.tokenize:
                if payment_data.get('mandateId'):
                    self._tokenize(payment_data)
            self._set_done()
        elif payment_status in ['expired', 'canceled', 'failed']:
            self._set_canceled(_("Cancelled payment with status: %s", payment_status))
        else:
            _logger.info(
                "Received data with invalid payment status (%s) for transaction %s.",
                payment_status, self.reference
            )
            self._set_error(_("Received data with invalid payment status: %s.", payment_status))

    def _extract_token_values(self, payment_data):
        """Return dict suitable for creating a payment.token from Mollie payment data."""
        if self.provider_code != 'mollie':
            return super()._extract_token_values(payment_data)

        mandate_id = payment_data.get('mandateId')
        if not mandate_id:
            return {}

        details = payment_data.get('details', {}) or {}
        card_number = details.get('cardNumber')
        payment_details = None
        if card_number:
            payment_details = f"{str(card_number)[-4:]}" if len(str(card_number)) >= 4 else card_number

        token_values = {
            'provider_ref': mandate_id,
        }
        if payment_details:
            token_values['payment_details'] = payment_details

        return token_values

    def _mollie_get_or_create_customer(self, silent=False):
        """Creates or returns a Mollie customer for this partner.

        When the partner model doesn't define mollie_customer_id the function will
        attempt the create call but will not attempt to write it to partner (and logs).
        """
        partner = self.partner_id

        existing = partner.mollie_customer_id
        if existing:
            return existing

        payload = {
            "name": partner.name,
            "email": partner.email,
        }

        try:
            response = self._send_api_request('POST', '/customers', json=payload)
        except Exception as e:
            if silent:
                _logger.debug("Could not create Mollie customer for partner %s: %s", partner.id, e)
                return None
            raise

        customer_id = response.get("id")
        if not customer_id:
            if silent:
                return None
            raise ValidationError(_("Unable to create Mollie customer."))

        try:
            partner.write({'mollie_customer_id': customer_id})
        except Exception as e:
            _logger.warning("Cannot write mollie_customer_id on partner %s: %s", partner.id, e)

        return customer_id
