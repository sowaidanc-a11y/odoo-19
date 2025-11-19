import { PosStore } from "@point_of_sale/app/store/pos_store";
import { qrCodeSrc } from "@point_of_sale/utils";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    getReceiptHeaderData(order) {
        const result = super.getReceiptHeaderData(...arguments);
        if (order && order.isSACompany && !result.is_settlement) {
            // is_settlement is assigned in super l10n_sa_pos
            // note: Skips entirely if journal is not onboarded or electronic invoicing is not selected
            result.not_legal =
                (!order.l10n_sa_invoice_qr_code_str || order.l10n_sa_invoice_edi_state !== "sent") && !order.l10n_sa_invoice_is_phase1;
            result.qr_code = result.not_legal ? "" : qrCodeSrc(order.l10n_sa_invoice_qr_code_str);
        }
        return result;
    },
});
