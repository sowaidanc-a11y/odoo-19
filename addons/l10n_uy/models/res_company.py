# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models


class ResCompany(models.Model):

    _inherit = 'res.company'

    def _localization_use_documents(self):
        """ Uruguayan localization use documents """
        self.ensure_one()
        if template_code := self.env.context.get('template_code'):
            return template_code == 'uy' or super()._localization_use_documents()
        return self.account_fiscal_country_id.code == "UY" or super()._localization_use_documents()
