/** @odoo-module **/

import { BlockTab } from "@html_builder/sidebar/block_tab";
import { onMounted } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";

patch(BlockTab.prototype, {
    setup() {
        super.setup();

        this.websiteService = useService("website");

        onMounted(() => {
            this._handlePostInstall();
        });
    },

    /**
     * Handles the post-installation of a snippet module.
     * Opens the corresponding snippet group dialog if a module was just installed.
     */
    async _handlePostInstall() {
        const ctx = this.websiteService?.context;
        if (!ctx?.newInstalledModule) return;

        let data;
        try {
            data = JSON.parse(decodeURIComponent(ctx.newInstalledModule));
        } catch {
            console.warn("Invalid format for newInstalledModule:", ctx.newInstalledModule);
            ctx.newInstalledModule = null;
            return;
        }

        ctx.newInstalledModule = null;

        if (data?.type === "titleName" && data?.id) {
            const snippet = this._getSnippetByTitle(data.id);
            if (snippet?.length) {
                await this.onSnippetGroupClick(snippet[0]);
            }
        }
    },

    _getSnippetByTitle(snippetTitle) {
        return this.snippetModel?.snippetGroups?.filter(
            (snippet) => snippet.title === snippetTitle
        ) || [];
    },
});
