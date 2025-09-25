# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models


class ResourceCalendar(models.Model):
    _inherit = 'resource.calendar'

    def get_day_hours(self, date):
        week_day = date.weekday()
        matching_date_attendances = self._get_global_attendances().filtered(lambda attendance: int(attendance.dayofweek) == week_day)
        if self.two_weeks_calendar:
            week_type = self.env['resource.calendar.attendance'].get_week_type(date)
            matching_date_attendances = matching_date_attendances.filtered(lambda attendance: int(attendance.week_type) == week_type)
        hours = 0
        for attendance in matching_date_attendances:
            hours += attendance.duration_hours
        return hours
