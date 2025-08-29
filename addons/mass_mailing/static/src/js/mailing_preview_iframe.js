import { registry } from "@web/core/registry";
import { onMounted, useState } from "@odoo/owl";
import { useBus } from "@web/core/utils/hooks";

import { IframeWrapperField } from "@web/views/fields/iframe_wrapper/iframe_wrapper_field";

export class MailingPreviewIframe extends IframeWrapperField {
    static template = "mass_mailing.MailingPreviewIframe";

    setup() {
        super.setup();
        this.state = useState({
            isMobile: false,
        });

        useBus(this.env.bus, "PREVIEW:CHANGE_MODE", (ev) => {
            this.state.isMobile = ev.detail.isMobile;
            this.updateIframeSize();
        });

        onMounted(() => {
            if (this.env.isSmall) {
                this.state.isMobile = true;
            }
            this.updateIframeSize();
            this.disableLinks(this.iframeRef.el.contentDocument.body.querySelectorAll("a"));
        });
    }

    updateIframeSize() {
        const iframe = this.iframeRef.el;
        const wrapper = iframe.parentElement;
        if (this.state.isMobile) {
            iframe.style.width = "367px";
            iframe.style.height = "668px";
            iframe.style.transform = "";
        } else {
            // force iframe parent div width when switch back from mobile
            wrapper.style.width = "100%";
            const realWidth = 1440;
            const containerWidth = wrapper.clientWidth;
            const scale = containerWidth / realWidth;
            iframe.style.width = `${realWidth}px`;
            iframe.style.transform = `scale(${scale})`;
            iframe.style.transformOrigin = "top left";
            iframe.style.height = "100vh";
        }
    }

    disableLinks(links) {
        for (const link of links) {
            link.addEventListener("click", (e) => e.preventDefault());
        }
    }
}

export const mailingPreviewIframe = {
    component: MailingPreviewIframe,
    supportedTypes: ["html"],
};

registry.category("fields").add("mailing_preview_iframe", mailingPreviewIframe);
