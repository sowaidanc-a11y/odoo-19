# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import pytz

from collections import defaultdict

from odoo import models
from odoo.osv.expression import AND


class HrAttendance(models.Model):
    _inherit = "hr.attendance"

    def _get_overtime_leave_domain(self):
        domain = super()._get_overtime_leave_domain()
        # resource_id = False => Public holidays
        return AND([domain, ['|', ('holiday_id.holiday_status_id.time_type', '=', 'leave'), ('resource_id', '=', False)]])

    def _prepare_expected_worked_hours_data(self, attendances, check_in_datetimes):
        data = super()._prepare_expected_worked_hours_data(attendances, check_in_datetimes)
        if not attendances:
            return data

        dates_by_employee = defaultdict(set)
        for attendance in attendances:
            dt = check_in_datetimes.get(attendance.id)
            if dt:
                dates_by_employee[attendance.employee_id.id].add(dt.date())

        if not dates_by_employee:
            return data

        all_dates = [d for dates in dates_by_employee.values() for d in dates]
        min_date, max_date = min(all_dates), max(all_dates)

        leaves = self.env['hr.leave'].search([
            ('employee_id', 'in', list(dates_by_employee.keys())),
            ('state', '=', 'validate'),
            ('request_date_from', '<=', max_date),
            ('request_date_to', '>=', min_date),
        ])

        # Build timeoff_map: {(emp_id, date): leave_recordset}
        timeoff_map = defaultdict(lambda: self.env['hr.leave'])
        for leave in leaves:
            emp_id = leave.employee_id.id
            for day in dates_by_employee.get(emp_id, []):
                if leave.request_date_from <= day <= leave.request_date_to:
                    timeoff_map[(emp_id, day)] |= leave

        data['timeoff_map'] = dict(timeoff_map)
        return data


    def _get_expected_worked_hours(self, attendance, check_in_datetime, expected_hours_data=None):
        emp_id = attendance.employee_id.id
        day = check_in_datetime.date()
        timeoff_today = None
        if expected_hours_data:
            timeoff_today = expected_hours_data.get('timeoff_map', {}).get((emp_id, day), None)
        if not timeoff_today:
            timeoff_today = self.env['hr.leave'].search([
                ('employee_id', '=', emp_id),
                ('state', '=', 'validate'),
                ('request_date_from', '<=', day),
                ('request_date_to', '>=', day)
            ])

        if not timeoff_today:
            return super()._get_expected_worked_hours(attendance, check_in_datetime, expected_hours_data)

        # Leave exists → reduce hours
        calendar = attendance.employee_id.resource_calendar_id
        work_hours = calendar.attendance_ids.filtered(
            lambda a: a.dayofweek == str(check_in_datetime.weekday()) and
                    (not a.two_weeks_calendar or a.week_type == str(a.get_week_type(day)))
        )
        expected_worked_hours = sum(work_hours.mapped("duration_hours"))

        # Latest scheduled work hour of the day
        scheduled_end_hour = max(work_hours.mapped("hour_to"))
        scheduled_end_dt = check_in_datetime.replace(
            hour=int(scheduled_end_hour),
            minute=int((scheduled_end_hour % 1) * 60),
            second=0
        )

        # Convert leave to employee timezone and compute overlapping hours
        employee_tz = pytz.timezone(attendance.employee_id._get_tz())
        start_of_day = check_in_datetime.replace(hour=0, minute=0, second=0)
        end_of_day = check_in_datetime.replace(hour=23, minute=59, second=59)

        timeoff_hours_today = 0.0
        for leave in timeoff_today:
            leave_start = leave.date_from.astimezone(employee_tz)
            leave_end = leave.date_to.astimezone(employee_tz)
            overlap_start = max(leave_start, start_of_day)
            overlap_end = min(leave_end, end_of_day)
            if overlap_start <= scheduled_end_dt <= overlap_end:
                timeoff_hours_today += (overlap_end - overlap_start).total_seconds() / 3600.0

        return expected_worked_hours - timeoff_hours_today
