# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models


class ResCompany(models.Model):
    _inherit = 'res.company'

    def get_detailed_address(self):
        """ Return company address."""
        return self.partner_id._display_address()
