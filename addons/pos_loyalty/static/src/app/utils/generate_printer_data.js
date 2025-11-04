import { patch } from "@web/core/utils/patch";
import { GeneratePrinterData } from "@point_of_sale/app/utils/generate_printer_data";

/**
 * This class is a JS copy of the class PosOrderReceipt in Python.
 */
patch(GeneratePrinterData.prototype, {
    generateData() {
        const data = super.generateData(...arguments);
        const points = this.order.getLoyaltyPoints();

        data.extra_data.loyalties = points.map((p) => ({
            name: p.points.name,
            points_display: p.points.balance,
        }));

        return data;
    },
});
