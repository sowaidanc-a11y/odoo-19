from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    l10n_tr_tax_office_id = fields.Many2one(
        related="partner_id.l10n_tr_tax_office_id",
        readonly=False,
        help="The official Turkish Tax Office (Vergi Dairesi) where *your company* "
        "is registered. \nThis is a shortcut to the same field on your "
        "company's partner record and is essential for e-invoice configuration.",
    )
    l10n_tr_nilvera_export_alias = fields.Char(
        string="Nilvera Export Alias",
        default="urn:mail:ihracatpk@gtb.gov.tr",
        groups="base.group_system",
        help="Technical field for Nilvera integration. This is the default GİB "
        "'Posta Kutusu' alias used when sending export invoices (İhracat Faturası). \n"
        "This value is typically set to the Turkish Ministry of Trade's inbox "
        "and should not be changed unless instructed by your integrator. "
        "Only visible to system administrators.",
    )
