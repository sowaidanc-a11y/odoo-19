from odoo import Command
from odoo.tests import tagged, new_test_user

from odoo.addons.mail.tests.common import MailCommon


@tagged('at_install', '-post_install')
class TestTodoMailFeatures(MailCommon):

    def test_view_task_button_visibility(self):
        """
        Test that when a To-Do sends a notification:
        1. Internal User (who has access) receives the 'View Task' button.
        2. Portal User does NOT receive the 'View Task' button.
        """
        portal_user = new_test_user(
            self.env,
            login='portal_user_test',
            groups='base.group_portal',
            name='Portal User'
        )
        internal_user = new_test_user(
            self.env,
            login='internal_user_test',
            groups='project.group_project_user',
            name='Internal User'
        )

        todo = self.env['project.task'].create({
            'name': 'Test Private To-Do',
            'project_id': False,
            'user_ids': [Command.link(internal_user.id)],
        })

        todo.message_subscribe(partner_ids=[portal_user.partner_id.id, internal_user.partner_id.id])

        with self.mock_mail_gateway():
            todo.message_post(
                body='Test message content',
                message_type='comment',
                subtype_xmlid='mail.mt_comment'
            )

        portal_email = self._new_mails.filtered(
            lambda m: portal_user.partner_id in m.recipient_ids
        )
        internal_email = self._new_mails.filtered(
            lambda m: internal_user.partner_id in m.recipient_ids
        )

        self.assertTrue(internal_email, "Internal user should have received an email")
        self.assertIn(
            'View Task',
            internal_email.body_html,
            "The email to the internal user SHOULD contain the 'View Task' button"
        )

        self.assertTrue(portal_email, "Portal user should have received an email")
        self.assertNotIn(
            'View Task',
            portal_email.body_html,
            "The email to the portal user should NOT contain the 'View Task' button"
        )
