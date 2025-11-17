/* global posmodel */
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as PosLoyalty from "@pos_loyalty/../tests/tours/utils/pos_loyalty_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("test_receipt_data_pos_loyalty", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.addOrderline("Example Simple Product", "2"),
            PosLoyalty.isRewardButtonHighlighted(true),
            ProductScreen.clickDisplayedProduct("Example Simple Product", "3"),
            PosLoyalty.hasRewardLine("Free Product - Example Simple Product", "-5.80", "1"),
            ProductScreen.clickDisplayedProduct("Example Simple Product"),
            ProductScreen.clickDisplayedProduct("Example Simple Product"),
            PosLoyalty.isRewardButtonHighlighted(true),
            ProductScreen.clickDisplayedProduct("Example Simple Product", true, "6"),
            PosLoyalty.hasRewardLine("Free Product - Example Simple Product", "-11.60", "2"),
            ProductScreen.clickDisplayedProduct("Example Simple Product"),
            PosLoyalty.isRewardButtonHighlighted(false),
            ProductScreen.clickPartnerButton(),
            ProductScreen.clickCustomer("Example Partner"),
            PosLoyalty.orderTotalIs("29.00"),
            PosLoyalty.finalizeOrder("Cash", "30"),
            {
                content: "Throw receipt data to check in backend",
                trigger: "body",
                run: async () => {
                    const order = posmodel.models["pos.order"].find((o) => o.finalized);
                    const generator = posmodel.getOrderReceiptGenerator(order);
                    const data = generator.generateData();
                    try {
                        await posmodel.data.call("pos.order", "get_order_frontend_receipt_data", [
                            [order.id],
                            data,
                        ]);
                    } finally {
                        // Ignore any error, the main test is in the backend
                    }
                },
            },
        ].flat(),
});
