import { SaleOrderLineProductField } from '@sale/js/sale_product_field';
import { patch } from '@web/core/utils/patch';

patch(SaleOrderLineProductField.prototype, {
    _getAdditionalDialogProps() {
        const props = super._getAdditionalDialogProps();
        if(this.isConfigurableTemplate){
            props.options = {
                showQuantity: !this.env.shouldCollapse(this.props.record, 'is_optional'),
            };
            props.is_optional =  this.env.shouldCollapse(this.props.record, 'is_optional');
        }
        return props;
    },
});
