import { Component, onWillDestroy, onWillStart, useState, useSubEnv } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { generatePdfThumbnail } from "@web/core/utils/pdfjs";
import { ShareTargetItem } from "@web/webclient/share_target/share_target_item";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

export class ShareTargetDialog extends Component {
    static template = "web.ShareTargetDialog";
    static components = { Dialog, ShareTargetItem };
    static props = {
        close: { type: Function },
        files: { type: Array, element: File },
    };

    setup() {
        super.setup();
        this._t = _t;
        this.menu = useService("menu");
        const shareTargetItemsOrder = {
            Expense: 1,
            Bill: 2,
            "Time Off Request": 3,
            Lead: 4,
            Task: 5,
            "To-Do": 6,
        };
        this.shareTargetItems = registry
            .category("share_target_items")
            .getAll()
            .sort(({ name: nameA }, { name: nameB }) => {
                const orderA = shareTargetItemsOrder[nameA];
                const orderB = shareTargetItemsOrder[nameB];
                if (orderA && orderB) {
                    return orderA - orderB;
                }
                // Handle no existing share_target_items priority but put them at the end,
                // while keeping them sorted alphabetically among themselves.
                if (orderA) {
                    return -1;
                }
                if (orderB) {
                    return 1;
                }
                if (nameA < nameB) {
                    return -1;
                }
                if (nameA > nameB) {
                    return 1;
                }
                return 0;
            });
        this.state = useState({
            selectedShareTargetItemIndex: 0,
            previewFileUrl: URL.createObjectURL(this.props.files[0]),
            previewFileIndex: 0,
        });
        this.hooks = {
            save: async () => {},
        };
        useSubEnv({
            setHook: (hooks) => {
                this.hooks = hooks;
            },
        });
        onWillStart(async () => {
            // generate preview if we use pdf
            if (this.previewFile.type.includes("pdf")) {
                await this._generatePdfPreview();
            }
        });
        onWillDestroy(() => URL.revokeObjectURL(this.state.previewFileUrl));
    }

    async _generatePdfPreview() {
        const { thumbnail } = await generatePdfThumbnail(this.state.previewFileUrl, {
            height: 768,
            width: 768,
        });
        URL.revokeObjectURL(this.state.previewFileUrl);
        this.state.previewFileUrl = `data:image/jpeg;base64,${thumbnail}`;
    }

    get previewFile() {
        return this.props.files[this.state.previewFileIndex];
    }

    isSelectedShareTarget(name) {
        return this.shareTargetItems[this.state.selectedShareTargetItemIndex].name === name;
    }

    onSelectedApp(name) {
        const index = this.shareTargetItems.findIndex(
            (shareTargetItem) => shareTargetItem.name === name
        );
        if (index > -1) {
            this.state.selectedShareTargetItemIndex = index;
        }
    }

    async save() {
        await this.hooks.save();
        this.props.close();
    }
}
