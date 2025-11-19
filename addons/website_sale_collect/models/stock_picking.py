# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    order_pending_on_site_transaction_id = fields.Many2one(
        related='sale_id.pending_on_site_transaction_id',
    )
    order_pending_on_site_amount = fields.Float(related='sale_id.pending_on_site_amount')
    order_currency_id = fields.Many2one(related='sale_id.currency_id')

    def action_collect_on_site_payment(self):
        self.sale_id.action_collect_on_site_payment()
