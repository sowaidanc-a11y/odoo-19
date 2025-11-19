import re

from odoo import api, models


class ResPartnerBank(models.Model):
    _inherit = "res.partner.bank"

    @api.model
    def _get_supported_account_types(self):
        rslt = super(ResPartnerBank, self)._get_supported_account_types()
        rslt.append(('aba', self.env._('ABA')))
        return rslt

    @api.model
    def retrieve_acc_type(self, acc_number):
        acc_type = super().retrieve_acc_type(acc_number)
        if acc_type == 'bank' and re.match(r"^(?=.*[1-9])[ \-\d]{0,9}$", acc_number or ''):
            return 'aba'
        return acc_type
