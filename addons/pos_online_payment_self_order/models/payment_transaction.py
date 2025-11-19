# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, tools


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    def _process_pos_online_payment(self):
        super()._process_pos_online_payment()
        for tx in self:
            if tx and tx.pos_order_id and tx.state in ('authorized', 'done'):
                tx.pos_order_id._send_notification_online_payment_status('success')

    def _post_handle_notification(self):
        super()._post_handle_notification()
        if self._is_online_payment_transaction():
            self._post_handle_notification_online_payment()

    def _is_online_payment_transaction(self):
        self.ensure_one()
        pos_order = self.pos_order_id
        if not pos_order:
            return False
        config = pos_order.config_id

        return bool(
            # Mobile ordering mode
            (
                config.self_ordering_mode == "mobile"
                and pos_order.use_self_order_online_payment
            )
            # Kiosk ordering mode --> async confirmOrder() : pos_self_order/**/self_order_service.js
            or (
                config.self_ordering_mode == "kiosk"
                and any(
                    pm.is_online_payment
                    or (pm.use_payment_terminal and pm.provider in ("adyen", "stripe"))
                    for pm in config.payment_method_ids
                )
            ),
        )

    def _post_handle_notification_online_payment(self):
        if tools.config['test_enable']:
            self._post_process()
        else:
            self._cron_post_process()
