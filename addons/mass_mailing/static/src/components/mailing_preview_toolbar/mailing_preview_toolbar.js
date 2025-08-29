import { registry } from "@web/core/registry";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { Component, useState } from "@odoo/owl";

export class MailingPreviewToolbar extends Component {
    static template = "mass_mailing.MailingPreviewToolbar";
    static props = {
        ...standardWidgetProps,
    };

    setup() {
        this.state = useState({
            isMobile: false,
        });
    }

    desktopPreview() {
        this.state.isMobile = false;
        this.env.bus.trigger("PREVIEW:CHANGE_MODE", { isMobile: false });
    }

    mobilePreview() {
        this.state.isMobile = true;
        this.env.bus.trigger("PREVIEW:CHANGE_MODE", { isMobile: true });
    }
}

export const mailingPreviewToolbar = {
    component: MailingPreviewToolbar,
};

registry.category("view_widgets").add("mailing_preview_toolbar", mailingPreviewToolbar);
