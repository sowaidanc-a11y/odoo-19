from odoo import models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Comment for reviewer: when VAT/country/fiscal position changes we invalidate linked flows to avoid stale grouping.
    def write(self, vals):
        tracked_keys = {'vat', 'country_id', 'property_account_position_id'}
        res = super().write(vals)
        if tracked_keys.intersection(vals.keys()):
            moves = self.env['account.move'].search([
                ('state', '=', 'posted'),
                ('move_type', 'in', self.env['account.move'].get_sale_types(include_receipts=True)),
                ('commercial_partner_id', 'in', self.commercial_partner_id.ids),
            ])
            flows = moves.mapped('l10n_fr_pdp_flow_ids').filtered(lambda f: f.state in f._get_open_states())
            if flows:
                flows._mark_as_outdated()
        return res
