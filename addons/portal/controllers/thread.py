# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.fields import Domain
from odoo.http import request
from odoo.addons.mail.controllers.thread import ThreadController
from odoo.addons.portal.utils import get_portal_partner


class PortalThreadController(ThreadController):

    def _should_apply_share_domain(self, *args, only_portal=None, **kwargs):
        apply_domain = super()._should_apply_share_domain(*args, only_portal=only_portal, **kwargs)
        return apply_domain or only_portal

    def _get_non_empty_message_domain(self):
        return Domain(
            "body", "not in", [False, '<span class="o-mail-Message-edited"></span>']
        ) | Domain("attachment_ids", "!=", False)

    def _get_fetch_domain(self, thread, *args, only_portal=None, **kwargs):
        """Restricts the fetched messages for portal."""
        domain = super()._get_fetch_domain(thread, *args, only_portal=only_portal, **kwargs)
        model = request.env[thread._name]
        if only_portal:
            domain = Domain(True if domain is None else domain)
            domain &= (
                    self._get_non_empty_message_domain()
                    & model._fields["website_message_ids"].get_comodel_domain(model)
            )
        return domain

    def _prepare_fetch_context(self, thread, **kwargs):
        if portal_partner := get_portal_partner(
            thread,
            _hash=kwargs.get("hash"),
            pid=kwargs.get("pid"),
            token=kwargs.get("token"),
        ):
            thread = thread.with_context(
                portal_data={"portal_partner": portal_partner, "portal_thread": thread},
            )
        return thread

    def _prepare_message_data(self, post_data, *, thread, **kwargs):
        post_data = super()._prepare_message_data(post_data, thread=thread, **kwargs)
        if kwargs.get("from_create") and request.env.user._is_public():
            if partner := get_portal_partner(
                thread, kwargs.get("hash"), kwargs.get("pid"), kwargs.get("token")
            ):
                post_data["author_id"] = partner.id
        return post_data

    @classmethod
    def _can_edit_message(cls, message, hash=None, pid=None, token=None, **kwargs):
        if message.model and message.res_id and message.env.user._is_public():
            thread = request.env[message.model].browse(message.res_id)
            partner = get_portal_partner(thread, _hash=hash, pid=pid, token=token)
            if partner and message.author_id == partner:
                return True
        return super()._can_edit_message(message, hash=hash, pid=pid, token=token, **kwargs)
