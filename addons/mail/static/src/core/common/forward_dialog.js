/** @odoo-module **/

import { prettifyMessageContent } from "@mail/utils/common/format";
import { ForwardedMessage } from "@mail/core/common/forwarded_message";
import { ThreadIcon } from "@mail/core/common/thread_icon";

import { useState } from "@odoo/owl";

import { rpc } from "@web/core/network/rpc";
import { useService } from "@web/core/utils/hooks";
import { isMobileOS } from "@web/core/browser/feature_detection";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

export class ForwardDialog extends Dialog {
    static components = { ForwardedMessage, ThreadIcon, Dialog };
    static template = "mail.ForwardDialog";
    static props = {
        close: Function,
        message: Object,
        thread: Object,
    };

    setup() {
        this.store = useService("mail.store");
        this.message = useState({ text: "" });
        this.state = useState({
            search: "",
            selected: [],
        });
        this.isMobileOS = isMobileOS();
        this.toggleSelection = this.toggleSelection.bind(this);
        this.targets = [];
        this.buildSuggestions();
    }

    buildSuggestions() {
        // const recents = this.store.getSelfRecentChannels();
        this.targets = this.store.getSelfRecentChannels();
    }

    get filteredTargets() {
        const search = this.state.search.toLowerCase();
        return this.targets.filter(
            (t) => t.name.toLowerCase().includes(search) && t.id !== this.props.message.thread.id
        );
    }

    onSearch(ev) {
        this.state.search = ev.target.value;
    }

    clearSearch() {
        if (this.state.search) {
            this.state.search = "";
        }
    }

    toggleSelection(id) {
        const idx = this.state.selected.indexOf(id);
        if (idx === -1) {
            this.state.selected.push(id);
        } else {
            this.state.selected.splice(idx, 1);
        }
    }

    async confirm() {
        const { id: forwarded_from_id } = this.props.message;
        const targetIds = [...this.state.selected]; // clone before close
        const body = await prettifyMessageContent(this.message.text);
        await rpc("/mail/message/forward_to", {
            forwarded_from_id,
            current_body: body,
            target_channels_ids: targetIds,
            body_is_html: true,
        });
        this.props.close();

        if (targetIds.length === 1) {
            const id = targetIds[0];
            this.store["mail.thread"]
                .getOrFetch({ model: "discuss.channel", id })
                .then((thread) => {
                    if (thread) {
                        thread.open({ focus: true });
                    } else {
                        this.env.services.notification.add(
                            _t("This thread is no longer available."),
                            {
                                type: "danger",
                            }
                        );
                    }
                });
        }
    }

    cancel() {
        this.props.close();
    }

    get hasReachedSelectionLimit() {
        return this.state.selected.length >= 5;
    }

    get selectionLimitText() {
        if (this.hasReachedSelectionLimit) {
            return _t("Maximum 5 places at a time.");
        }
        return _t("Select where you would like to share the message.");
    }
}
