import { HtmlViewer } from "@html_editor/components/html_viewer/html_viewer";
import { HtmlField } from "@html_editor/fields/html_field";
import { onWillStart } from "@odoo/owl";

import { Pager } from "@web/core/pager/pager";
import { RecordSelector } from "@web/core/record_selectors/record_selector";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class MailTemplatePreviewBodyHtmlViewer extends HtmlViewer {
    updateIframeContent(content) {
        super.updateIframeContent(content);
        this.resizeIframe();
    }

    resizeIframe() {
        const iframe = this.iframeRef.el;
        // remove d-none before measuring height
        iframe.classList.remove("d-none");
        const height = Math.ceil(
            iframe.contentDocument.querySelector("html").getBoundingClientRect().height
        );
        iframe.style.height = height + "px";
    }
}
class MailTemplatePreviewBodyField extends HtmlField {
    static components = {
        ...super.components,
        HtmlViewer: MailTemplatePreviewBodyHtmlViewer,
        RecordSelector,
        Pager,
    };
    static template = "mail.MailTemplatePreviewBodyField";

    setup() {
        super.setup();
        this.action = useService("action");
        this.notification = useService("notification");
        this.orm = useService("orm");

        onWillStart(async () => {
            this.ids = [this.currentResId];
            // Load other records to enable navigation
            const records = await this.orm.searchRead(
                this.props.record.data.resource_ref.resModel,
                [["id", "!=", this.currentResId]],
                ["id"],
                { limit: 9 }
            );
            records.map((r) => this.ids.push(r.id));
        });
    }

    get currentResId() {
        return this.props.record.data.resource_ref.resId;
    }

    set currentResId(value) {
        this.props.record.update({
            resource_ref: {
                resModel: this.props.record.data.resource_ref.resModel,
                resId: value,
                displayName: this.props.record.data.resource_ref.displayName,
            },
        });
    }
    get multiRecordSelectorProps() {
        return {
            domain: [["id", "in", this.ids]],
            fieldString: this.props.record.data.resource_ref.resModel,
            resId: this.currentResId,
            resModel: this.props.record.data.resource_ref.resModel,
            update: (resId) => {
                this.currentResId = resId;
            },
        };
    }

    get pagerProps() {
        return {
            limit: 1,
            offset: this.ids.indexOf(this.currentResId),
            total: this.ids.length,
        };
    }

    updatePager({ offset }) {
        this.currentResId = this.ids[offset];
    }
}

export const mailTemplatePreviewBodyField = {
    component: MailTemplatePreviewBodyField,
};

registry.category("fields").add("mail_template_preview_body", mailTemplatePreviewBodyField);
