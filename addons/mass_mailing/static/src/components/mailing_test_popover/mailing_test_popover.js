import { parseEmail } from "@mail/utils/common/format";
import { useService } from "@web/core/utils/hooks";
import { isEmail } from "@web/core/utils/strings";

import { Component, useState, onWillStart } from "@odoo/owl";

export class MailingTestPopover extends Component {
    static template = "mass_mailing.MailingTestPopover";
    static props = {
        id: { type: Number },
        previewId: { type: Number },
        close: { type: Function },
    };

    setup() {
        this.action = useService("action");
        this.orm = useService("orm");
        this.state = useState({ value: "", error: false });

        onWillStart(async () => {
            const lastTestEmail = await this.orm.call(
                "mailing.mailing.test",
                "get_last_used_test_email",
                [[]]
            );
            if (lastTestEmail) {
                this.state.value = lastTestEmail;
            }
        });
    }

    async sendTestEmail() {
        if (!this.isValidEmail) {
            this.state.error = true;
            return;
        }

        const record = {
            mass_mailing_id: this.props.id,
            email_to: this.state.value,
        };
        const [id] = await this.orm.create("mailing.mailing.test", [record]);

        const context = { preview_id: this.props.previewId };
        const action = await this.orm.call("mailing.mailing.test", "send_mail_test", [id], {
            context: context,
        });
        if (action) {
            await this.action.doAction(action);
        }
        this.closePopover();
    }

    get isValidEmail() {
        const value = parseEmail(this.state.value);
        const email = value ? value[1] : "";
        return isEmail(email);
    }

    closePopover() {
        this.props.close();
    }
}
