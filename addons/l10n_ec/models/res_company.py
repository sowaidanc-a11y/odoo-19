from odoo import models


class ResCompany(models.Model):

    _inherit = "res.company"

    def _localization_use_documents(self):
        self.ensure_one()
        if template_code := self.env.context.get('template_code'):
            return template_code == 'ec' or super()._localization_use_documents()
        return self.account_fiscal_country_id.code == "EC" or super(ResCompany, self)._localization_use_documents()
