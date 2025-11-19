from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    l10n_fr_pdp_enabled = fields.Boolean(
        string="Enable PDP E-reporting",
        help="Activate Flux 10 e-reporting generation for this company.",
    )
    l10n_fr_pdp_max_moves = fields.Integer(
        string="PDP Flow Batch Size",
        default=200,
        help="Maximum number of invoices grouped in a single PDP reporting flow.",
    )
    # Comment for reviewer: mocked Annuaire periodicity selector until API integration.
    l10n_fr_pdp_periodicity = fields.Selection(
        selection=[('daily', "Daily"), ('monthly', "Monthly")],
        string="PDP Reporting Frequency",
        default='daily',
        help="Mocked periodicity until Annuaire integration is available.",
    )
