# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models, _


class PosOrderReceipt(models.AbstractModel):
    _inherit = 'pos.order.receipt'
    _description = 'Point of Sale Order Receipt Generator'

    def order_receipt_generate_data(self):
        data = super().order_receipt_generate_data()
        histories = self.env['loyalty.history'].search([
            ('order_id', '=', self.id),
            ('order_model', '=', 'pos.order'),
        ])

        if len(histories) > 0:
            issued = [{
                'name': history.card_id.program_id.name,
                'type': _('Won') if history.issued > 0 else _('Used'),
                'points': history.issued or history.used,
            } for history in histories if history.card_id.program_id.program_type == 'loyalty']
            new_coupon = [{
                'name': history.card_id.program_id.name,
                'type': '',
                'points': history.card_id.code,
            } for history in histories if history.card_id.program_id.program_type == 'next_order_coupons']
            data['extra_data']['loyalties'] = issued + new_coupon

        return data
