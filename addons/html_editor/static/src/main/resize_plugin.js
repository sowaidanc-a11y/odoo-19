import { Plugin } from "@html_editor/plugin";
import { closestElement } from "@html_editor/utils/dom_traversal";
import { getElementHoveredEdge } from "@html_editor/utils/perspective_utils";

export class ResizePlugin extends Plugin {
    static id = "resize";
    static dependencies = ["history"];

    setup() {
        // Set up pointer event listeners for resize interactions.
        this.addDomListener(this.editable, "pointermove", this.onPointerMove);
        this.addDomListener(this.editable, "pointerdown", this.onPointerDown);

        // Load resize configurations from plugin resources.
        this.resizeConfigs = this.getResource("resize_configs");

        // Build list of hover CSS classes from all resize configurations.
        this.hoverClasses = this.resizeConfigs
            .filter((resizeConfig) => resizeConfig.hoverClass)
            .map((resizeConfig) => resizeConfig.hoverClass);

        // Create CSS selector for all hover classes.
        this.hoverClassSelector = this.hoverClasses.length
            ? this.hoverClasses.map((cls) => "." + cls).join(", ")
            : null;
    }

    /**
     * Remove all hover CSS classes from previously
     * highlighted resizable elements.
     *
     * @param {void}
     * @returns {void}
     */
    removeResizeHoverClasses() {
        if (!this.hoverClassSelector) {
            return;
        }
        this.editable
            .querySelectorAll(this.hoverClassSelector)
            .forEach((el) => el.classList.remove(...this.hoverClasses));
    }

    /**
     * Update the cursor style to indicate resize direction.
     *
     * @param {'col'|'row'|false} direction - resize direction/false to reset
     * @returns {void}
     */
    updateResizeCursor(direction) {
        const classList = this.editable.classList;
        // Remove previous resize cursor classes.
        classList.remove("o_col_resize", "o_row_resize");

        // Apply appropriate cursor based on resize direction.
        if (direction === "col") {
            classList.add("o_col_resize");
        } else if (direction === "row") {
            classList.add("o_row_resize");
        }
    }

    /**
     * Handle pointer down events to initiate resize operations.
     *
     * @param {PointerEvent} ev - The pointer down event
     * @returns {void}
     */
    onPointerDown(ev) {
        // Start resize if hovering a resizable element edge.
        if (!this.activeHover) {
            return;
        }

        const { resizableElement, resizeConfig, resizeEdge, direction } = this.activeHover;
        ev.preventDefault();

        const previousSibling = resizableElement.previousElementSibling;
        const nextSibling = resizableElement.nextElementSibling;

        let target1, target2;

        if (direction === "col") {
            if (this.config.direction === "rtl") {
                if (resizeEdge === "left") {
                    // RTL-left edge corresponds to right boundary in LTR
                    target1 = resizableElement;
                    target2 = nextSibling;
                } else if (resizeEdge === "right") {
                    // RTL-right edge corresponds to left boundary in LTR
                    target1 = previousSibling;
                    target2 = resizableElement;
                }
            } else {
                if (resizeEdge === "left") {
                    target1 = previousSibling;
                    target2 = resizableElement;
                } else if (resizeEdge === "right") {
                    target1 = resizableElement;
                    target2 = nextSibling;
                }
            }
        }

        if (direction === "row") {
            // Row resizing (consistent across LTR/RTL).
            if (resizeEdge === "top") {
                target1 = previousSibling;
                target2 = resizableElement;
            } else if (resizeEdge === "bottom") {
                target1 = resizableElement;
                target2 = nextSibling;
            }
        }

        // Apply target resolver (e.g., table column resizing).
        if (resizeConfig.targetResolver) {
            target1 = resizeConfig.targetResolver(target1);
            target2 = resizeConfig.targetResolver(target2);
        }

        this.isResizingElement = true;
        const handleResize = (ev) =>
            this.handleResize(ev, direction, resizeConfig, target1, target2);
        const endResizeOperation = (ev) => {
            ev.preventDefault();
            this.isResizingElement = null;
            this.updateResizeCursor(false);
            this.dependencies.history.addStep();
            this.document.removeEventListener("pointermove", handleResize);
            this.document.removeEventListener("pointerup", endResizeOperation);
            this.document.removeEventListener("pointerleave", endResizeOperation);
        };

        // Set up global event listeners for resize operation.
        this.document.addEventListener("pointermove", handleResize);
        this.document.addEventListener("pointerup", endResizeOperation);
        this.document.addEventListener("pointerleave", endResizeOperation);
    }

    /**
     * Handle pointer move events to detect hover
     * over resizable element edges.
     *
     * @param {PointerEvent} ev - The pointer move event
     * @returns {void}
     */
    onPointerMove(ev) {
        // Ignore pointer movements during active resize operations.
        if (this.isResizingElement) {
            return;
        }

        // Reset active hover state and clear any existing hover classes.
        this.activeHover = null;
        this.removeResizeHoverClasses();

        for (const resizeConfig of this.resizeConfigs) {
            const containerScopedSelector = resizeConfig.resizableElementsSelector
                .split(",")
                .map((sel) => resizeConfig.parentContainerSelector + " " + sel.trim())
                .join(", ");

            const resizableElement = closestElement(ev.target, containerScopedSelector);
            if (!resizableElement) {
                continue;
            }

            // Apply hover visual.
            if (resizeConfig.hoverClass) {
                resizableElement.classList.add(resizeConfig.hoverClass);
            }

            // Determine which edge of the element is being hovered for resizing.
            const resizeEdge = getElementHoveredEdge(
                ev,
                resizableElement,
                resizeConfig.allowedEdges
            );
            if (resizeEdge) {
                // Store active hover information for potential resize operation.
                this.activeHover = {
                    resizableElement,
                    resizeConfig,
                    resizeEdge,
                    direction: resizeEdge === "left" || resizeEdge === "right" ? "col" : "row",
                };
                break;
            }
        }
        // Update cursor to indicate resize based on hover direction.
        this.updateResizeCursor(this.activeHover?.direction || false);
    }

    /**
     * Handle the actual resize operation during pointer movement.
     *
     * @param {PointerEvent} ev - The pointer move event during resize
     * @param {'col'|'row'} direction - The resize direction
     * @param {Object} resizeConfig - The resize configuration object
     * @param {HTMLElement} target1 - The first resize target element
     * @param {HTMLElement} target2 - The second resize target element
     * @returns {void}
     */
    handleResize(ev, direction, resizeConfig, target1, target2) {
        // Determine resize position: first, middle, or last element.
        const position = target1 ? (target2 ? "middle" : "last") : "first";
        let [item, neighbor] = [target1 || target2, target2];

        // Find the container element that holds the resizable items
        const resizeContainer = closestElement(item, resizeConfig.parentContainerSelector);
        const [sizeProp, positionProp, clientPositionProp] =
            direction === "col" ? ["width", "x", "clientX"] : ["height", "y", "clientY"];
        const isRTL = this.config.direction === "rtl";

        // Width operations: preserve container width to maintain layout.
        if (sizeProp === "width") {
            const resizeContainerRect = resizeContainer.getBoundingClientRect();
            resizeContainer.style[sizeProp] = resizeContainerRect[sizeProp] + "px";
        }

        // Find elements without explicit size styling
        // and set their current computed size.
        const unsizedItemsSelector = resizeConfig.resizableElementsSelector
            .split(",")
            .map((sel) => `${sel.trim()}:not([style*="${sizeProp}"])`)
            .join(", ");
        for (const unsizedItem of resizeContainer.querySelectorAll(unsizedItemsSelector)) {
            unsizedItem.style[sizeProp] = unsizedItem.getBoundingClientRect()[sizeProp] + "px";
        }

        // RTL adjustment: swap elements for consistent resize logic.
        if (direction === "col" && isRTL && position === "middle") {
            [item, neighbor] = [neighbor, item];
        }

        const minDimension = resizeConfig.minDimension;

        switch (position) {
            case "first": {
                // Resizing the first element (may affect container margins).
                const marginProp =
                    direction === "col" ? (isRTL ? "marginRight" : "marginLeft") : "marginTop";
                const itemRect = item.getBoundingClientRect();
                const parentStyle = getComputedStyle(resizeContainer);
                const currentMargin = parseFloat(parentStyle[marginProp]) || 0;
                let sizeDelta = itemRect[positionProp] - ev[clientPositionProp];
                if (direction === "col" && isRTL) {
                    // RTL adjustment: reverse the delta calculation.
                    sizeDelta =
                        ev[clientPositionProp] - itemRect[positionProp] - itemRect[sizeProp];
                }

                const newMargin = currentMargin - sizeDelta;
                const currentDimension = itemRect[sizeProp];
                const newDimension = currentDimension + sizeDelta;
                if (newMargin >= 0 && newDimension > minDimension) {
                    const resizeContainerRect = resizeContainer.getBoundingClientRect();
                    // Update container margin and element size.
                    resizeContainer.style.cssText += ` ${marginProp
                        .replace(/([A-Z])/g, "-$1")
                        .toLowerCase()}: ${newMargin}px !important;`;
                    item.style[sizeProp] = newDimension + "px";

                    // Adjust container width for column
                    // resizing to maintain total size.
                    if (sizeProp === "width") {
                        resizeContainer.style[sizeProp] =
                            resizeContainerRect[sizeProp] + sizeDelta + "px";
                    }
                }
                break;
            }
            case "middle": {
                // Resizing middle element (affects both item and neighbor).
                const [itemRect, neighborRect] = [
                    item.getBoundingClientRect(),
                    neighbor.getBoundingClientRect(),
                ];

                const currentDimension = itemRect[sizeProp];
                const newDimension = ev[clientPositionProp] - itemRect[positionProp];

                const editableStyle = getComputedStyle(this.editable);
                const sizeDelta = newDimension - currentDimension;
                const currentNeighborSize = neighborRect[sizeProp];
                const newNeighborSize = currentNeighborSize - sizeDelta;

                const containerWidth = this.editable.clientWidth;
                const maxWidth =
                    containerWidth -
                    parseFloat(editableStyle.paddingLeft) -
                    parseFloat(editableStyle.paddingRight);
                const resizeContainerRect = resizeContainer.getBoundingClientRect();

                if (
                    newDimension > minDimension &&
                    // Rows don't have neighbor size constraints.
                    // Neighbor meets minimum size.
                    // Container within editable bounds.
                    (direction === "row" ||
                        newNeighborSize > minDimension ||
                        resizeContainerRect[sizeProp] + sizeDelta < maxWidth)
                ) {
                    item.style[sizeProp] = newDimension + "px";

                    if (direction === "col") {
                        // For columns, adjust neighbor size or
                        // maintain current if below minimum.
                        neighbor.style[sizeProp] =
                            (newNeighborSize > minDimension
                                ? newNeighborSize
                                : currentNeighborSize) + "px";
                    }
                }
                break;
            }
            case "last": {
                // Resizing the last element in container.
                const itemRect = item.getBoundingClientRect();
                let sizeDelta =
                    ev[clientPositionProp] - (itemRect[positionProp] + itemRect[sizeProp]);
                if (direction === "col" && isRTL) {
                    // RTL adjustment for last element.
                    sizeDelta = itemRect[positionProp] - ev[clientPositionProp];
                }
                const currentDimension = itemRect[sizeProp];
                const newDimension = currentDimension + sizeDelta;

                if ((newDimension >= 0 || direction === "row") && newDimension > minDimension) {
                    const resizeContainerRect = resizeContainer.getBoundingClientRect();
                    if (sizeProp === "width") {
                        // Adjust container width to adapt element size change.
                        resizeContainer.style[sizeProp] =
                            resizeContainerRect[sizeProp] + sizeDelta + "px";
                    }
                    item.style[sizeProp] = newDimension + "px";
                }
                break;
            }
        }
    }
}
