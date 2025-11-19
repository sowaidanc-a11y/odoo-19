import { LinkPopover } from "@html_editor/main/link/link_popover";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { AutoComplete } from "@web/core/autocomplete/autocomplete";
import { patch } from "@web/core/utils/patch";
import { useChildRef } from "@web/core/utils/hooks";
import wUtils from "@website/js/utils";
import { useEffect } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { session } from "@web/session";

/**
 * The goal of this patch is to handle the URL autocomplete in the LinkPopover
 * component. The URL autocomplete is used to suggest internal links, anchors.
 * Before, the autocomplete was implemented as another OWL app. Now with this
 * patch, URL autocomplete is implemented as a child component.
 */

/**
 * this class is used to create a new autocomplete component that will be used
 * in the LinkPopover component. Similar with AutoCompleteWithPages but it has
 * two new props:
 * - inputClass: to change the style of the input element in autocomplete
 * - updateValue: to update the URL of the link element
 */
export class AutoCompleteInLinkPopover extends AutoComplete {
    static props = {
        ...AutoComplete.props,
        inputClass: { type: String, optional: true },
        updateValue: { type: Function, optional: true },
    };
    static template = "website.AutoCompleteInLinkPopover";

    // overwrite the div class to avoid breaking the popover style
    get autoCompleteRootClass() {
        return `${super.autoCompleteRootClass} col`;
    }

    // apply classes on the input element in autocomplete
    get inputClass() {
        return this.props.inputClass || "o_input pe-3";
    }

    /**
     * @override
     */
    onInput() {
        super.onInput();
        this.props.updateValue(this.targetDropdown.value);
    }
}

patch(LinkPopover, {
    components: { ...LinkPopover.components, AutoCompleteInLinkPopover },
});

/* patch the LinkPopover component to maintain the option source for the
 * AutoCompleteInLinkPopover component. Also we make sure state.url is updated
 * when the user enters text in the autocomplete and selects an option from the
 * autocomplete.
 */
patch(LinkPopover.prototype, {
    setup() {
        super.setup();
        this.urlRef = useChildRef();
        useEffect(
            (el) => {
                if (el && (this.state.isImage || (!this.state.url && this.state.label))) {
                    el.focus();
                }
            },
            () => [this.urlRef.el]
        );
    },

    /**
     * Extract relevant visual CSS properties from a button element.
     *
     * @param {HTMLElement} buttonEl - The button element to extract styles from
     * @returns {Object} The filtered set of computed CSS properties
     */
    extractStyle(buttonEl) {
        const computed = window.getComputedStyle(buttonEl);
        const styleObj = {};

        // Extract only relevant visual properties
        for (const prop of computed) {
            const value = computed.getPropertyValue(prop);
            if (value && !/^(font|color|border|background|padding|text-transform)/.test(prop)) {
                continue;
            }
            styleObj[prop] = value;
        }
        return styleObj;
    },

    get sources() {
        return [this.optionsSource];
    },

    get optionsSource() {
        return {
            placeholder: _t("Loading..."),
            options: this.loadOptionsSource.bind(this),
            optionSlot: "urlOption",
        };
    },

    async loadOptionsSource(term) {
        const makeItem = (item) => ({
            cssClass: "ui-autocomplete-item",
            label: item.label,
            onSelect: this.onSelect.bind(this, item.value),
            data: { icon: item.icon || false, isCategory: false },
        });

        if (term[0] === "#") {
            const anchors = await wUtils.loadAnchors(
                term,
                this.props.linkElement.ownerDocument.body
            );
            return anchors.map((anchor) => makeItem({ label: anchor, value: anchor }), this);
        } else if (term.startsWith("http") || term.length === 0) {
            // avoid useless call to /website/get_suggested_links
            return [];
        }

        const res = await rpc("/website/get_suggested_links", {
            needle: term,
            limit: 15,
        });
        const choices = [];
        for (const page of res.matching_pages) {
            choices.push(makeItem(page));
        }
        for (const other of res.others) {
            if (other.values.length) {
                choices.push({
                    cssClass: "ui-autocomplete-category",
                    label: other.title,
                    data: { icon: false, isCategory: true },
                });
                for (const page of other.values) {
                    choices.push(makeItem(page));
                }
            }
        }
        return choices;
    },
    onChange() {
        super.onChange();
        Object.assign(this.state.colorsData, this.computeColorsData());
    },
    /**
     * Override `computeColorsData` to ensure link style previews (for primary
     * and secondary buttons) in the popover use the actual color combination of
     * the editing element.
     */
    computeColorsData() {
        if (!this.props.allowCustomStyle) {
            return super.computeColorsData();
        }

        const colors = super.computeColorsData();

        /**
         * Merge computed button styles into a color definition.
         *
         * Builds an inline style string from the provided computed CSS
         * properties and assigns it to the given button.
         *
         * @param {Object} buttonData - The button data object to which styles
         *                              are added.
         * @param {Object} computedStyles - The computed CSS properties
         *                                  extracted from a button
         */
        const applyExtractedStyles = (buttonData, computedStyles) => {
            let inlineStyle = "";
            for (const [prop, value] of Object.entries(computedStyles)) {
                // Append only valid style properties
                if (value && typeof value === "string") {
                    inlineStyle += `${prop}: ${value};`;
                }
            }

            buttonData.style = inlineStyle.trim();
        };
        /**
         * Create a temporary button element for style extraction.
         *
         * @param {string} variantClass - The variant class (e.g. 'btn-primary')
         * @returns {HTMLButtonElement} The created temporary button element.
         */
        const createTemporaryButton = (variantClass) => {
            const btnEl = document.createElement("button");
            btnEl.className = `btn ${variantClass} ${extraClasses.join(" ")}`.trim();
            this.props.ignoreDOMMutations(() => {
                parentEl.appendChild(btnEl);
            });
            return btnEl;
        };

        const containerEl = this.props.containerElement;
        const parentEl = this.props.containerElement.parentElement;

        // Extract the extra classes from the container element
        const extraClasses = Array.from(containerEl.classList).filter((cls) =>
            ["btn-lg", "btn-sm", "flat", "rounded-circle"].includes(cls)
        );

        // Determine the button style type
        const matchClass = containerEl.className.match(
            /btn(?:-(outline|fill))?-(primary|secondary)/
        );
        const prefix = matchClass?.[1] ? `btn-${matchClass[1]}` : "btn";

        const basePrimaryClass = `${prefix}-primary`;
        const baseSecondaryClass = `${prefix}-secondary`;

        // Create temporary primary and secondary buttons
        const tempPrimaryBtnEl = createTemporaryButton(basePrimaryClass);
        const tempSecondaryBtnEl = createTemporaryButton(baseSecondaryClass);

        // Extract styles
        this.primaryBtnStyles = this.extractStyle(tempPrimaryBtnEl);
        this.secondaryBtnStyles = this.extractStyle(tempSecondaryBtnEl);

        // Update primary button with extracted styles
        const primaryIndex = colors.findIndex((c) => c.type === "primary");
        if (primaryIndex !== -1 && this.primaryBtnStyles) {
            applyExtractedStyles(colors[primaryIndex], this.primaryBtnStyles);
            // Remove the 'rounded-circle' class to prevent it from overriding
            // extracted styles
            tempPrimaryBtnEl.classList.remove("rounded-circle");
            colors[primaryIndex].className = tempPrimaryBtnEl.className;
        }

        // Update secondary button with extracted styles
        const secondaryIndex = colors.findIndex((c) => c.type === "secondary");
        if (secondaryIndex !== -1 && this.secondaryBtnStyles) {
            applyExtractedStyles(colors[secondaryIndex], this.secondaryBtnStyles);
            // Remove the 'rounded-circle' class to prevent it from overriding
            // extracted styles
            tempSecondaryBtnEl.classList.remove("rounded-circle");
            colors[secondaryIndex].className = tempSecondaryBtnEl.className;
        }

        // Remove the temporary buttons.
        this.props.ignoreDOMMutations(() => {
            tempPrimaryBtnEl.remove();
            tempSecondaryBtnEl.remove();
        });

        return colors;
    },

    onSelect(value) {
        this.state.url = value;
        if (!this.state.isImage) {
            this.onChange();
        }
    },

    updateValue(val) {
        this.state.url = val;
        if (!this.state.isImage) {
            this.onChange();
        }
    },
    isFrontendUrl(url) {
        const parsedUrl = new URL(url);
        return (
            (browser.location.hostname === parsedUrl.hostname ||
                // Also check if the odoo-hosted domain is the current domain of the url
                new RegExp(`^https?://${session.db}\\.odoo\\.com(/.*)?$`).test(parsedUrl.origin)) &&
            !parsedUrl.pathname.startsWith("/odoo") &&
            !parsedUrl.pathname.startsWith("/web") &&
            !parsedUrl.pathname.startsWith("/@/")
        );
    },
    onClickForcePreviewMode(ev) {
        if (this.props.linkElement.href) {
            const currentUrl = new URL(this.props.linkElement.href);
            // only when we are on a frontend page (in website builder) and the link is also a frontend link
            if (
                this.isFrontendUrl(browser.location.href) &&
                this.isFrontendUrl(this.props.linkElement.href)
            ) {
                ev.preventDefault();
                currentUrl.pathname = `/@${currentUrl.pathname}`;
                browser.open(currentUrl);
            }
        }
    },
});
