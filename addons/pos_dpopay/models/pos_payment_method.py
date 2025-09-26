# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models

from .dpopay_request import execute_dpopay_api_request


class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    dpopay_client_id = fields.Char(string='DPO Pay Client ID', help="The Client ID provided by DPO Pay for authenticating requests.")
    dpopay_client_secret = fields.Char(string='DPO Pay Client Secret', help="The Client Secret provided by DPO Pay for secure access. Keep it confidential.")
    dpopay_mid = fields.Char(string='DPO Pay Merchant ID', help="Enter the Merchant ID assigned by DPO Pay (e.g., 123456789012).")
    dpopay_tid = fields.Char(string='DPO Pay Terminal ID', help="Enter the unique Terminal ID (TID) of your DPO Pay POS terminal (e.g., XXXXXXXX).")
    dpopay_allowed_payment_modes = fields.Selection(
        selection=[('card', 'Card'), ('momo', 'Mobile Money')],
        default='card',
        help="Choose allowed payment mode:\nCard - regular card payments\nMobile Money - M-Pesa / Airtel Mobile Money",
    )
    dpopay_chain_id = fields.Char(string='DPO Pay Chain-ID', help="Enter the Chain-ID header value(e.g., DPO-DTM-Testing)")
    dpopay_test_mode = fields.Boolean(string='Enable Test Mode', help="Check this to use DPO Pay's sandbox environment for testing purposes.")
    dpopay_bearer_token = fields.Char(default='Token', help="Bearer token used for authenticating requests. Automatically refreshed when expired.")

    def _get_payment_terminal_selection(self):
        return super()._get_payment_terminal_selection() + [('dpopay', 'DPO Pay')]

    def _is_write_forbidden(self, fields):
        # Allow the modification of these fields even if a pos_session is open
        whitelisted_fields = {'dpopay_bearer_token', 'dpopay_allowed_payment_modes'}
        return super()._is_write_forbidden(fields - whitelisted_fields)

    def _get_transaction_type(self):
        if self.dpopay_allowed_payment_modes == 'momo':
            return 'pushPaymentDpoMomoSale'
        return 'pushPaymentSale'

    def send_dpopay_request(self, data, endpoint):
        if endpoint == 'start-transaction':
            data['transactionType'] = self._get_transaction_type()
        return execute_dpopay_api_request(self, data, endpoint)
