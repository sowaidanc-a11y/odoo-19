# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models


class PosOrderReceipt(models.AbstractModel):
    _inherit = 'pos.order.receipt'
    _description = 'Point of Sale Order Receipt Generator'

    def order_receipt_generate_data(self):
        data = super().order_receipt_generate_data()
        loyalty_cards = self.lines.coupon_id

        if loyalty_cards:
            data['extra_data']['loyalties'] = [{
                'name': card.point_name,
                'points_display': card.points_display,
            } for card in loyalty_cards]

        return data
