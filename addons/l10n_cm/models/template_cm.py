from odoo import models, _
from odoo.addons.account.models.chart_template import template


class AccountChartTemplate(models.AbstractModel):
    _inherit = 'account.chart.template'

    @template('cm')
    def _get_cm_template_data(self):
        return {
            'name': _('SYSCOHADA for Companies'),
            'parent': 'syscohada',
            'code_digits': '6',
        }

    @template('cm', 'res.company')
    def _get_cm_res_company(self):
        company_values = super()._get_syscohada_res_company()
        company_values[self.env.company.id].update(
            {
                'account_fiscal_country_id': 'base.cm',
                'account_sale_tax_id': 'tva_sale_19_25',
                'account_purchase_tax_id': 'tva_purchase_good_19_25',
            }
        )
        return company_values

    @template('cm', 'account.account')
    def _get_cm_account_account(self):
        return self._parse_csv('cm', 'account.account', module='l10n_syscohada')

    @template(model='res.company')
    def _get_res_company(self, template_code):
        data = super()._get_res_company(template_code)
        if template_code == 'cm':
            data[self.env.company.id].update({
                'account_stock_journal_id': 'inventory_valuation',
                'account_stock_valuation_id': 'pcg_382',
            })
        return data

    @template(model='account.account')
    def _get_account_account(self, template_code):
        data = super()._get_account_account(template_code)
        if template_code == 'cm':
            data['pcg_382'].update({
                'account_stock_expense_id': 'pcg_6021',
                'account_stock_variation_id': 'pcg_6032',
            })
        return data
