# Part of Odoo. See LICENSE file for full copyright and licensing details.

import json
from collections import defaultdict

from odoo.exceptions import AccessError, MissingError
from odoo.http import request, route

from odoo.addons.sale.controllers import portal as sale_portal


class CustomerPortal(sale_portal.CustomerPortal):

    def _get_return_order_line_data(self, line):
        combination = (
            line.product_id.product_template_attribute_value_ids
            | line.product_no_variant_attribute_value_ids
        )
        return {
            'product_template_id': line.product_id.product_tmpl_id.id,
            'product_id': line.product_id.id,
            'combination': combination.ids,
            'no_variant_attribute_value_ids': line.product_no_variant_attribute_value_ids.ids,
            'product_custom_attribute_values': [{
                'custom_product_template_attribute_value_id': pcav.custom_product_template_attribute_value_id.id,
                'custom_value': pcav.custom_value,
            } for pcav in line.product_custom_attribute_value_ids],
            'combinationInfo': line.product_id.product_tmpl_id.with_context(
                website_sale_stock_get_quantity=True
            )._get_combination_info(combination, line.product_id.id, line.product_uom_qty),
        }

    @route(
        '/return/order/content',
        type='jsonrpc', auth='user', website=True, readonly=True
    )
    def return_order_content(self, order_id, access_token):
        try:
            sale_order = self._document_check_access('sale.order', order_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        currency = request.env['website'].get_current_website().currency_id
        result = {
            'currency': currency.id,
            'products': [],
            'reasons': [{
                'id': reason.id,
                'name': reason.name,
            } for reason in request.env['return.reason'].search([])],
        }
        for line in sale_order.order_line:
            if not line._show_in_cart() or not line.move_ids:
                continue

            selected_combo_items = []
            if line.product_id.type == 'combo':
                for linked_line in line.linked_line_ids.filtered('combo_item_id'):
                    selected_combo_items.append({
                        **self._get_return_order_line_data(linked_line),
                        'combo_item_id': linked_line.combo_item_id.id,
                        'parent_product_template_id': line.product_id.product_tmpl_id.id,
                    })

            line_vals = {
                **self._get_return_order_line_data(line),
                'type': line.product_id.type,
                'name': line.name_short,
                'description_sale': line.product_id.description_sale or '' + line._get_sale_order_line_multiline_description_variants(),
                'has_image': bool(line.product_id.image_128),
                'selected_combo_items': selected_combo_items,
            }

            for move in line.move_ids:
                picking = move.picking_id
                if (
                    picking.picking_type_id.code == 'outgoing'
                    and picking.state == 'done'
                    and not picking.return_id
                ):
                    line_vals = {
                        **line_vals,
                        'delivery_id': picking.id,
                        'delivery_name': picking.name,
                        'delivered_qty': move.quantity,
                        'lot_name': ', '.join(move.lot_ids.mapped('name')) if move.lot_ids else False,
                    }
                    result['products'].append(line_vals)

        return result

    @route('/my/orders/return_order/download_label', type='http', auth="user")
    def return_order_dowload_label(self, selected_products='', return_reason='', token=False):
        """ Download return data of picking for selected products.
        """
        selected_products_list = json.loads(selected_products)

        selected_products_per_delivery = defaultdict(list)
        for product_data in selected_products_list:
            selected_products_per_delivery[product_data['delivery_id']].append(
                product_data['product_id']
            )

        return_data = {
            'selected_products_per_delivery': selected_products_per_delivery,
            'return_reason': self.env['return.reason'].browse(int(return_reason)),
        }

        pdf = request.env['ir.actions.report'].sudo()._render_qweb_pdf(
            'website_sale_stock.action_report_return_slip',
            list(selected_products_per_delivery.keys()), data=return_data,
        )[0]
        pdfhttpheaders = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', len(pdf)),
        ]
        return request.make_response(pdf, headers=pdfhttpheaders)
