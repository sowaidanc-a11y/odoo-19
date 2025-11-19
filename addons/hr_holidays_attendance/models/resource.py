# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, api
from collections import defaultdict
from datetime import timedelta


class CalendarLeaves(models.Model):
    _inherit = "resource.calendar.leaves"

    def _update_leaves_overtime(self):
        employee_dates = defaultdict(set)
        for leave in self:
            if leave.resource_id.employee_id and leave.company_id.hr_attendance_overtime:
                for d in range((leave.date_to - leave.date_from).days + 1):
                    employee_dates[leave.resource_id.employee_id].add(self.env['hr.attendance']._get_day_start_and_day(leave.resource_id.employee_id, leave.date_from + timedelta(days=d)))
        if employee_dates:
            self.env['hr.attendance'].sudo()._update_overtime(employee_dates)

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        res._update_leaves_overtime()
        return res

    def write(self, vals):
        res = super().write(vals)
        res._update_leaves_overtime()
        return res
