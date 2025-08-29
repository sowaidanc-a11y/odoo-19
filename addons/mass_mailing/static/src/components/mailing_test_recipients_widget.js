import { registry } from "@web/core/registry";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { usePopover } from "@web/core/popover/popover_hook";
import { Component, xml } from "@odoo/owl";

import { MailingTestPopover } from "./mailing_test_popover/mailing_test_popover";

export class MailingTestRecipientsWidget extends Component {
    static template = xml`
        <t t-if="props.record.evalContext.preview_for">
            <button role="button" class="btn btn-primary mb-2" t-on-click="openPopover">Send a test email</button>
        </t>
    `;
    static props = {
        ...standardWidgetProps,
    };

    setup() {
        this.popover = usePopover(MailingTestPopover);
    }

    openPopover(ev) {
        const previewId = this.props.record.evalContext.preview_for.split(",")[1];
        this.popover.open(ev.currentTarget, {
            id: this.props.record.data.mass_mailing_id.id,
            previewId: parseInt(previewId),
        });
    }
}

export const mailingTestWidget = {
    component: MailingTestRecipientsWidget,
};

registry.category("view_widgets").add("mailing_test_popover", mailingTestWidget);
