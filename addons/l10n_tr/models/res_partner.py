from odoo import models

DEMO_VAT_NUMBERS = ["1234567801", "1234567802", "02098712345"]


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def check_vat_tr(self, vat):
        """
            This DEMO_VAT_NUMBERS are used in l10n_tr demo data
            but this is not a valid number as per the regular expression
        """
        if vat in DEMO_VAT_NUMBERS:
            return True
        return super().check_vat_tr(vat)
