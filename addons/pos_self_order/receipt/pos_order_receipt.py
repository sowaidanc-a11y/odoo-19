# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models


class PosOrderReceipt(models.AbstractModel):
    _inherit = 'pos.order.receipt'
    _description = 'Point of Sale Order Receipt Generator'

    def order_receipt_generate_data(self):
        data = super().order_receipt_generate_data()
        data['conditions']['from_self'] = self.source in ['mobile', 'kiosk']
        return data
