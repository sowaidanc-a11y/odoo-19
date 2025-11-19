import { DiscussApp } from "@mail/core/public_web/discuss_app_model";
import { fields } from "@mail/core/common/record";

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { debounce } from "@web/core/utils/timing";

// Looking for help subscription is triggered when the sidebar category is
// opened, and when the discuss app is active. To avoid unsubscribing right away
// when the user closes the sidebar or switches to another app, wait for 5
// minutes before unsubscribing.
export const LFH_UNSUBSCRIBE_DELAY = 5 * 60 * 1000;
const debouncedUnsubscribeLivechatHelp = debounce((discussApp) => {
    if (discussApp.livechatHelpEnabled) {
        discussApp.store.env.services.bus_service.deleteChannel("im_livechat.looking_for_help");
    }
    discussApp.livechatHelpEnabled = false;
    discussApp.livechatLookingForHelpCategory?.threads
        .filter(
            (thread) =>
                thread.channel && !thread.channel.self_member_id && !thread.channel.isLocallyPinned
        )
        .forEach((thread) => thread.delete());
}, LFH_UNSUBSCRIBE_DELAY);

patch(DiscussApp.prototype, {
    setup(env) {
        super.setup(...arguments);
        this.defaultLivechatCategory = fields.One("DiscussAppCategory", {
            compute() {
                return {
                    extraClass: "o-mail-DiscussSidebarCategory-livechat",
                    hideWhenEmpty: true,
                    icon: "fa fa-commenting-o",
                    id: `im_livechat.category_default`,
                    name: _t("Livechat"),
                    sequence: 21,
                };
            },
            eager: true,
        });
        this.livechatLookingForHelpCategory = fields.One("DiscussAppCategory", {
            compute() {
                if (!this.store.has_access_livechat) {
                    return null;
                }
                return {
                    extraClass: "o-mail-DiscussSidebarCategory-livechatNeedHelp",
                    icon: "fa fa-exclamation-circle",
                    id: `im_livechat.sidebar_category_need_help`,
                    name: _t("Looking for help"),
                    sequence: 15,
                };
            },
            eager: true,
        });
        this.livechatHelpActive = fields.Attr(false, {
            compute() {
                return (
                    this.livechatLookingForHelpCategory?.open &&
                    !this.livechatLookingForHelpCategory.hidden &&
                    this.isActive
                );
            },
            onUpdate() {
                if (!this.livechatHelpActive) {
                    debouncedUnsubscribeLivechatHelp(this);
                    return;
                }
                debouncedUnsubscribeLivechatHelp.cancel();
                if (!this.livechatHelpEnabled) {
                    this.store.env.services.bus_service.addChannel("im_livechat.looking_for_help");
                    this.store.fetchStoreData("/im_livechat/looking_for_help");
                    this.livechatHelpEnabled = true;
                }
            },
        });
        this.livechatHelpEnabled = false;
        this.lastThread = fields.One("Thread");
        this.livechats = fields.Many("Thread", { inverse: "appAsLivechats" });
    },

    _threadOnUpdate() {
        if (
            this.lastThread?.notEq(this.thread) &&
            (this.lastThread.livechat_status === "need_help" || this.lastThread.unpinOnThreadSwitch)
        ) {
            this.lastThread.isLocallyPinned = false;
        }
        if (this.thread?.livechat_status === "need_help" && !this.thread.self_member_id) {
            this.thread.isLocallyPinned = true;
        }
        this.lastThread = this.thread;
        super._threadOnUpdate();
    },
});
