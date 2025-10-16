import { BaseOptionComponent, useDomState } from "@html_builder/core/utils";
import { onWillStart, toRaw, useRef } from "@odoo/owl";
import { useSortable } from "@web/core/utils/sortable_owl";
import { user } from "@web/core/user";
import { ResCompanyUpdateDialog } from "../components/company_update_dialog";

export class SocialMediaLinks extends BaseOptionComponent {
    static template = "mass_mailing.SocialMediaLinks";
    static dependencies = ["massMailingSocialMediaOptionPlugin"];
    static name = "social_media_links";
    static selector = ".s_social_media";

    /** @override */
    setup() {
        super.setup();
        this.companies = user.allowedCompanies;
        this.rootRef = useRef("root");

        onWillStart(async () => {
            this.canEditCompanies = await user.checkAccessRight("res.company", "write");
        });

        this.domState = useDomState((editingElement) => {
            const shownLinks = Object.fromEntries(
                Array.from(editingElement.querySelectorAll("a[data-platform]")).map((el) => [
                    el.dataset.platform,
                    {
                        href: el.href,
                        active: true,
                        custom:
                            el.dataset.platform.includes("customLink-") ||
                            !this.baseMedias[el.dataset.platform],
                    },
                ])
            );
            if (
                this.domState.medias?.length &&
                this.domState.companyId === editingElement.dataset.companyId
            ) {
                const platformsToRemove = [];
                this.domState.medias.forEach(([platform, mediaInfo], index) => {
                    mediaInfo.active = !!shownLinks[platform];
                    if (mediaInfo.active) {
                        delete shownLinks[platform];
                    } else if (mediaInfo.custom) {
                        platformsToRemove.push(index);
                    }
                });
                for (const index of platformsToRemove) {
                    this.domState.medias.splice(index, 1);
                }
                for (const [notFoundPlatform, mediaInfo] of Object.entries(shownLinks)) {
                    this.domState.medias.push([notFoundPlatform, mediaInfo]);
                }
                return;
            }
            const notShownLinks = {};
            for (const media in this.baseMedias) {
                if (!shownLinks[media]) {
                    notShownLinks[media] = {
                        href: this.baseMedias[media],
                        active: false,
                    };
                }
            }
            const customLinks = Object.fromEntries(
                Array.from(editingElement.querySelectorAll("a[data-platform*='customLink-']")).map(
                    (el) => [el.dataset.platform, { href: el.href, custom: true }]
                )
            );
            Object.assign(shownLinks, notShownLinks, customLinks);
            return {
                medias: Object.entries(shownLinks),
                companyId: editingElement.dataset.companyId,
            };
        });
        useSortable({
            ref: this.rootRef,
            elements: ".hb-row",
            handle: ".o_drag_handle",
            cursor: "grabbing",
            placeholderClasses: ["d-table-row"],
            onDrop: ({ next, element }) => {
                const nextPlatform = next?.querySelector("[data-sortable-platform]")?.dataset
                    .sortablePlatform;
                const elementPlatform = element.querySelector("[data-sortable-platform]").dataset
                    .sortablePlatform;
                const index = this.getIndex(elementPlatform, false);
                const nextIndex = this.getIndex(nextPlatform, false);
                const [media] = this.domState.medias.splice(index, 1);
                this.domState.medias.splice(nextIndex, 0, media);
                if (!media[1].active) {
                    return;
                }

                this.dependencies.massMailingSocialMediaOptionPlugin.reorderSocialMediaLinks({
                    editingElement: this.env.getEditingElement(),
                    platform: elementPlatform,
                    platformAfter: nextPlatform,
                });
            },
        });
    }

    updateCompany() {
        const fields = this.baseMedias;
        const mappedFields = {};
        for (const field in fields) {
            mappedFields[`social_${field}`] = fields[field];
        }
        this.services.dialog.add(ResCompanyUpdateDialog, {
            fields: this.baseMedias,
            resId: parseInt(this.domState.companyId),
            onRecordSaved: (state) => {
                const editingElement = this.env.getEditingElement();
                const platformLinks = editingElement.querySelectorAll(
                    "[data-platform]:not([data-platform*=customLink-])"
                );
                platformLinks.forEach((link) => {
                    const platform = link.dataset.platform;
                    if (state[platform]) {
                        link.setAttribute("href", state[`social_${platform}`]);
                    }
                });
            },
        });
    }

    get medias() {
        return Object.fromEntries(this.domState.medias);
    }

    getIndex(platform, returnLastActiveIndex = true) {
        if (!platform) {
            return -1;
        }
        const allMedias = toRaw(this.domState).medias;
        let lastActiveMediaIndex;
        const index = allMedias.findIndex(([mediaPlatform, mediaInfo], index) => {
            if (mediaInfo.active || mediaInfo.custom) {
                lastActiveMediaIndex = index;
            }
            return mediaPlatform === platform;
        });
        if (index < 0 || !returnLastActiveIndex) {
            return index;
        }
        const mediaInfo = allMedias.at(index)[1];
        return mediaInfo.active || mediaInfo.custom ? index : lastActiveMediaIndex;
    }

    get baseMedias() {
        return this.dependencies["massMailingSocialMediaOptionPlugin"].getMedias();
    }
}
