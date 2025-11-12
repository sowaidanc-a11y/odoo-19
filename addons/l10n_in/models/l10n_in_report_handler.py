from odoo import models


class AccountReport(models.Model):
    _inherit = 'account.report'

    def _init_options_buttons(self, options, previous_options):
        super()._init_options_buttons(options, previous_options)
        company = self.env.company
        generic_report_id = self.env.ref('account.generic_tax_report').id

        # Remove 'Returns' button from generic report for indian company
        if company.country_id.code == 'IN' and self.id == generic_report_id and not self.root_report_id:
            options['buttons'] = [
                button for button in options['buttons']
                if button.get('action') != 'action_open_returns'
            ]

    def _is_available_for(self, options):
        reports = self
        in_companies = self.env.companies.filtered(lambda company : company.country_id.code == 'IN')
        if in_companies:
            for report in self:
                external_id = report.get_external_id().get(report.id)
                if (
                    (external_id == 'l10n_in.tcs_report' and not any(company.l10n_in_tcs_feature for company in in_companies))
                    or (external_id == 'l10n_in.tds_report' and not any(company.l10n_in_tds_feature for company in in_companies))
                ):
                    reports -= report
        return super(AccountReport, reports)._is_available_for(options)
