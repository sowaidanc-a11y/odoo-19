import { PortalOption, PortalCardVisibleOption } from "./portal_option";
import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";
import { withSequence } from "@html_editor/utils/resource";
import { StyleAction } from "@html_builder/core/core_builder_action_plugin";
import { BuilderAction } from "@html_builder/core/builder_action";

class PortalOptionPlugin extends Plugin {
    static id = "PortalOption";
    static dependencies = ["customizeWebsite"];

    resources = {
        builder_options: [withSequence(1, PortalOption), withSequence(2, PortalCardVisibleOption)],
        builder_actions: {
            SetStylePortalCardAction,
            ToggleCardVisibleOptionAction,
        },
    };
}

class SetStylePortalCardAction extends StyleAction {
    static id = "setStylePortalCard";
    static dependencies = ["customizeWebsite", "color"];
    setup() {
        this.preview = false;
        this.dependencies.customizeWebsite.withCustomHistory(this);
    }

    async apply({ params, value }) {
        const styleName = params.mainParam;
        const variableMap = {
            "border-style": "portal-card-border-style",
            "border-radius": "portal-card-border-radius",
            "border-width": "portal-card-border-width",
            "border-color": "portal-card-border-color",
        };

        if (styleName in variableMap) {
            if (styleName === "border-color") {
                return this.dependencies.customizeWebsite.customizeWebsiteColors({
                    [variableMap[styleName]]: value,
                });
            } else {
                return this.dependencies.customizeWebsite.customizeWebsiteVariables({
                    [variableMap[styleName]]: value,
                });
            }
        }
    }
}
class ToggleCardVisibleOptionAction extends BuilderAction {
    static id = "toggleCardVisibleOption";
    setup() {
        this.reload = {};
    }

    apply({ value }) {
        this.toggleCardVisibility(value, true);
    }

    clean({ value }) {
        this.toggleCardVisibility(value, false);
    }

    async toggleCardVisibility(value, show) {
        await this.services.orm.write("portal.entry", [parseInt(value)], {
            show_in_portal: show,
        });
    }

    isApplied({ editingElement, value }) {
        return !!editingElement.querySelector(`[data-id='${value}']`);
    }
}
registry.category("website-plugins").add(PortalOptionPlugin.id, PortalOptionPlugin);
