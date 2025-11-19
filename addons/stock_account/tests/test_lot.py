from odoo.tests import TransactionCase


class TestProductStandardPrice(TransactionCase):

    def test_standard_price_change(self):
        category = self.env["product.category"].create({
           "name": "avco",
           "property_cost_method": "average"
        })
        product_template = self.env["product.template"].create({
            "name": "Lot Test",
            "type": "consu",
            "tracking": "serial",
            "lot_valuated": "t",
            "categ_id": category.id,
            "standard_price": 30.0
        })
        product = product_template.product_variant_id
        lot = self.env["stock.lot"].create({
            "product_id": product.id,
            "name": "0000001",
        })
        lot.write({
            "standard_price": 20.0
        })
        self.assertEqual(lot.standard_price, 20.0, "Product standard price should be updated to new price")
