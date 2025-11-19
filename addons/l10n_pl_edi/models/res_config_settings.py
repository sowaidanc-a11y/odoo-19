from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    l10n_pl_edi_mode = fields.Selection(related='company_id.l10n_pl_edi_mode', readonly=False)
    l10n_pl_edi_certificate = fields.Many2one(
        string="KSeF Certificate & Private Key",
        related='company_id.l10n_pl_edi_certificate',
        readonly=False,
    )
    l10n_pl_access_token = fields.Char(string="KSeF Access Token", related='company_id.l10n_pl_access_token', readonly=True, copy=False)
