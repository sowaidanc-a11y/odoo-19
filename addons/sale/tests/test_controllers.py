# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger
from odoo.http import request

from odoo.addons.base.tests.common import BaseUsersCommon, HttpCaseWithUserPortal
from odoo.addons.sale.tests.common import SaleCommon
from odoo.addons.payment.tests.common import PaymentCommon

from unittest.mock import patch, MagicMock


@tagged('post_install', '-at_install')
class TestAccessRightsControllers(BaseUsersCommon, HttpCase, SaleCommon):

    @mute_logger('odoo.addons.base.models.ir_model', 'odoo.addons.base.models.ir_rule')
    def test_access_controller(self):
        private_so = self.sale_order
        portal_so = self.sale_order.copy()
        portal_so.message_subscribe(self.user_portal.partner_id.ids)

        portal_so._portal_ensure_token()
        token = portal_so.access_token

        self.authenticate(None, None)

        # Test public user can't print an order without a token
        req = self.url_open(
            url='/my/orders/%s?report_type=pdf' % portal_so.id,
            allow_redirects=False,
        )
        self.assertEqual(req.status_code, 303)

        # or with a random token
        req = self.url_open(
            url='/my/orders/%s?access_token=%s&report_type=pdf' % (
                portal_so.id,
                "foo",
            ),
            allow_redirects=False,
        )
        self.assertEqual(req.status_code, 303)

        # but works fine with the right token
        req = self.url_open(
            url='/my/orders/%s?access_token=%s&report_type=pdf' % (
                portal_so.id,
                token,
            ),
            allow_redirects=False,
        )
        self.assertEqual(req.status_code, 200)

        self.authenticate(self.user_portal.login, self.user_portal.login)

        # do not need the token when logged in
        req = self.url_open(
            url='/my/orders/%s?report_type=pdf' % portal_so.id,
            allow_redirects=False,
        )
        self.assertEqual(req.status_code, 200)

        # but still can't access another order
        req = self.url_open(
            url='/my/orders/%s?report_type=pdf' % private_so.id,
            allow_redirects=False,
        )
        self.assertEqual(req.status_code, 303)


@tagged('post_install', '-at_install')
class TestSalesControllers(BaseUsersCommon, HttpCase, SaleCommon):
    def test_sales_portal_report(self):
        portal_so = self.sale_order.copy()
        portal_so.message_subscribe(self.user_portal.partner_id.ids)

        self.authenticate(None, None)

        req = self.url_open(portal_so.get_portal_url(report_type='pdf'), allow_redirects=False)
        self.assertEqual(req.status_code, 200)
        self.assertEqual(req.headers['content-disposition'], f"inline; filename*=UTF-8''Quotation-{portal_so.name}.pdf")

        req = self.url_open(portal_so.get_portal_url(report_type='pdf', download=True), allow_redirects=False)
        self.assertEqual(req.status_code, 200)
        self.assertEqual(req.headers['content-disposition'], f"attachment; filename*=UTF-8''Quotation-{portal_so.name}.pdf")


@tagged('post_install', '-at_install')
class TestSaleSignature(HttpCaseWithUserPortal):

    def test_01_portal_sale_signature_tour(self):
        """The goal of this test is to make sure the portal user can sign SO."""

        portal_user_partner = self.partner_portal
        # create a SO to be signed
        sales_order = self.env['sale.order'].create({
            'name': 'test SO',
            'partner_id': portal_user_partner.id,
            'state': 'sent',
            'require_payment': False,
        })
        self.env['sale.order.line'].create({
            'order_id': sales_order.id,
            'product_id': self.env['product.product'].create({'name': 'A product'}).id,
        })

        # must be sent to the user so he can see it
        email_act = sales_order.action_quotation_send()
        email_ctx = email_act.get('context', {})
        sales_order.with_context(**email_ctx).message_post_with_source(
            self.env['mail.template'].browse(email_ctx.get('default_template_id')),
            subtype_xmlid='mail.mt_comment',
        )

        self.start_tour("/", 'sale_signature', login="portal")


@tagged('post_install', '-at_install', 'portal_order_page_fix')
class TestPaymentVisibilityPatchController(HttpCaseWithUserPortal, PaymentCommon):

    def setUp(self):
        super().setUp()

        self.website_portal = self.env['website'].get_current_website()
        self.website_shop = self.env['website'].create({'name': "Shop Website"})

        config_parameter = self.env['ir.config_parameter']
        base_url = config_parameter.sudo().get_param('web.base.url')
        self.website_portal.write({'domain': base_url})

        self.visible_provider = self.env['payment.provider'].sudo().search([
            ('name', '=', "Dummy Provider")
        ])
        self.restricted_provider = self.env['payment.provider'].sudo().search([
            ('name', '=', 'Demo')
        ])
        self.restricted_provider.write({'state': 'test'})

        self.manual_so = self.env['sale.order'].create({
            'partner_id': self.user_portal.partner_id.id,
            'state': 'sent',
            'amount_total': 100.0,
            'require_payment': True,
            'is_expired': False,
            'amount_paid': 0.0
        })
        self.manual_so._portal_ensure_token()

        self.controller_path = 'odoo.addons.sale.controllers.portal.CustomerPortal._get_payment_values'

    def test_payment_provider_visibility_with_portal(self):
        """
        Verify the payments providers enabled for a particular website are not visible on the other websites when accessing the portal.
        """
        self.authenticate(self.user_portal.login, self.user_portal.login)

        url_so = self.manual_so.get_portal_url()
        url_portal = f"{self.website_portal.domain}{url_so}"

        def _get_payment_values_side_effect(self_instance, order_sudo, downpayment=False, **kw):

            partner_sudo = self.partner_portal
            company = order_sudo.company_id
            if downpayment:
                amount = order_sudo._get_prepayment_required_amount()
            else:
                amount = order_sudo.amount_total - order_sudo.amount_paid
            currency = order_sudo.currency_id

            providers_sudo = request.env['payment.provider'].sudo()._get_compatible_providers(
                company.id,
                partner_sudo.id,
                amount,
                currency_id=currency.id,
                sale_order_id=order_sudo.id,
                **kw,
            )

            self_instance.assertIn(
                self_instance.visible_provider.id,
                providers_sudo.mapped('id'),
                "The visible provider should be visible."
            )

            self_instance.assertNotIn(
                self_instance.restricted_provider.id,
                providers_sudo.mapped('id'),
                "The restricted provider shouldn't be visible."
            )

            payment_context = {
                'amount': amount,
                'currency': currency,
                'partner_id': partner_sudo.id,
                'providers_sudo': providers_sudo,
                'transaction_route': order_sudo.get_portal_url(suffix='/transaction'),
                'landing_route': order_sudo.get_portal_url(),
                'access_token': order_sudo._portal_ensure_token(),
            }
            return {
                **payment_context,
            }

        with patch(self.controller_path, side_effect=lambda *args, **kwargs: _get_payment_values_side_effect(self, *args, **kwargs), new_callable=MagicMock) as mock_get_payment_values:
            self.manual_so.amount_total = 100.0
            self.restricted_provider.write({'website_id': self.website_shop.id})
            self.visible_provider.write({'website_id': self.website_portal.id})

            self.url_open(
                url_portal,
                allow_redirects=True
            )
            mock_get_payment_values.assert_called_once()
