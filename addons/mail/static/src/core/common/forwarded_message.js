import { AttachmentList } from "@mail/core/common/attachment_list";
import { MessageLinkPreviewList } from "@mail/core/common/message_link_preview_list";

import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { htmlReplace } from "@web/core/utils/html";

import { Component, useState, markup } from "@odoo/owl";

export class ForwardedMessage extends Component {
    static components = { AttachmentList, MessageLinkPreviewList };
    static props = ["message", "onClick?", "inDialog?"];
    static template = "mail.ForwardedMessage";

    setup() {
        this.store = useService("mail.store");
        this.state = useState({
            displayName: this.props.message.forwarded_from_id?.thread.display_name,
        });
    }

    get displayBody() {
        if (!this.props.message?.richBody) {
            return "";
        }
        if (this.props.inDialog) {
            return htmlReplace(this.props.message.richBody, /<br\s*\/?>/gi, () => markup` `);
        }
        return this.props.message.richBody;
    }

    get bubbleColorClass() {
        const color =
            this.props.message?.bubbleColor || this.props.message?.forwarded_from_id?.bubbleColor;
        return color ? `o-${color}` : undefined;
    }

    openRecord() {
        const showAccessError = () =>
            this.env.services.notification.add(_t("This conversation isn’t available."), {
                type: "danger",
            });
        const thread = this.props.message.forwarded_from_id.thread;
        thread.checkReadAccess().then((hasAccess) => {
            if (hasAccess) {
                thread.highlightMessage = this.props.message.forwarded_from_id;
                thread.open({ focus: true });
            } else {
                showAccessError();
            }
        });
    }
}
