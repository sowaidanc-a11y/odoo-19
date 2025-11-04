import { patch } from "@web/core/utils/patch";
import { GeneratePrinterData } from "@point_of_sale/app/utils/generate_printer_data";

/**
 * This class is a JS copy of the class PosOrderReceipt in Python.
 */
patch(GeneratePrinterData.prototype, {
    generateData() {
        const data = super.generateData(...arguments);
        data.conditions.code_sa = this.order.company.country_id.code === "SA";
        if (this.order.company.country_id.code === "SA") {
            data.image.sa_qr_code = this.order.generateQrcode();
        }
        return data;
    },
});
