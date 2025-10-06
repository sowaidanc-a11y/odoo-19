import { patch } from "@web/core/utils/patch";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";

patch(PaymentScreen.prototype, {
    updateSelectedPaymentline() {
        if (
            this.selectedPaymentLine?.payment_method_id?.is_online_payment &&
            this.currentOrder.state === "paid"
        ) {
            return;
        }
        super.updateSelectedPaymentline(...arguments);
    },
});
