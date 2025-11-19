from odoo import api, fields, models
from odoo.fields import Datetime


class PosSnooze(models.Model):
    """ Used to register the snoozing of a product in a pos.session.

    If a there is a pos.snooze model with a product_id and a pos_config_id
    and the current time is between start_time and end_time then that product
    is currently disabled for the pos_config.
    """

    _name = 'pos.snooze'
    _description = "Point of Sale Product Snooze"
    _order = "id desc"
    _inherit = ['pos.load.mixin']

    product_template_id = fields.Many2one('product.template', 'Product', ondelete="cascade", required=True)
    pos_config_id = fields.Many2one('pos.config', 'POS Config', ondelete="cascade", required=True, index=True)
    start_time = fields.Datetime('start_time', required=True)
    end_time = fields.Datetime('end_time', required=False)

    @api.model
    def get_active_snoozes(self, config_id, product_id):
        """
        Find active snoozes for a specific pos session and product template combination
        Active means that the start time is before the current time and end time is after
        the current time.
        """
        now = Datetime.now()

        domain = [
                ('start_time', '<=', now),
                ('end_time', '>=', now),
                ('pos_config_id', '=', config_id),
                ('product_template_id', '=', product_id),
        ]

        return self.search_read(domain)

    @api.model
    def close_session_snoozes(self, config_id):
        """
        Close all snoozes that don't have an end_time when the session is closed
        """
        now = Datetime.now()

        snoozes = self.search([
                ('end_time', '=', False),
                ('pos_config_id', '=', config_id),
        ])

        if snoozes:
            snoozes.write({
                'end_time': now,
            })

        return snoozes

    def _export_for_ui(self):
        return {
            'id': self.id,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'product_template_id': self.product_template_id.id,
            'pos_config_id': self.pos_config_id.id,
        }
