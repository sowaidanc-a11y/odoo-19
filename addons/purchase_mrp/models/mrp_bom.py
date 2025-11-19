# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero, float_round


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    def _get_bom_lines_for_product_variant(self, product):
        variant_bom_lines = self.env['mrp.bom.line']
        if not product:
            return variant_bom_lines
        if product.product_tmpl_id.product_variant_count == 1:
            variant_bom_lines = self.bom_line_ids
        for variant_value in product.product_template_variant_value_ids:
            variant_bom_lines |= self.bom_line_ids.filtered(lambda bl: (not bl.bom_product_template_attribute_value_ids or variant_value in bl.bom_product_template_attribute_value_ids))
        variant_bom_lines = variant_bom_lines.filtered(lambda bl: not float_is_zero(bl.product_qty, precision_digits=2))
        return variant_bom_lines

    @api.constrains('product_id', 'product_tmpl_id', 'bom_line_ids', 'byproduct_ids', 'operation_ids')
    def _check_bom_lines(self):
        res = super()._check_bom_lines()
        for bom in self:
            if all(not bl.cost_share for bl in bom.bom_line_ids):
                continue
            if any(bl.cost_share < 0 for bl in bom.bom_line_ids):
                raise UserError(_("Components cost share have to be positive or equals to zero."))
            for variant in self.product_tmpl_id.product_variant_ids:
                total_variant_cost_share = sum(bom._get_bom_lines_for_product_variant(variant).mapped('cost_share'))
                if total_variant_cost_share and float_compare(total_variant_cost_share, 100, precision_digits=2) != 0:
                    raise UserError(_("The total cost share for a BoM's component have to be 100"))
        return res

    def _prepare_bom_done_values(self, quantity, product, original_quantity, current_line, boms_done):
        result = super()._prepare_bom_done_values(quantity, product, original_quantity, current_line, boms_done)
        result['bom_cost_share'] = self._get_line_cost_share(boms_done, current_line)
        return result

    def _prepare_line_done_values(self, quantity, product, original_quantity, parent_line, current_line, boms_done):
        result = super()._prepare_line_done_values(quantity, product, original_quantity, parent_line, current_line, boms_done)
        result['line_cost_share'] = float_round(self._get_line_cost_share(boms_done, current_line), precision_digits=2)
        return result

    def _get_line_cost_share(self, boms_done, current_line):
        if not current_line:
            return 100.0
        parent_boms_done = next(((bom_entry, values) for bom_entry, values in reversed(boms_done) if bom_entry == current_line.bom_id), None)
        parent_cost_share = 100.0 if not parent_boms_done else parent_boms_done[1].get('bom_cost_share', 100.0)
        parent_product = None if not parent_boms_done else parent_boms_done[1].get('product', None)
        line_cost_share = parent_cost_share * (current_line.with_context(parent_product=parent_product)._get_cost_share())
        return line_cost_share

    def _round_last_line_done(self, lines_done):
        result = super()._round_last_line_done(lines_done)
        if result:
            last_vals = next((vals for _, vals in reversed(result) if not float_is_zero(vals.get('line_cost_share', 0), precision_digits=2)), result[-1][1])
            last_vals['line_cost_share'] = float_round(100.0 - (sum(vals.get('line_cost_share', 0) for _, vals in lines_done) - last_vals.get('line_cost_share', 0)), precision_digits=2)
        return result


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    cost_share = fields.Float(
        "Cost Share (%)", digits=(5, 2),  # decimal = 2 is important for rounding calculations!!
        help="The percentage of the component repartition cost when purchasing a kit."
             "The total of all components' cost have to be equal to 100.")

    def _get_cost_share(self):
        self.ensure_one()
        parent_product = self.env.context.get('parent_product')
        variant_bom_lines = self.bom_id._get_bom_lines_for_product_variant(parent_product)
        if self.cost_share or not variant_bom_lines or not all(float_is_zero(bom_line.cost_share, precision_digits=2) for bom_line in variant_bom_lines):
            return self.cost_share / 100
        variant_bom_lines_without_cost_share = variant_bom_lines.filtered(lambda bl: not bl.cost_share)
        if not variant_bom_lines_without_cost_share:
            return 0 if variant_bom_lines else 1
        return 1 / len(variant_bom_lines_without_cost_share)
