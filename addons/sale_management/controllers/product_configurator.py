from odoo.addons.sale.controllers.product_configurator import (
    SaleProductConfiguratorController,
)


class SaleManagementProductConfiguratorController(SaleProductConfiguratorController):

    def _get_product_information(self, *args, is_optional=False, **kwargs):
        values = super()._get_product_information(*args, is_optional=is_optional, **kwargs)
        if is_optional:
            values['quantity'] = 0
        return values
