import { registry } from "@web/core/registry";
import { ShareTargetItem } from "@web/webclient/share_target/share_target_item";

export class CrmShareTargetItem extends ShareTargetItem {
    static name = "Lead";

    get modelName() {
        return "crm.lead";
    }
}

registry.category("share_target_items").add("crm", CrmShareTargetItem);
