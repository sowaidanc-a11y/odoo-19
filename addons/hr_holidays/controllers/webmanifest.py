# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.addons.web.controllers import webmanifest


class WebManifest(webmanifest.WebManifest):

    def _get_accepted_share_target_mimetype(self):
        mimetype = super()._get_accepted_share_target_mimetype()
        mimetype.add("image/*")
        mimetype.add("application/pdf")
        return mimetype
