import re

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged, new_test_user


@tagged('post_install', '-at_install')
class TestAuditTrail(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env['base'].with_context(
            tracking_disable=False,
            mail_create_nolog=False,
            mail_notrack=False,
        ).env
        cls.env.company.restrictive_audit_trail = False
        cls.move = cls.create_move()

    @classmethod
    def create_move(cls):
        return cls.env['account.move'].create({
            'date': '2021-04-01',
            'line_ids': [
                Command.create({
                    'balance': 100,
                    'account_id': cls.company_data['default_account_revenue'].id
                }),
                Command.create({
                    'balance': -100,
                    'account_id': cls.company_data['default_account_revenue'].id
                }),
            ],
        })

    def get_trail(self, record):
        self.env.cr.precommit.run()
        return self.env['mail.message'].search([
            ('model', '=', record._name),
            ('res_id', '=', record.id),
        ])

    def assertTrail(self, trail, expected):
        self.assertEqual(len(trail), len(expected))
        for message, expected_needle in zip(trail, expected[::-1]):
            self.assertIn(expected_needle, message.body)

    def test_can_reset_deferred_invoice(self):
        customer = self.env['res.partner'].create({'name': 'Rob Odoo'})
        invoice = self.env['account.move'].create({
            'invoice_date': '2025-09-01',
            'invoice_date_due': '2025-09-01',
            'invoice_line_ids': [
                (0, 0, {'name': 'Line1',
                        'price_unit': 100.0,
                        'deferred_start_date': '2025-09-01',
                        'deferred_end_date': '2025-12-31',
                       }
                ),
            ],
            'move_type': 'out_invoice',
            'name': 'INVOICE_00001',
            'partner_id': customer.id,
        })

        for i in range(4):
            invoice.action_post()
            invoice.button_draft()

    def test_can_unlink_draft(self):
        self.env.company.restrictive_audit_trail = True
        self.move.unlink()

    def test_cant_unlink_posted(self):
        self.env.company.restrictive_audit_trail = True
        self.move.action_post()
        self.move.button_draft()
        with self.assertRaisesRegex(UserError, "remove parts of a restricted audit trail"):
            self.move.unlink()

    def test_cant_unlink_message(self):
        self.env.company.restrictive_audit_trail = True
        self.move.action_post()
        audit_trail = self.get_trail(self.move)
        with self.assertRaisesRegex(UserError, "remove parts of a restricted audit trail"):
            audit_trail.unlink()

    def test_cant_unown_message(self):
        self.env.company.restrictive_audit_trail = True
        self.move.action_post()
        audit_trail = self.get_trail(self.move)
        with self.assertRaisesRegex(UserError, "remove parts of a restricted audit trail"):
            audit_trail.res_id = 0

    def test_cant_unlink_tracking_value(self):
        self.env.company.restrictive_audit_trail = True
        self.move.action_post()
        self.env.cr.precommit.run()
        self.move.name = 'track this!'
        audit_trail = self.get_trail(self.move)
        trackings = audit_trail.tracking_value_ids.sudo()
        self.assertTrue(trackings)
        with self.assertRaisesRegex(UserError, "remove parts of a restricted audit trail"):
            trackings.unlink()

    def _assert_contains_all(self, body, substrings):
        for sub in substrings:
            self.assertIn(sub, body)

    def _assert_tracking(self, body, old, new, field):
        self._assert_contains_all(body, [
            f'<span class="o-mail-Message-trackingOld text-muted fw-bold">{old}</span>',
            f'<span class="o-mail-Message-trackingNew me-1 fw-bold text-info">{new}</span>',
            f'<span class="o-mail-Message-trackingField ms-1 fst-italic text-muted">({field})</span>',
        ])

    def _assert_journal_item(self, body, action):
        self._assert_contains_all(body, [
            'Journal Item',
            'account.move.line',
            action,
        ])

    def _assert_deleted_items(self, messages):
        '''
        Message:
            <p>Journal Item <a href="#" data-oe-model="account.move.line" data-oe-id="528">#528</a> deleted</p>
        '''
        for message in messages:
            self.assertIn("deleted", message.body)
            match = re.search(r'data-oe-id="(\d+)"', message.body)
            self.assertIsNotNone(match, "Missing data-oe-id")
            line_id = match.group(1)
            self.assertIn(f">#{line_id}<", message.body)

    def test_content(self):
        messages = ["Journal Entry created"]
        self.assertTrail(self.get_trail(self.move), messages)

        # 1. post move
        self.move.action_post()
        body = self.get_trail(self.move)[0].body

        self._assert_tracking(body, "Draft", "Posted", "Status")
        self._assert_tracking(body, "None", "MISC/2021/04/0001", "Number")

        # 2. back to draft
        self.move.button_draft()
        body = self.get_trail(self.move)[0].body

        self._assert_tracking(body, "Posted", "Draft", "Status")

        # 3. name change
        self.move.name = "nawak"
        body = self.get_trail(self.move)[0].body

        self._assert_tracking(body, "MISC/2021/04/0001", "nawak", "Number")

        # 4. move line update and create
        self.move.line_ids = [
            Command.update(self.move.line_ids[0].id, {'balance': 300}),
            Command.update(self.move.line_ids[1].id, {'credit': 200}),
            Command.create({
                'balance': -100,
                'account_id': self.company_data['default_account_revenue'].id,
            })
        ]
        messages = self.get_trail(self.move)
        self.assertIn('created', messages[0].body)
        self.assertIn('updated', messages[1].body)
        self.assertIn('updated', messages[2].body)

        # 5. tax changes -> journal item creation
        self.move.line_ids[0].tax_ids = self.env.company.account_purchase_tax_id
        messages = self.get_trail(self.move)

        self._assert_journal_item(messages[0].body, 'created')
        self._assert_journal_item(messages[1].body, 'created')
        self._assert_journal_item(messages[2].body, 'updated')

        # 6.delete all move lines
        self.move.with_context(dynamic_unlink=True).line_ids.unlink()
        messages = self.get_trail(self.move)
        self._assert_deleted_items(messages[:5])

        # 7. company setting update
        self.env.company.restrictive_audit_trail = True
        body = self.get_trail(self.company)[0].body

        self.assertIn(
            '<span class="o-mail-Message-trackingField ms-1 fst-italic text-muted">(Restrictive Audit Trail)</span>',
            body
        )

    def test_partner_notif(self):
        """Audit trail should not block partner notification."""
        user = new_test_user(
            self.env, 'test-user-notif', groups="base.group_portal",
            notification_type='email',
        )
        # identify that user as being a customer
        user.partner_id.sudo().customer_rank += 1
        self.assertGreater(user.partner_id.customer_rank, 0)
        user.partner_id.message_post(body='Test', partner_ids=user.partner_id.ids)

    def test_partner_unlink(self):
        """Audit trail should not block partner unlink if they didn't create moves"""
        partner = self.env['res.partner'].create({
            'name': 'Test',
            'customer_rank': 1,
        })
        partner.unlink()
