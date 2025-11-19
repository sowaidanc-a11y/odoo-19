import { SubChannelList } from "@mail/discuss/core/public_web/sub_channel_list";

import { status } from "@odoo/owl";

import { registry } from "@web/core/registry";
import { Deferred } from "@web/core/utils/concurrency";
import { patch } from "@web/core/utils/patch";
import { effect } from "@web/core/utils/reactive";

let waitForLoadMoreToDisappearDef;
const timeout = 500;
registry.category("web_tour.tours").add("test_discuss_sub_channel_search", {
    steps: () => [
        {
            trigger: "body",
            run() {
                patch(SubChannelList.prototype, {
                    setup() {
                        super.setup(...arguments);
                        effect(
                            (state) => {
                                if (status(this) === "destroyed") {
                                    return;
                                }
                                if (!state.isVisible) {
                                    waitForLoadMoreToDisappearDef?.resolve();
                                }
                            },
                            [this.loadMoreState]
                        );
                    },
                });
            },
        },
        {
            trigger: "button[title='Threads']",
            run: "click",
        },
        {
            trigger: ".o-mail-SubChannelList .o-mail-SubChannelPreview:count(30)",
            async run({ waitFor }) {
                // 30 newest sub channels are loaded initially.
                for (let i = 99; i > 69; i--) {
                    await waitFor(`.o-mail-SubChannelPreview:contains(/^Sub Channel ${i}$/)`, {
                        timeout,
                    });
                    // If any sub channel was added or removed during the previous await, this fails.
                    await waitFor(".o-mail-SubChannelPreview:count(30)");
                }
            },
        },
        {
            trigger: ".o-mail-ActionPanel:has(.o-mail-SubChannelList) .o_searchview_input",
            run: "edit Sub Channel 10",
        },
        {
            trigger:
                ".o-mail-ActionPanel:has(.o-mail-SubChannelList) button[aria-label='Search button']",
            run: "click",
        },
        {
            trigger:
                ".o-mail-SubChannelList .o-mail-SubChannelPreview:count(1):contains(Sub Channel 10)",
            async run() {
                waitForLoadMoreToDisappearDef = new Deferred();
            },
        },
        {
            trigger: ".o_searchview_input",
            run: "clear",
        },
        {
            trigger:
                ".o-mail-SubChannelList .o-mail-SubChannelPreview:count(31):contains(Sub Channel 99)",
            async run({ waitFor }) {
                // Already fetched sub channels are shown in addition to the one
                // that was fetched during the search.
                for (let i = 99; i > 69; i--) {
                    await waitFor(`.o-mail-SubChannelPreview:contains(/^Sub Channel ${i}$/)`, {
                        timeout,
                    });
                }
                await waitFor(".o-mail-SubChannelPreview:contains(/^Sub Channel 10$/)");
                // Ensure lazy loading is still working after a search.
                await waitForLoadMoreToDisappearDef;
                waitForLoadMoreToDisappearDef = new Deferred();
            },
        },
        {
            trigger: ".o-mail-ActionPanel:has(.o-mail-SubChannelList)",
            run: "scroll bottom",
        },
        {
            trigger:
                ".o-mail-SubChannelList .o-mail-SubChannelPreview:count(61):contains(Sub Channel 40)",
            async run({ waitFor }) {
                for (let i = 99; i > 39; i--) {
                    await waitFor(`.o-mail-SubChannelPreview:contains(/^Sub Channel ${i}$/)`, {
                        timeout,
                    });
                }
                await waitForLoadMoreToDisappearDef;
                waitForLoadMoreToDisappearDef = new Deferred();
            },
        },
        {
            trigger: ".o-mail-ActionPanel:has(.o-mail-SubChannelList)",
            run: "scroll bottom",
        },
        {
            trigger:
                ".o-mail-SubChannelList .o-mail-SubChannelPreview:count(90):contains(Sub Channel 11)",
            async run({ waitFor }) {
                for (let i = 99; i > 9; i--) {
                    await waitFor(`.o-mail-SubChannelPreview:contains(/^Sub Channel ${i}$/)`, {
                        timeout,
                    });
                }
                await waitForLoadMoreToDisappearDef;
            },
        },
        {
            trigger: ".o-mail-ActionPanel:has(.o-mail-SubChannelList)",
            run: "scroll bottom",
        },
        {
            trigger:
                ".o-mail-SubChannelList .o-mail-SubChannelPreview:count(100):contains(Sub Channel 0)",
            async run({ waitFor }) {
                for (let i = 99; i >= 0; i--) {
                    await waitFor(`.o-mail-SubChannelPreview:contains(/^Sub Channel ${i}$/)`, {
                        timeout,
                    });
                }
            },
        },
    ],
});

registry.category("web_tour.tours").add("create_thread_for_attachment_without_body", {
    steps: () => [
        {
            content: "Open general channel",
            trigger: '.o-mail-DiscussSidebarChannel-itemName:contains("general")',
            run: "click",
        },
        {
            content: "Drop a file",
            trigger: ".o-mail-DiscussContent-main",
            async run({ dragFiles }) {
                const files = [new File(["hi there"], "file2.txt", { type: "text/plain" })];
                const dropFiles = await dragFiles(files);
                await dropFiles(".o-Dropzone");
            },
        },
        {
            trigger: '.o-mail-AttachmentContainer:not(.o-isUploading):contains("file2.txt")',
        },
        {
            content: "Click on send button",
            trigger: ".o-mail-Composer-mainActions [title='Send']:enabled",
            run: "click",
        },
        {
            content: "Hover on attachment",
            trigger:
                '.o-mail-Message:not(:has(.o-mail-Message-pendingProgress)) .o-mail-AttachmentContainer:contains("file2.txt")',
            run: "hover",
        },
        {
            content: "Click on expand button",
            trigger: '.o-mail-Message [title="Expand"]',
            run: "click",
        },
        {
            content: "Create a new thread",
            trigger: '.o-dropdown-item:contains("Create Thread")',
            run: "click",
        },
        {
            content: "Check a new thread is created",
            trigger: '.o-mail-Discuss:contains("New Thread")',
        },
    ],
});
