from odoo import fields, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    l10n_tr_tax_withholding_code_id = fields.Many2one(
        comodel_name="l10n_tr_nilvera_einvoice_extended.account.tax.code",
        string="Withholding Reason",
        domain="[('code_type', '=', 'withholding')]",
        help="The official GİB Withholding (Tevkifat) code associated with this tax. \n"
        "This is **required** if this tax is a withholding tax and will be used "
        "to populate the e-invoice XML (e.g., '601 - Yapım İşleri'). The list is "
        "filtered to only show 'Withholding' type codes.",
    )
