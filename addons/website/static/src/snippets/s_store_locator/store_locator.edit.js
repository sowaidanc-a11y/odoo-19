import { registry } from "@web/core/registry";
import { StoreLocator } from "./store_locator";

const StoreLocatorEdit = (I) =>
    class extends I {
        start() {
            const locationList = JSON.parse(this.el.dataset.renderListItems || "[]");
            if (locationList.length) {
                super.start();
            } else {
                this.renderAt("website.locationSelector.listIsEmpty");
            }
        }
    };

registry.category("public.interactions.edit").add("website.store_locator_edit", {
    Interaction: StoreLocator,
    mixin: StoreLocatorEdit,
});
