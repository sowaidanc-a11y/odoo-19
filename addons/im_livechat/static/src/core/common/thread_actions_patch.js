import { ThreadAction, threadActionsRegistry } from "@mail/core/common/thread_actions";
import { patch } from "@web/core/utils/patch";

patch(ThreadAction.prototype, {
    _condition({ action, channel, store }) {
        const visitorActions = [
            "fold-chat-window",
            "close",
            "restart",
            "call-settings",
            "meeting-chat",
        ];
        if (
<<<<<<< 8532485516d8da7ad99ce8ecab004c6ce2862728
            channel?.channel_type === "livechat" &&
            !store.self_user &&
||||||| 5ab45d45073463495e517aca9fd061415a73e893
            thread?.channel_type === "livechat" &&
            !store.self_partner &&
=======
            thread?.channel_type === "livechat" &&
            store.self_partner?.main_user_id?.share !== false &&
>>>>>>> 65a7048e2fb6cf91925fbff0f90c5b6e90de802e
            !visitorActions.includes(action.id)
        ) {
            return false;
        }
        return super._condition(...arguments);
    },
});

patch(threadActionsRegistry.get("invite-people"), {
    condition({ channel }) {
        if (channel?.channel_type === "livechat") {
            return super.condition(...arguments) && !channel.livechat_end_dt;
        }
        return super.condition(...arguments);
    },
});

patch(threadActionsRegistry.get("notification-settings"), {
    condition({ channel }) {
        if (channel?.channel_type === "livechat") {
            return super.condition(...arguments) && !channel.livechat_end_dt;
        }
        return super.condition(...arguments);
    },
});

patch(threadActionsRegistry.get("camera-call"), {
    condition({ channel }) {
        if (channel?.channel_type === "livechat") {
            return super.condition(...arguments) && !channel.livechat_end_dt;
        }
        return super.condition(...arguments);
    },
});

patch(threadActionsRegistry.get("call"), {
    condition({ channel }) {
        if (channel?.channel_type === "livechat") {
            return super.condition(...arguments) && !channel.livechat_end_dt;
        }
        return super.condition(...arguments);
    },
});
