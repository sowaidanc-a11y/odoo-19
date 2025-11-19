import base64
import logging
from datetime import datetime
from xml.dom.minidom import parseString
from odoo import models, fields, _
from odoo.tools import float_repr, float_is_zero, file_open, xml_utils
from odoo.exceptions import UserError
from ..models.l10n_pl_ksef_api import KsefApiService

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    ksef_status = fields.Selection([
        ('to_send', 'To Send'),
        ('sent', 'Sent (In Progress)'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ], string='KSeF Status', default='to_send', readonly=True, copy=False)

    l10n_pl_move_reference_number = fields.Char(string='KSeF Invoice Reference Number', readonly=True)
    l10n_pl_session_reference_number = fields.Char(string='KSeF Session ID', readonly=True, copy=False, help="The session ID for the current asynchronous request.")
    show_fa3_button = fields.Boolean(compute="_compute_show_fa3_button")

    def _check_mandatory_fields(self):
        errors = []
        company = self.company_id
        if not company.vat:
            errors.append(_("You must have a VAT number to be able to issue e-invoices\n"))
        if not company.country_id or not company.street and not company.city and not company.zip:
            errors.append(_("Please complete the address of your company\n"))
        return errors

    def _compute_show_fa3_button(self):
        for move in self:
            move.show_fa3_button = (
                    move.move_type == 'out_invoice'
                    and move.company_id.country_id.code == 'PL'
                    and move.state == 'posted'
            )

    def _l10n_pl_ksef_get_xml_values(self):
        """
        Prepares a dictionary of values to be passed to the QWeb template.
        """
        self.ensure_one()

        def format_monetary(amount):
            return float_repr(amount, 2)

        def get_vat_number(vat):
            if vat[:2].isdecimal():
                return vat.replace(' ', '')
            return vat[2:].replace(' ', '')

        def get_vat_country(vat):
            if not vat or vat[:2].isdecimal():
                return False
            return vat[:2].upper()

        def get_amounts_from_tag(tax_tag_string):
            if 'OSS' in tax_tag_string:
                oss_tag = self.env['account.account.tag'].search([('name', '=', 'OSS'), ('applicability', '=', 'taxes')])
                return - sum(
                    self.line_ids.filtered(lambda line: any(tag in oss_tag for tag in line.tax_tag_ids) and (
                        line.tax_ids if 'Base in tax_tag_string' else not line.tax_ids
                    )).mapped('amount_currency'))
            else:
                tax_tags = self.env['account.account.tag']._get_tax_tags(tax_tag_string, self.env.ref('base.pl').id)
                return - sum(self.line_ids.filtered(lambda line: any(tag in tax_tags for tag in line.tax_tag_ids)).mapped('amount_currency'))

        def get_amounts_from_tag_in_PLN_currency(tax_group_id):
            conversion_line = self.invoice_line_ids.sorted(lambda l: abs(l.balance), reverse=True)[0] if self.invoice_line_ids else None
            conversion_rate = abs(conversion_line.balance / conversion_line.amount_currency) if self.currency_id != polish_currency and conversion_line else 1

            tax_amount_currency = get_amounts_from_tag(tax_group_id) * conversion_rate
            return tax_amount_currency

        polish_currency = self.env.ref('base.PLN')
        invoice_lines_vals = []
        for index, line in enumerate(self.invoice_line_ids, start=1):
            uu_id = f"odo-line-{line.id}"
            invoice_lines_vals.append({
                'NrWierszaFa': index,
                'UU_ID': uu_id,
                'P_7': line.name,
                'P_8A': line.product_uom_id.name or 'szt.',
                'P_8B': line.quantity,
                'P_9A': format_monetary(line.price_unit),
                'P_11': format_monetary(line.price_subtotal),
                'P_12': str(int(line.tax_ids[0].amount)) if line.tax_ids and line.tax_ids[0].amount_type == 'percent' else "zw",
            })

        tax_summary_vals = {}
        for group in self.tax_totals.get('groups_by_subtotal', {}).values():
            tax_rate_str = str(int(group['tax_group_amount_type'] == 'percent' and group['tax_group_amount'] or 0))
            tax_summary_vals[tax_rate_str] = {
                'net': format_monetary(group['tax_group_base_amount']),
                'tax': format_monetary(group['tax_group_amount']),
            }

        return {
            'invoice': self,
            'DataWytworzeniaFa': datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ'),
            'seller': self.company_id,
            'buyer': self.commercial_partner_id,
            'invoice_lines': invoice_lines_vals,
            'tax_summary_vals': tax_summary_vals,
            'float_repr': float_repr,
            'float_is_zero': float_is_zero,
            'get_vat_country': get_vat_country,
            'get_vat_number': get_vat_number,
            'get_amounts_from_tag': get_amounts_from_tag,
            'get_amounts_from_tag_in_PLN_currency': get_amounts_from_tag_in_PLN_currency,
        }

    def _l10n_pl_ksef_render_xml(self):
        """
        Renders the QWeb template with the invoice values to generate the XML content.
        Includes robust error handling and logging.
        """
        self.ensure_one()
        qweb_template = self.env.ref('l10n_pl_edi.fa3_xml_template')
        ksef_values = self._l10n_pl_ksef_get_xml_values()
        xml_content = self.env['ir.qweb']._render(qweb_template.id, ksef_values)

        _logger.info("Successfully rendered KSeF XML for invoice %s.", self.name)
        try:
            with file_open('addons/l10n_pl_edi/data/fa3_schema.xsd', 'rb') as xsd:
                xml_utils._check_with_xsd(xml_content, xsd)
        except Exception as e:
            _logger.error("KSeF XML schema validation failed for invoice %s: %s", self.name, str(e))
            raise

        return xml_content

    def action_download_l10n_pl_ksef_xml(self):
        """
        This is the action called by the button.
        It generates the FA(3) XML, pretty-prints it,
        saves it as an attachment, and returns a download action.
        """
        self.ensure_one()
        xml_content_bytes = self._l10n_pl_ksef_render_xml().encode('utf-8')
        if not xml_content_bytes:
            raise UserError(_("Generated XML content is empty."))

        xml_datas = base64.b64encode(xml_content_bytes).decode('utf-8')
        filename = f"FA3-{self.name.replace('/', '_')}.xml"

        # Search for an existing attachment to update it
        attachment = self.env['ir.attachment'].search([
            ('res_model', '=', 'account.move'),
            ('res_id', '=', self.id),
            ('name', '=', filename),
        ], limit=1)

        if not attachment:
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'res_model': 'account.move',
                'res_id': self.id,
                'datas': xml_datas,
                'description': _('KSeF FA(3) Invoice XML'),
            })
        attachment_id = attachment.id

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment_id}?download=true',
            'target': 'self',
        }

    def action_update_invoice_status(self):
        self.ensure_one()
        if not self.l10n_pl_move_reference_number or not self.l10n_pl_session_reference_number:
            raise UserError(_("This invoice does not have a KSeF Invoice Reference Number or Session ID. It may not have been sent yet."))

        service = KsefApiService(self.company_id)

        # The get_invoice_status method in KsefApiService already handles request exceptions (like 4xx/5xx HTTP errors)
        # and will raise a UserError. Here we handle the business logic of the response content.
        try:
            response = service.get_invoice_status(self.l10n_pl_move_reference_number, self.l10n_pl_session_reference_number)
        except UserError as e:
            # Catch UserErrors from the API call (e.g., connection issues, 404 Not Found)
            self.message_post(body=_("Failed to check KSeF status: %s", str(e)))
            return

        _logger.info("KSeF status check response for move %s: %s", self.name, response)

        status_info = response.get('status', {})
        status_code = status_info.get('code')
        # KSeF API returns description, but let's use the code for mapping
        status_description = status_info.get('description', _("No description provided."))

        new_ksef_status = self.ksef_status
        message_to_user = None

        if status_code == 200:
            new_ksef_status = 'accepted'
            message_to_user = _("KSeF Status: Success (Code: 200). Invoice accepted.")
        elif status_code == 150:
            new_ksef_status = 'sent'
            message_to_user = _("KSeF Status: Processing in progress (Code: 150).")
        elif status_code == 100:
            new_ksef_status = 'sent'
            message_to_user = _("KSeF Status: Invoice accepted for further processing (Code: 100).")
        elif status_code == 405:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 405). Processing canceled.")
        elif status_code == 410:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 410). Incorrect scope of permissions.")
        elif status_code == 415:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 415). It is not possible to send an invoice with an attachment.")
        elif status_code == 430:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 430). Invoice file verification error.")
        elif status_code == 435:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 435). File decryption error.")
        elif status_code == 440:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 440). Duplicate invoice.")
        elif status_code == 450:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Rejected (Code: 450). Invoice document semantics verification error.")
        elif status_code == 500:
            new_ksef_status = 'rejected'
            message_to_user = _("KSeF Status: Error (Code: 500). Unknown error: %s", status_description)
        else:
            message_to_user = _("Received an unknown or unexpected status from KSeF (Code: %(code)s): %(description)s") % {
                'code': status_code,
                'description': status_description,
            }
            _logger.warning("Unknown KSeF status code '%s' for move %s", status_code, self.name)

        self.ksef_status = new_ksef_status

        if message_to_user:
            self.message_post(body=message_to_user)

    def action_get_invoice_UPO(self):
        self.ensure_one()
        if not self.l10n_pl_move_reference_number or not self.l10n_pl_session_reference_number:
            raise UserError(_("This invoice does not have a KSeF Invoice Reference Number or Session ID. It may not have been sent yet."))

        # It's good practice to only allow UPO download for accepted invoices
        if self.ksef_status != 'accepted':
            raise UserError(_("You can only download a UPO for an 'Accepted' invoice. Please update the status first."))

        service = KsefApiService(self.company_id)

        try:
            # This call should return the raw XML content (as bytes or str)
            upo_xml_content = service.get_invoice_upo(self.l10n_pl_move_reference_number, self.l10n_pl_session_reference_number)
        except UserError as e:
            # Handle API errors (e.g., UPO not ready, 404, etc.)
            self.message_post(body=_("Failed to download UPO: %s", str(e)))
            return

        # Ensure content is bytes before base64 encoding
        if isinstance(upo_xml_content, str):
            upo_xml_content_bytes = upo_xml_content.encode('utf-8')
        else:
            # Assumes it's already bytes
            upo_xml_content_bytes = upo_xml_content

        if not upo_xml_content_bytes:
            raise UserError(_("The KSeF service returned empty UPO content."))

        dom = parseString(upo_xml_content_bytes)
        pretty_xml_bytes = dom.toprettyxml(indent="  ", encoding="utf-8")
        upo_datas = base64.b64encode(pretty_xml_bytes)
        _logger.info("Successfully pretty-printed UPO XML for %s", self.name)

        filename = f"UPO-{self.name.replace('/', '_')}.xml"

        # Search for an existing UPO attachment to avoid duplicates
        attachment = self.env['ir.attachment'].search([
            ('res_model', '=', 'account.move'),
            ('res_id', '=', self.id),
            ('name', '=', filename),
        ], limit=1)

        if attachment:
            attachment.write({'datas': upo_datas})
            attachment_id = attachment.id
        else:
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'res_model': 'account.move',
                'res_id': self.id,
                'datas': upo_datas,
                'description': _('KSeF Official Confirmation of Receipt (UPO)'),
            })
            attachment_id = attachment.id

        # Post a message in the chatter to notify the user and keep a record
        self.message_post(
            body=_("The KSeF Official Confirmation of Receipt (UPO) has been downloaded and attached."),
            attachment_ids=[attachment_id]
        )

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def _cron_checks_the_polish_invoice_status(self):
        # TODO: that function is to be configured as the PO preferences
        # get all moves that are in state sent run action_update_invoice_status on all of them
        to_update_moves = self.env['account.move'].search([('ksef_status', '=', 'sent')])
        for move in to_update_moves:
            move.action_update_invoice_status()
