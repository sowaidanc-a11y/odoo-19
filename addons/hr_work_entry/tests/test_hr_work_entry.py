# Part of Odoo. See LICENSE file for full copyright and licensing details.

from datetime import date, datetime

from odoo import Command
from odoo.tests.common import TransactionCase


class TestHrWorkEntry(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Create two companies
        cls.company_a = cls.env['res.company'].create({'name': 'Company A'})
        cls.company_b = cls.env['res.company'].create({'name': 'Company B'})
        cls.env.user.company_ids = [(6, 0, [cls.company_a.id, cls.company_b.id])]
        cls.env.user.company_id = cls.company_a.id
        # Create an employee for each company
        cls.employee_a = cls.env['hr.employee'].create({
            'name': 'Employee A',
            'company_id': cls.company_a.id,
            'contract_date_start': '2023-01-01',
            'date_version': '2023-01-01',
        })
        cls.employee_b = cls.env['hr.employee'].create({
            'name': 'Employee B',
            'company_id': cls.company_b.id,
            'contract_date_start': '2023-01-01',
            'date_version': '2023-01-01',
        })
        # Create a work entry type
        cls.work_entry_type = cls.env['hr.work.entry.type'].create({
            'name': 'Attendance',
            'code': 'ATTEND',
        })

    def test_work_entry_company_from_employee(self):
        """Test that work entry uses employee's company not the current user's company in vals."""
        work_entry = self.env['hr.work.entry'].create({
            'name': 'Test Work Entry',
            'employee_id': self.employee_b.id,
            'work_entry_type_id': self.work_entry_type.id,
            'date': date(2024, 1, 1),
            'duration': 8,
        })
        self.assertEqual(
            work_entry.company_id, self.employee_b.company_id,
            "Work entry should use the employee's company not the current user's company.",
        )

    def test_work_entry_conflict_no_we_type(self):
        """Test that work entry conflicts with no work entry type."""
        work_entry = self.env['hr.work.entry'].create({
            'name': 'Test Work Entry',
            'work_entry_type_id': False,
            'employee_id': self.employee_b.id,
            'date': date(2024, 1, 1),
            'duration': 8,
        })
        self.assertEqual(
            work_entry.state, 'conflict',
            "Work entry should conflict with no work entry type.",
        )
        work_entry = self.env['hr.work.entry'].create({
            'name': 'Test Work Entry',
            'work_entry_type_id': self.work_entry_type.id,
            'employee_id': self.employee_b.id,
            'date': date(2024, 1, 1),
            'duration': 8,
        })
        self.assertEqual(
            work_entry.state, 'draft',
            "Work entry should not conflict with a work entry type.",
        )
        work_entry.write({'work_entry_type_id': False})
        self.assertEqual(
            work_entry.state, 'conflict',
            "Work entry should conflict with no work entry type.",
        )

    def test_no_overtime_work_entry_when_no_paid_rules(self):
        """
        If all rules in the ruleset have paid=False,
        OVERTIME work entries must NOT be created.
        """
        ruleset = self.env['hr.attendance.overtime.ruleset'].create({
            'name': 'Unpaid Ruleset',
            'rule_ids': [Command.create({
                'name': 'Unpaid Rule',
                'base_off': 'quantity',
                'expected_hours_from_contract': True,
                'quantity_period': 'day',
                'paid': False,
            })],
        })

        self.employee_a.ruleset_id = ruleset

        attendance = self.env['hr.attendance'].create({
            'employee_id': self.employee_a.id,
            'check_in': datetime(2025, 1, 10, 8, 0),
            'check_out': datetime(2025, 1, 10, 20, 0),
        })

        work_entries = self.env['hr.work.entry'].search([
            ('employee_id', '=', self.employee_a.id),
            ('date', '=', attendance.date),
            ('work_entry_type_id.code', '=', 'OVERTIME'),
        ])

        self.assertFalse(work_entries, "OVERTIME work entries must NOT be created when paid=False")

    def test_overtime_work_entry_created_when_paid_rule_present(self):
        """
        If a ruleset contains a paid rule,
        OVERTIME work entries SHOULD be generated.
        """
        ruleset = self.env['hr.attendance.overtime.ruleset'].create({
            'name': 'Paid Ruleset',
            'rule_ids': [
                Command.create({
                    'name': 'Paid Rule',
                    'base_off': 'quantity',
                    'expected_hours_from_contract': True,
                    'quantity_period': 'day',
                    'paid': True,
                }),
            ],
        })

        self.employee_a.ruleset_id = ruleset

        attendance = self.env['hr.attendance'].create({
            'employee_id': self.employee_a.id,
            'check_in': datetime(2025, 1, 10, 8, 0),
            'check_out': datetime(2025, 1, 10, 20, 0),
        })

        overtime = self.env['hr.attendance.overtime.line'].search([
            ('employee_id', '=', self.employee_a.id),
            ('date', '=', attendance.date),
        ])

        self.assertTrue(overtime, "Overtime line SHOULD be created when a paid rule exists")
        self.assertGreater(overtime.duration, 0)
