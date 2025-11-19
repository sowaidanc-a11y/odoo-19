import { Component, useState, onMounted, useRef, onWillUnmount } from "@odoo/owl";
import { BuilderComponent } from "./builder_component";
import { BuilderRow } from "./builder_row";

import { basicContainerBuilderComponentProps, useBuilderComponent } from "../utils";

export class BuilderSlidingPanel extends Component {
    static template = "html_builder.BuilderSlidingPanel";
    static components = { BuilderComponent, BuilderRow };
    static props = {
        ...basicContainerBuilderComponentProps,
        label: { type: String, optional: false },
        class: { type: String, optional: true },
        icon: { type: String, optional: true },
        textContent: { type: String, optional: true },
        fullHeight: { type: Boolean, optional: true },
        darkVersion: { type: Boolean, optional: true },
        openByDefault: { type: Boolean, optional: true },
        slots: { type: Object, optional: true },
    };
    static defaultProps = {
        class: "btn-secondary",
        icon: "fa-paint-brush",
        textContent: "",
        fullHeight: false,
        darkVersion: false,
        openByDefault: false,
    };

    setup() {
        useBuilderComponent();
        this.slidingPanelRef = useRef("slidingPanel");
        const buttonRef = useRef("openButton");
        this.state = useState({
            optionContainerName: "",
        });
        this.isOpened = false;
        onMounted(() => {
            this.optionsContainerEls = document.querySelectorAll("div.options-container");

            const slidingPanelEl = this.slidingPanelRef.el;
            const optionsContainerEl = buttonRef.el.closest("div.options-container");
            this.state.optionContainerName = optionsContainerEl.dataset.containerTitle;
            optionsContainerEl.parentElement.append(slidingPanelEl);

            if (this.props.openByDefault) {
                this.showSlidingPanel();
            }
        });
        onWillUnmount(() => {
            this.slidingPanelRef.el.remove();
        });
    }

    updateDisplay(className) {
        const slidingPanelEl = this.slidingPanelRef.el;
        slidingPanelEl.classList.remove("d-none", "d-block", "slideIn", "slideOut");
        slidingPanelEl.classList.add(className);
    }

    showSlidingPanel() {
        this.updateDisplay("slideIn");
        setTimeout(() => this.updateDisplay("d-block"), 200);
    }

    hideSlidingPanel() {
        this.updateDisplay("slideOut");
        // We set a timeout slightly shorter than 200 because some flicker may
        // happen otherwise.
        setTimeout(() => this.updateDisplay("d-none"), 180);
    }

    onKeyUp(ev) {
        if (ev.keyCode == 13) {
            this.hideSlidingPanel();
        }
    }

    onBackdropClick(ev) {
        if (!this.props.fullHeight && ev.target === ev.currentTarget) {
            this.hideSlidingPanel();
        }
    }
}
