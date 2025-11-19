# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models


class ResCompany(models.Model):
    _inherit = 'res.company'

    def _localization_use_documents(self):
        # OVERRIDE
        self.ensure_one()
        if template_code := self.env.context.get('template_code'):
            return template_code == 'pe' or super()._localization_use_documents()
        return self.account_fiscal_country_id.code == "PE" or super()._localization_use_documents()
