import { registry } from "@web/core/registry";
import { FloatField, floatField } from '@web/views/fields/float/float_field';

export class MaxQtyToOrderField extends FloatField {
    get value() {
        if (this.props.record.selected && !this.props.record.data.qty_to_order_manual) {
            let qtyToOrder = Math.max(0, this.props.record.data.product_max_qty - this.props.record.data.qty_forecast);
            if (qtyToOrder && this.props.record.data.replenishment_uom_ratio > 1) {
                qtyToOrder += this.props.record.data.replenishment_uom_ratio - (qtyToOrder % this.props.record.data.replenishment_uom_ratio)
            }
            return qtyToOrder
        } else {
            return super.value;
        }
    }
}

export const maxQtyToOrderField = {
    ...floatField,
    component: MaxQtyToOrderField,
}

registry.category("fields").add("stock.max_qty_to_order", maxQtyToOrderField);
