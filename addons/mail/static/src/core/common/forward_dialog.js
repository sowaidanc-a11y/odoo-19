/** @odoo-module **/

import { prettifyMessageContent, cleanTerm } from "@mail/utils/common/format";
import { ForwardedMessage } from "@mail/core/common/forwarded_message";
import { ThreadIcon } from "@mail/core/common/thread_icon";
import { useSequential } from "@mail/utils/common/hooks";

import { useState } from "@odoo/owl";

import { rpc } from "@web/core/network/rpc";
import { useService } from "@web/core/utils/hooks";
import { isMobileOS } from "@web/core/browser/feature_detection";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { createElementWithContent } from "@web/core/utils/html";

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
        this.suggestion = useService("mail.suggestion");
        this.message = useState({ text: "" });
        this.state = useState({
            search: "",
            selected: [],
            isLoading: false,
        });
        this.isMobileOS = isMobileOS();
        this.toggleSelection = this.toggleSelection.bind(this);
        this.targets = [];
        this.searchSequential = useSequential();
        this.searchTimeout = null;
        // Start with recent channels
        this.buildSuggestions();
    }

    async buildSuggestions() {
        if (!this.state.search.trim()) {
            this.targets = this.store.getSelfRecentChannels();
            return;
        }
        await this.performSearch();
    }

    async performSearch() {
        const searchTerm = this.state.search.trim();
        if (!searchTerm) {
            this.targets = this.store.getSelfRecentChannels();
            return;
        }

        this.state.isLoading = true;
        try {
            await this.store.channels.fetch();
            await this.searchSequential(async () => {
                const data = await rpc("/discuss/search", { term: searchTerm });
                this.store.insert(data);
            });

            this.buildSearchResults();
        } finally {
            this.state.isLoading = false;
        }
    }

    buildSearchResults() {
        const cleanedTerm = cleanTerm(this.state.search);
        const currentThreadId = this.props.message.thread.id;
        const targets = [];

        if (this.store.self_user) {
            const partners = Object.values(this.store["res.partner"].records).filter(
                (partner) =>
                    partner.main_user_id?.share === false &&
                    cleanTerm(partner.displayName).includes(cleanedTerm)
            );
            const sortedPartners = this.suggestion
                .sortPartnerSuggestions(partners, cleanedTerm)
                .slice(0, 10);

            for (const partner of sortedPartners) {
                const chat = partner.searchChat();
                if (chat && chat.id !== currentThreadId) {
                    targets.push(chat);
                } else if (!chat) {
                    targets.push({ isPartner: true, partner, id: `partner_${partner.id}` });
                }
            }
        }

        // Get channels from search results (exclude chat type and current thread)
        const channels = Object.values(this.store["mail.thread"].records)
            .filter(
                (thread) =>
                    thread.channel?.channel_type &&
                    thread.channel?.channel_type !== "chat" &&
                    cleanTerm(thread.displayName).includes(cleanedTerm) &&
                    thread.id !== currentThreadId
            )
            .sort((c1, c2) => {
                if (c1.self_member_id && !c2.self_member_id) {
                    return -1;
                } else if (!c1.self_member_id && c2.self_member_id) {
                    return 1;
                }
                return c1.id - c2.id;
            })
            .slice(0, 10);

        targets.push(...channels);
        this.targets = targets;
    }

    get filteredTargets() {
        if (!this.state.search.trim()) {
            return this.targets.filter((t) => t.id !== this.props.message.thread.id);
        }
        return this.targets;
    }

    getTargetDisplayName(target) {
        if (target.isPartner) {
            return target.partner.displayName;
        }
        return target.displayName;
    }

    getTargetAvatarUrl(target) {
        if (target.isPartner) {
            return target.partner.avatarUrl;
        }
        return target.parent_channel_id?.avatarUrl ?? target.avatarUrl;
    }

    onSearch(ev) {
        this.state.search = ev.target.value;
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }
        this.searchTimeout = setTimeout(() => {
            this.buildSuggestions();
        }, 200);
    }

    clearSearch() {
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
            this.searchTimeout = null;
        }
        if (this.state.search) {
            this.state.search = "";
            this.buildSuggestions();
        }
    }

    onMessageKeydown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
            ev.preventDefault();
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

    currentMsgHasLinkPreviews(body) {
        const div = createElementWithContent("div", body);
        return Boolean(div.querySelector("a:not([data-oe-model])"));
    }

    async confirm() {
        const { id: forwarded_from_id } = this.props.message;
        const selectedIds = [...this.state.selected]; // clone before close

        // Convert partner selections to channel IDs
        const targetChannelIds = [];
        for (const selectedId of selectedIds) {
            if (typeof selectedId === "string" && selectedId.startsWith("partner_")) {
                const partnerId = parseInt(selectedId.replace("partner_", ""));
                const partner = this.store["res.partner"].get(partnerId);
                if (partner) {
                    // Check if chat exists, if not create it
                    let chat = partner.searchChat();
                    if (!chat) {
                        chat = await this.store.joinChat(partnerId, false);
                    }
                    if (chat) {
                        targetChannelIds.push(chat.id);
                    }
                }
            } else {
                targetChannelIds.push(selectedId);
            }
        }

        if (targetChannelIds.length === 0) {
            return;
        }

        const body = await prettifyMessageContent(this.message.text);
        const forwarded_msg = this.store["mail.message"].get(forwarded_from_id);

        await rpc("/mail/message/forward_to", {
            forwarded_from_id,
            current_body: body,
            target_channels_ids: targetChannelIds,
            has_body_link: body ? this.currentMsgHasLinkPreviews(body) : false,
            has_original_link: forwarded_msg?.hasLink,
        });
        this.props.close();

        if (targetChannelIds.length === 1) {
            const id = targetChannelIds[0];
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
        return this.hasReachedSelectionLimit
            ? _t("Maximum 5 places at a time.")
            : _t("Select where you would like to share the message.");
    }
}
