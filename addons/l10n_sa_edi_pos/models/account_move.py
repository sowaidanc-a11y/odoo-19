from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    l10n_sa_is_phase1 = fields.Boolean(
        string="ZATCA Phase 1 Invoice",
        compute='_compute_is_phase1',
    )

    @api.depends('journal_id', 'journal_id.l10n_sa_production_csid_certificate_id', 'journal_id.edi_format_ids')
    def _compute_is_phase1(self):
        for move in self:
            #  Used to determine whether the POS flow should follow Phase 1, based on whether the journal is onboarded and electronic invoicing is selected
            move.l10n_sa_is_phase1 = bool(not move.journal_id.l10n_sa_production_csid_certificate_id or not move.journal_id.edi_format_ids)

    def _l10n_sa_check_refund_reason(self):
        return super()._l10n_sa_check_refund_reason() or (self.pos_order_ids and self.pos_order_ids[0].refunded_orders_count > 0 and self.ref)
