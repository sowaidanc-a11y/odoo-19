import { patch } from "@web/core/utils/patch";
import { GeneratePrinterData } from "@point_of_sale/app/utils/generate_printer_data";
import { _t } from "@web/core/l10n/translation";

/**
 * This class is a JS copy of the class PosOrderReceipt in Python.
 */
patch(GeneratePrinterData.prototype, {
    generateData() {
        const data = super.generateData(...arguments);
        const points = this.order.getLoyaltyPoints();

        data.extra_data.loyalties = points.map((p) => ({
            name: p.program.name,
            type: p.points.won >= 0 ? _t("Won") : _t("Used"),
            points: p.points.won || p.points.spent,
        }));

        if (this.order.new_coupon_info) {
            for (const coupon of this.order.new_coupon_info) {
                data.extra_data.loyalties.push({
                    name: coupon.program_name,
                    type: "",
                    points: coupon.code,
                });
            }
        }

        return data;
    },
});
