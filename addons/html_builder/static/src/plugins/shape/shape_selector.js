import { onWillDestroy, useRef, useState } from "@odoo/owl";
import { ImgGroup } from "@html_builder/core/img_group";
import { BaseOptionComponent } from "@html_builder/core/utils";
import { useThrottleForAnimation } from "@web/core/utils/timing";
import { getShapeURL } from "../image/image_helpers";
import { useHotkey } from "@web/core/hotkeys/hotkey_hook";
import { useAutofocus } from "@web/core/utils/hooks";

export class ShapeSelector extends BaseOptionComponent {
    static template = "html_builder.shapeSelector";
    static props = {
        onClose: Function,
        selectorTitle: String,
        shapeGroups: Object,
        shapeActionId: String,
        buttonWrapperClassName: { type: String, optional: true },
        imgThroughDiv: { type: Boolean, optional: true },
        getShapeUrl: { type: Function, optional: true },
        getImplicitColors: { type: Function, optional: true },
        editingElement: { type: true, optional: true },
        currentColors: { type: Object, optional: true },
        currentFlip: { type: Array, optional: true },
    };
    static components = { ImgGroup };

    setup() {
        super.setup();
        this.rootRef = useRef("root");
        this.tabsRef = useRef("tabs");
        this.state = useState({ activeGroup: "basic" });
        this.onScroll = useThrottleForAnimation(this._onScroll);
        useHotkey("escape", () => this.props.onClose());
        useAutofocus({ refName: "backButton" });

        // Inject custom CSS for shape colors and flip if provided
        if (
            (this.props.currentColors && Object.keys(this.props.currentColors).length > 0) ||
            (this.props.currentFlip && this.props.currentFlip.length > 0)
        ) {
            this.injectShapeColorStyles();
        }
        onWillDestroy(() => {
            document.getElementById("shape-selector-custom-colors")?.remove();
        });
    }

    /**
     * Injects CSS to override shape background-image URLs with current colors
     * and applies flip transformations.
     * This allows the shape selector to show shapes with the user's selected colors and flip.
     */
    injectShapeColorStyles() {
        const styleId = "shape-selector-custom-colors";
        let styleEl = document.getElementById(styleId);

        if (!styleEl) {
            styleEl = document.createElement("style");
            styleEl.id = styleId;
            document.head.appendChild(styleEl);
        }

        // Build CSS rules for each shape
        const cssRules = [];
        for (const group of Object.values(this.props.shapeGroups)) {
            for (const subgroup of Object.values(group.subgroups)) {
                for (const [shapePath] of Object.entries(subgroup.shapes)) {
                    const result = this.getShapeUrlWithColors(shapePath);

                    // Skip if the shape doesn't use any colors from currentColors and has no flip
                    if (!result.hasChanges) {
                        continue;
                    }

                    const shapeClass = this.getShapeClass(shapePath);
                    const flipPosition = this.getFlipBackgroundPosition(shapePath);

                    const rule = `
                        .o_we_shape_btn_content .o_we_shape.${shapeClass} {
                            background-image: url("${result.url}") !important;
                            ${
                                flipPosition
                                    ? `background-position: ${flipPosition} !important;`
                                    : ""
                            }
                        }
                    `;
                    cssRules.push(rule);
                }
            }
        }

        styleEl.textContent = cssRules.join("\n");
    }

    /**
     * Generates a shape URL with current colors and flip applied.
     * Uses getImplicitColors to compute the correct colors for each shape.
     *
     * @param {string} shapePath - The shape path
     * @returns {Object} Object with `url` and `hasChanges` flag
     */
    getShapeUrlWithColors(shapePath) {
        // Get the default URL for this shape from CSS
        const defaultUrl = this.props.getShapeUrl
            ? this.props.getShapeUrl(shapePath)
            : getShapeURL(shapePath);

        if (!defaultUrl) {
            return { url: "", hasChanges: false };
        }

        // Parse the default URL to get the shape's color parameters
        const url = new URL(defaultUrl, window.location.origin);
        const defaultParams = new URLSearchParams(url.search);
        let hasChanges = false;

        // Compute implicit colors for this shape if getImplicitColors is available
        if (this.props.getImplicitColors && this.props.editingElement) {
            const implicitColors = this.props.getImplicitColors(
                this.props.editingElement,
                shapePath,
                this.props.currentColors || {}
            );

            // Apply computed colors to the URL
            for (const [colorName, colorValue] of Object.entries(implicitColors)) {
                if (defaultParams.has(colorName)) {
                    const currentValue = defaultParams.get(colorName);
                    if (currentValue !== colorValue) {
                        defaultParams.set(colorName, colorValue);
                        hasChanges = true;
                    }
                }
            }
        }

        // Add flip parameter if currentFlip is defined
        if (this.props.currentFlip && this.props.currentFlip.length > 0) {
            const flipValue = this.props.currentFlip.sort().join("");
            defaultParams.set("flip", flipValue);
            hasChanges = true;
        }

        return {
            url: `/html_editor/shape/${encodeURIComponent(
                shapePath
            )}.svg?${defaultParams.toString()}`,
            hasChanges,
        };
    }
    /**
     * Calculates the background-position value to apply flip transformations for a given shape.
     * Returns null if no flip is applied.
     *
     * @param {string} shapePath - The path of the shape (e.g., "html_builder/Connections/01")
     */
    getFlipBackgroundPosition(shapePath) {
        if (!this.props.currentFlip || this.props.currentFlip.length === 0) {
            return null;
        }

        // Create a temporary element to read the default background-position from CSS
        const tempEl = document.createElement("div");
        tempEl.className = `o_we_shape ${this.getShapeClass(shapePath)}`;
        tempEl.style.visibility = "hidden";
        tempEl.style.position = "absolute";
        document.body.appendChild(tempEl);

        // Read the computed background-position (converts CSS keywords to percentages)
        const computedStyle = getComputedStyle(tempEl);
        const bgPosition = computedStyle.backgroundPosition;

        // Clean up
        document.body.removeChild(tempEl);

        // Parse the position values
        const [xPosStr, yPosStr] = bgPosition.split(" ");
        let xPos = parseFloat(xPosStr);
        let yPos = parseFloat(yPosStr);

        // Apply flip transformations
        if (this.props.currentFlip.includes("x")) {
            xPos = -xPos + 100;
        }
        if (this.props.currentFlip.includes("y")) {
            yPos = -yPos + 100;
        }

        return `${xPos}% ${yPos}%`;
    }
    getShapeUrl(shapePath) {
        return this.props.getShapeUrl ? this.props.getShapeUrl(shapePath) : getShapeURL(shapePath);
    }
    getShapeClass(shapePath) {
        return `o_${shapePath.replaceAll("/", "_")}`;
    }
    scrollToShapes(id) {
        this.rootRef.el
            ?.querySelector(`[data-shape-group-id="${id}"]`)
            ?.scrollIntoView({ behavior: "smooth" });
    }

    _onScroll() {
        const pagerContainerRect = this.rootRef.el.getBoundingClientRect();
        // The threshold for when a menu element is defined as 'active' is half
        // of the container's height. This has a drawback as if a section
        // is too small it might never get `active` if it's the last section.
        const threshold = pagerContainerRect.height / 2;

        const anchorEls = this.tabsRef.el.querySelectorAll(".o-hb-select-pager-tab");
        for (const anchorEl of anchorEls) {
            const groupId = anchorEl.dataset.groupId;
            const sectionEl = this.rootRef.el.querySelector(`[data-shape-group-id="${groupId}"]`);
            const nextSectionEl = sectionEl.nextElementSibling;

            const sectionTop = sectionEl.getBoundingClientRect().top - pagerContainerRect.top;
            const nextSectionTop =
                nextSectionEl && nextSectionEl.getBoundingClientRect().top - pagerContainerRect.top;
            if (sectionTop < threshold && (!nextSectionEl || nextSectionTop > threshold)) {
                this.state.activeGroup = groupId;
            }
        }
    }
}
