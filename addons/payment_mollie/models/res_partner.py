# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    mollie_customer_id = fields.Char(
        string="Mollie Customer ID",
        copy=False,
        help="Mollie Customer ID linked to this partner for payment tokenization."
    )
