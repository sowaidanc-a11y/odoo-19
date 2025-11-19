from odoo import api, models


class PosSnooze(models.Model):
    _inherit = 'pos.snooze'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            # Notify open self orders that a product is now snoozed
            record._send_availability_update()

        return records

    def write(self, vals):
        res = super().write(vals)
        for record in self:
            record._send_availability_update()
        return res

    def _send_availability_update(self):
        config = self.pos_config_id
        payload = {'pos.snooze': [self._export_for_ui()]}
        config._notify('SNOOZE_CHANGED', payload)
