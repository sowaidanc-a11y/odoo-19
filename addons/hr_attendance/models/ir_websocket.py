# Part of Odoo. See LICENSE file for full copyright and licensing details.
import re

from odoo import models


class IrWebsocket(models.AbstractModel):
    """Override to handle hr_employee specific features (presence in particular)."""

    _inherit = "ir.websocket"

    def _build_bus_channel_list(self, channels):
        employee_channel_ids = []
        remaining = []
        has_employee_access = self.env["hr.employee"].has_access("read")
        has_employee_public_access = self.env["hr.employee.public"].has_access("read")

        for ch in channels:
            if isinstance(ch, str):
                match = re.findall(r"^hr\.employee_(\d+)$", ch)
                if match:
                    if has_employee_access or has_employee_public_access:
                        employee_channel_ids.append(int(match[0]))
                    continue
            remaining.append(ch)

        if employee_channel_ids:
            if has_employee_access:
                remaining.extend(self.env["hr.employee"].browse(employee_channel_ids))
            elif has_employee_public_access:
                remaining.extend(self.env["hr.employee.public"].browse(employee_channel_ids).employee_id)
        return super()._build_bus_channel_list(remaining)
