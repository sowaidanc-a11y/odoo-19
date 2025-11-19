from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    l10n_pl_edi_mode = fields.Selection(
        [('test', 'Test'), ('prod', 'Official')],
        string="KSeF Environment",
        default="test"
    )

    l10n_pl_edi_certificate = fields.Many2one(
        string="Certificate",
        store=True,
        comodel_name='certificate.certificate',
    )

    l10n_pl_access_token = fields.Char(string="KSeF Token", readonly=True, copy=False)
    l10n_pl_refresh_token = fields.Char(string="KSeF Token Expiration", readonly=True, copy=False)
