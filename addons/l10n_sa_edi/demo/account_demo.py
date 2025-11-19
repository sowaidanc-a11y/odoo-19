from odoo import api, models, Command


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    @api.model
    def _onboard_sa_sale_demo_data(self, company):
        sa_sale_journal = self.env['account.journal'].search([('type', '=', 'sale'), ('company_id', '=', company.id)], limit=1)
        sa_sale_journal._l10n_sa_api_onboard_journal('123345')

        demo_invoices = (
            self.with_company(company.id).ref('demo_sa_invoice_1', raise_if_not_found=False)
            + self.with_company(company.id).ref('demo_sa_invoice_2', raise_if_not_found=False)
            + self.with_company(company.id).ref('demo_sa_invoice_3', raise_if_not_found=False)
            + self.with_company(company.id).ref('demo_sa_invoice_4', raise_if_not_found=False)
        )
        for invoice in demo_invoices:
            invoice.update({
                "edi_document_ids": [
                    Command.clear(),
                    *[
                        Command.create({
                            "edi_format_id": edi_format.id,
                            "state": "to_send",
                        })
                        for edi_format in invoice.journal_id.edi_format_ids
                    ],
                ],
            })
            invoice.button_process_edi_web_services()
