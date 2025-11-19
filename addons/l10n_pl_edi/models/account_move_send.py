import base64

from odoo import models, api, _
from odoo.exceptions import RedirectWarning
from ..models.l10n_pl_ksef_api import KsefApiService


class AccountMoveSend(models.AbstractModel):
    _inherit = 'account.move.send'

    @api.model
    def _get_all_extra_edis(self):
        res = super()._get_all_extra_edis()
        res.update({
            'pl_ksef': {
                'label': _("Send via KSeF (e-Faktura)"),
                'is_applicable': lambda move: (
                    move.company_id.country_code == 'PL'
                    and move.company_id.l10n_pl_edi_mode
                ),
                'help': _('Send the electronic invoice to the Polish National e-Invoicing System (KSeF).'),
            }
        })
        return res

    def _call_web_service_before_invoice_pdf_render(self, invoices_data):
        res = super()._call_web_service_before_invoice_pdf_render(invoices_data)
        invoices_for_ksef = {
            inv: data for inv, data in invoices_data.items()
            if 'pl_ksef' in data.get('extra_edis', {}) and inv.ksef_status == 'to_send'
        }
        if not invoices_for_ksef:
            return res

        moves_for_ksef = self.env['account.move'].union(*invoices_for_ksef.keys())
        companies = moves_for_ksef.company_id
        companies_missing_cert = companies.filtered(lambda c: not c.l10n_pl_edi_certificate)

        if companies_missing_cert:
            action = self.env.ref('l10n_pl_edi.action_l10n_pl_edi_cert_upload_wizard').read()[0]

            missing_company_names = ", ".join(companies_missing_cert.mapped('name'))

            raise RedirectWarning(
                _("Cannot send KSeF e-Invoice. The following company(ies) are missing a KSeF Certificate: %s", missing_company_names),
                action,
                _("Upload Certificate..."),
            )

        company_services = {
            company.id: KsefApiService(company)
            for company in companies
        }

        for service in company_services.values():
            service.open_ksef_session()

        for move, invoice_data in invoices_for_ksef.items():

            xml_content_bytes = move._l10n_pl_ksef_render_xml().encode('utf-8')
            service = company_services[move.company_id.id]
            response_data = service.send_invoice(xml_content_bytes)
            l10n_pl_move_reference_number = response_data.get('referenceNumber')
            l10n_pl_session_reference_number = service.session_data.get('referenceNumber')
            filename = f"FA3-{move.name.replace('/', '_')}.xml"

            # Check for existing attachment
            attachment = self.env['ir.attachment'].search([
                ('res_model', '=', 'account.move'),
                ('res_id', '=', move.id),
                ('name', '=', filename),
            ], limit=1)

            attachment_vals = {
                'name': filename,
                'res_model': 'account.move',
                'res_id': move.id,
                'datas': base64.b64encode(xml_content_bytes).decode('utf-8'),
                'description': _('KSeF Sent Invoice XML'),
            }

            if attachment:
                attachment.write(attachment_vals)
            else:
                self.env['ir.attachment'].create(attachment_vals)

            move.write({
                'ksef_status': 'sent',
                'l10n_pl_move_reference_number': l10n_pl_move_reference_number,
                'l10n_pl_session_reference_number': l10n_pl_session_reference_number
            })
        for service in company_services.values():
            service.close_ksef_session()

        return res
