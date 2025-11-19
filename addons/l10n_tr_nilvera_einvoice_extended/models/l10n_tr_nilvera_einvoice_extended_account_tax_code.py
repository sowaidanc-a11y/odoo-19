from odoo import api, fields, models


class L10nTrNilveraEinvoiceExtendedAccountTaxCode(models.Model):
    _name = "l10n_tr_nilvera_einvoice_extended.account.tax.code"
    _description = "Turkish Tax Codes (GIB Codes)"

    name = fields.Char(
        string="Reason",
        required=True,
        translate=True,
        help="The official description for this GİB code (e.g., "
        "'Kısmi Tevkifat - Yapım İşleri' or 'Tam İstisna - İhracat').",
    )
    code = fields.Integer(
        string="Reason Code",
        required=True,
        help="The official numeric GİB code (e.g., 601, 301) corresponding to this "
        "reason. This is the value sent in the e-invoice XML.",
    )
    percentage = fields.Float(
        help="The applicable tax rate or percentage for this code, if any. \n"
        "This is primarily used for 'Withholding' codes to define the "
        "withheld portion (e.g., 0.40 for a 4/10 withholding rate)."
    )
    code_type = fields.Selection(
        selection=[
            ("withholding", "Withholding"),
            ("exception", "Exception"),
            ("export_exception", "Export Exception"),
            ("export_registration", "Export Registration"),
        ],
        required=True,
        string="Code Type",
        help="Classifies the GİB code's purpose. This is used to filter the "
        "correct codes in different parts of Odoo: \n"
        "- **Withholding:** Used on Taxes (account.tax) for Tevkifat. \n"
        "- **Exception:** Used on Invoices (account.move) for VAT exemptions. \n"
        "- **Export Exception/Registration:** Used for various export scenarios.",
    )


    @api.depends("name", "percentage")
    def _compute_display_name(self):
        for record in self:
            name = record.name
            if record.percentage:
                name = f"{record.percentage * 100}% {name}"
            record.display_name = name
