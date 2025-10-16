import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { Plugin } from "@html_editor/plugin";
import { withSequence } from "@html_editor/utils/resource";
import { SNIPPET_SPECIFIC, TITLE_LAYOUT_SIZE } from "@html_builder/utils/option_sequence";
import { SocialMediaLinks } from "../options/social_media_links";
import { SocialMediaOptions } from "../options/social_media_option";
import { renderToElement } from "@web/core/utils/render";
import { BuilderAction } from "@html_builder/core/builder_action";
import { uniqueId } from "@web/core/utils/functions";
import { ResCompanyUpdateDialog } from "../components/company_update_dialog";

class MassMailingSocialMediaOptionPlugin extends Plugin {
    static id = "massMailingSocialMediaOptionPlugin";
    static shared = [
        "fetchRecordedSocialMedia",
        "getMedias",
        "renderSocialMediaLink",
        "reorderSocialMediaLinks",
    ];
    resources = {
        builder_options: [
            withSequence(TITLE_LAYOUT_SIZE, SocialMediaOptions),
            withSequence(SNIPPET_SPECIFIC, SocialMediaLinks),
        ],
        builder_actions: {
            AddSocialMediaLinkAction,
            ChangeCompanyAction,
            RemoveCustomSocialMediaLinkAction,
            ToggleSocialMediaLinkAction,
            UpdateSocialMediaLinksAction,
        },
        so_content_addition_selector: [".s_share", ".s_social_media"],
        on_snippet_dropped_handlers: this.onSnippetDropped.bind(this),
        content_editable_selectors: [
            ".s_social_media a > i",
            ".s_social_media .s_social_media_title",
        ],
    };

    setup() {
        this.fetchRecordedSocialMedia(user.activeCompany.id);
    }

    async onSnippetDropped({ snippetEl }) {
        const companyId = user.activeCompany.id;
        snippetEl.setAttribute("data-company-id", companyId);
        const medias = await this.fetchRecordedSocialMedia(companyId);
        if (!Object.values(medias).length) {
            this.handleNoSocialLinks(snippetEl, companyId);
            return;
        }

        for (const [platform, href] of Object.entries(medias)) {
            if (snippetEl.querySelector(`[data-platform="${platform}"]`) || !href) {
                continue;
            }
            const element = this.renderSocialMediaLink(platform, href);
            snippetEl.lastElementChild.after(element);
        }
    }

    async handleNoSocialLinks(snippetEl, companyId) {
        const canWriteOnCompany = await user.checkAccessRight("res.company", "write");
        const canReadOnFields = await user.checkAccessRight("ir.model.fields", "read");
        if (!canWriteOnCompany || !canReadOnFields) {
            for (const [platform, href] of Object.entries(this.baseMediaValues)) {
                const newLinkElement = this.renderSocialMediaLink(platform, href);
                newLinkElement.dataset.platform = `customLink-${platform}`;
                snippetEl.lastElementChild.after(newLinkElement);
            }
        } else {
            let saved;
            this.services.dialog.add(
                ResCompanyUpdateDialog,
                {
                    resId: companyId,
                    onRecordSaved: (state) => {
                        const mediaList = this.platforms.map((platform) => [
                            platform,
                            state[platform],
                        ]);
                        const elements = [];
                        for (const [platform, href] of mediaList) {
                            if (!href) {
                                continue;
                            }
                            this.medias[platform] = href;
                            elements.push(this.renderSocialMediaLink(platform, href));
                        }
                        snippetEl.lastElementChild.after(...elements);
                        saved = true;
                    },
                },
                {
                    onClose: () => {
                        if (!saved) {
                            snippetEl.remove();
                        }
                    },
                }
            );
        }
    }

    renderSocialMediaLink(platform, href) {
        // remove `social_` prefix if necessary for the icon.
        const iconName = platform.startsWith("social_") ? platform.slice(7) : platform;
        const element = renderToElement("mass_mailing.social_media_link", {
            href: href || "",
            platform,
            icon: `fa-${iconName}`,
        });
        return element;
    }

    reorderSocialMediaLinks({ editingElement, platform, platformAfter }) {
        const elementAfter = editingElement.querySelector(`[data-platform="${platformAfter}"]`);
        const element = editingElement.querySelector(`[data-platform="${platform}"]`);
        if (elementAfter) {
            elementAfter.before(element);
        } else {
            editingElement.append(element);
        }
    }

    /** @returns {Array[string]} */
    get platforms() {
        return [
            "social_twitter",
            "social_facebook",
            "social_github",
            "social_linkedin",
            "social_youtube",
            "social_instagram",
            "social_tiktok",
            "social_discord",
        ];
    }

    get baseMediaValues() {
        return {
            twitter: "https://twitter.com/Odoo",
            facebook: "https://www.facebook.com/Odoo",
            linkedin: "https://www.linkedin.com/company/odoo",
        };
    }

    /** @param {integer} companyId */
    async fetchRecordedSocialMedia(companyId) {
        const records = await this.services.orm.read("res.company", [companyId], this.platforms);
        const medias = {};
        for (const [fieldName, href] of Object.entries(records[0])) {
            if (!href) {
                continue;
            }
            const matches = fieldName.match(/social_(\w+)/);
            if (matches) {
                const platform = matches[0];
                if (this.platforms.includes(platform)) {
                    medias[platform] = href;
                }
            }
        }
        this.medias = medias;
        return medias;
    }

    getMedias() {
        return { ...this.medias };
    }
}

class UpdateSocialMediaLinksAction extends BuilderAction {
    static id = "updateSocialMediaLinks";
    static dependencies = ["massMailingSocialMediaOptionPlugin"];
    apply({ editingElement, params: { mainParam: platform }, value }) {
        const linkToEdit = editingElement.querySelector(`a[data-platform='${platform}']`);
        if (!linkToEdit) {
            return;
        }
        linkToEdit.setAttribute("href", value);
    }
    getValue({ editingElement, params: { mainParam: platform } }) {
        const linkToEdit = editingElement.querySelector(`a[data-platform='${platform}']`);
        if (!linkToEdit) {
            return this.dependencies.massMailingSocialMediaOptionPlugin.getMedias()[platform] ?? "";
        }
        return linkToEdit.getAttribute("href");
    }
}

class ChangeCompanyAction extends BuilderAction {
    static id = "changeCompany";
    static dependencies = ["massMailingSocialMediaOptionPlugin"];
    async apply({ editingElement, params: company }) {
        if (this.isApplied(...arguments)) {
            return;
        }
        const baseMedias =
            await this.dependencies.massMailingSocialMediaOptionPlugin.fetchRecordedSocialMedia(
                company.id
            );
        const allLinks = [];
        for (const [platform, href] of Object.entries(baseMedias)) {
            const newLinkElement =
                this.dependencies.massMailingSocialMediaOptionPlugin.renderSocialMediaLink(
                    platform,
                    href
                );
            allLinks.push(newLinkElement);
        }
        editingElement
            .querySelectorAll("a[data-platform]:not([data-platform*='customLink-'])")
            .forEach((element) => {
                element.remove();
            });
        editingElement.firstElementChild.after(...allLinks);
        editingElement.dataset.companyId = company.id;
    }
    isApplied({ editingElement, params: company }) {
        return parseInt(editingElement.dataset.companyId) === company.id;
    }
}

class ToggleSocialMediaLinkAction extends BuilderAction {
    static id = "toggleSocialMediaLink";
    static dependencies = ["massMailingSocialMediaOptionPlugin"];
    apply({ editingElement, params: { platform, getIndex } }) {
        const editingLink = editingElement.querySelector(`[data-platform="${platform}"]`);
        const href = this.dependencies.massMailingSocialMediaOptionPlugin.getMedias()[platform];
        const newLinkElement =
            this.dependencies.massMailingSocialMediaOptionPlugin.renderSocialMediaLink(
                platform,
                href
            );

        if (editingLink) {
            editingLink.remove();
        } else if (getIndex() === undefined) {
            editingElement.querySelector("[data-platform]:first-of-type").before(newLinkElement);
        } else {
            const indexedLink = editingElement.querySelector(
                `[data-platform]:nth-of-type(${getIndex() + 1})`
            );
            indexedLink.after(newLinkElement);
        }
    }
    isApplied({ editingElement, params }) {
        return editingElement.querySelector(`[data-platform="${params.platform}"]`) !== null;
    }
}

class RemoveCustomSocialMediaLinkAction extends BuilderAction {
    static id = "removeCustomMediaLink";
    apply({ editingElement, params: { platform } }) {
        const link = editingElement.querySelector(`[data-platform="${platform}"]`);
        link.remove();
    }
}

class AddSocialMediaLinkAction extends BuilderAction {
    static id = "addSocialMediaLink";
    apply({ editingElement }) {
        const newLinkElement = renderToElement("mass_mailing.social_media_link", {
            href: "https://www.example.com",
            platform: uniqueId("customLink-"),
            icon: "fa-home",
        });
        editingElement.lastElementChild.after(newLinkElement);
    }
}

registry
    .category("mass_mailing-plugins")
    .add(MassMailingSocialMediaOptionPlugin.id, MassMailingSocialMediaOptionPlugin);
