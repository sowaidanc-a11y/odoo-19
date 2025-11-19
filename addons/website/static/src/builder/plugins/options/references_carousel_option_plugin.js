import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";
import { withSequence } from "@html_editor/utils/resource";
import { END } from "@html_builder/utils/option_sequence";
import { BaseOptionComponent } from "@html_builder/core/utils";

export class ReferencesCarouselOption extends BaseOptionComponent {
    static template = "website.ReferencesCarouselOption";
    static selector = ".s_references_carousel";
}

export class ReferencesCarouselOptionPlugin extends Plugin {
    static id = "referencesCarouselOption";
    resources = {
        builder_options: [withSequence(END, ReferencesCarouselOption)],
        on_cloned_handlers: this.onCloned.bind(this),
        on_removed_handlers: this.onRemove.bind(this),
        change_current_options_containers_listeners: this.onSelectionChange.bind(this),
    };

    // Apply the 'snippet-selected' class to the snippet when it is
    // selected in the editor to style it(pause the animation)
    onSelectionChange(containers) {
        // Find all references carousels in the document
        const allReferencesCarouselEls = this.editable.querySelectorAll('.s_references_carousel');

        // Add or remove the 'snippet-selected' class to all references carousels
        allReferencesCarouselEls.forEach(carouselEl => {
            const wasSelected = carouselEl.classList.contains('snippet-selected');
            const isSelected = containers.some(container => container.element === carouselEl);

            carouselEl.classList.toggle('snippet-selected', isSelected);

            // If we're deselecting the snippet, restart animations
            // to ensure newly cloned items are properly positioned
            if (wasSelected && !isSelected) {
                requestAnimationFrame(() => {
                    const itemEls = carouselEl.querySelectorAll('.s_references_carousel_item');
                    // Restart animations: set to 'none', force reflow, then clear
                    itemEls.forEach(itemEl => itemEl.style.animation = 'none');
                    carouselEl.offsetHeight; // Force browser reflow
                    itemEls.forEach(itemEl => itemEl.style.animation = '');
                });
            }
        });
    }

    onCloned({ cloneEl, originalEl }) {
        let itemEl;

        // If we cloned an img element, we need to handle this specially
        if (cloneEl.matches('.s_references_carousel .s_references_carousel_item img')) {
            // Clone the parent li.item (shallow clone)
            itemEl = originalEl.closest('.s_references_carousel_item').cloneNode();
            itemEl.appendChild(cloneEl);
            // Insert the cloned li at the end of the list
            const listEl = originalEl.closest('.s_references_carousel_list');
            listEl.appendChild(itemEl);
        } else if (cloneEl.matches('.s_references_carousel .s_references_carousel_item')) {
            itemEl = cloneEl;
        }

        if (!itemEl) {
            return;
        }

        // Update the position and quantity
        const sliderEl = itemEl.closest('.s_references_carousel_slider');
        if (sliderEl) {
            const itemEls = sliderEl.querySelectorAll('.s_references_carousel_item');
            // Update positions of all items
            itemEls.forEach((item, index) => {
                item.style.setProperty('--position', index + 1);
            });
            // Update the quantity on the slider
            sliderEl.style.setProperty('--quantity', itemEls.length);
        }
    }

    onRemove({ nextTargetEl }) {
        // Find the slider element - nextTargetEl could be:
        // 1. The slider itself (most common case)
        // 2. A sibling carousel item
        // 3. A parent element containing the slider
        let sliderEl;
        if (nextTargetEl.matches('.s_references_carousel_slider')) {
            sliderEl = nextTargetEl;
        } else {
            sliderEl = nextTargetEl.closest('.s_references_carousel_slider') ||
                       nextTargetEl.querySelector('.s_references_carousel_slider');
        }

        if (!sliderEl) {
            return;
        }

        const remainingItemEls = sliderEl.querySelectorAll('.s_references_carousel_item');

        // Update positions of all remaining items
        remainingItemEls.forEach((itemEl, index) => {
            itemEl.style.setProperty('--position', index + 1);
        });

        // Update the quantity on the slider
        sliderEl.style.setProperty('--quantity', remainingItemEls.length);
    }
}

registry.category("website-plugins").add(ReferencesCarouselOptionPlugin.id, ReferencesCarouselOptionPlugin);
