import { Component, onWillStart, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";

export class ResCompanyUpdateDialog extends Component {
    static template = "mass_mailing.CompanyUpdateDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        resId: Number,
        fields: { type: Object, optional: true },
        onRecordSaved: { type: Function, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({});
        onWillStart(async () => {
            this.fieldNames = [
                {
                    displayName: "X Account",
                    name: "social_twitter",
                },
                {
                    displayName: "Facebook Account",
                    name: "social_facebook",
                },
                {
                    displayName: "Github Account",
                    name: "social_github",
                },
                {
                    displayName: "Linkedin Account",
                    name: "social_linkedin",
                },
                {
                    displayName: "Youtube Account",
                    name: "social_youtube",
                },
                {
                    displayName: "Instagram Account",
                    name: "social_instagram",
                },
                {
                    displayName: "Tiktok Account",
                    name: "social_tiktok",
                },
                {
                    displayName: "Discord Account",
                    name: "social_discord",
                },
            ];
            this.fieldNames.forEach(
                ({ name }) => (this.state[name] = this.props.fields?.[name] ?? "")
            );
        });
    }

    async clickOnSave() {
        await this.orm.call("res.company", "update_social_links", [this.props.resId], {
            social_links: this.state,
        });
        this.props.onRecordSaved(this.state);
        this.props.close();
    }
    cancel() {
        this.props.onCancel();
        this.props.close();
    }
}
