import {
    clickOnEditAndWaitEditMode,
    clickOnSave,
    insertSnippet,
    registerWebsitePreviewTour,
} from "@website/js/tours/tour_utils";

registerWebsitePreviewTour(
    "website_image_quality",
    {
        url: "/",
        edition: true,
    },
    () => [
        ...insertSnippet({
            id: "s_text_image",
            name: "Text - Image",
            groupName: "Content",
        }),
        {
            content: "Select image",
            trigger: ":iframe .s_text_image img",
            run: "click",
        },
        {
            content: "Set low quality",
            trigger:
                ".o_customize_tab div[data-container-title='Image'] div[data-action-id='setImageQuality'] input",
            run: "range 5",
        },
        {
            content: "Wait for image update: NOT original image",
            trigger: ':iframe .s_text_image img:not([src$="s_text_image_default_image"])',
        },
        {
            content: "Check image size",
            // Reached size cannot be hardcoded because it changes with
            // different versions of Chrome.
            trigger:
                ".o_customize_tab [data-container-title='Image'] span[title='Size']:contains(' kb'):not(:contains('42.9 kb'))",
            run() {
                // Make sure the reached size is smaller than the original one.
                if (parseFloat(this.anchor.innerText) >= 42.9) {
                    throw new Error("Image size should be smaller than original");
                }
            },
        },
        ...clickOnSave(),
        {
            content: "Wait for the saved page to reload with the modified image",
            trigger: ':iframe .s_text_image img:not([src$="s_text_image_default_image"])',
        },
        {
            content: "Verify responsive candidates persist after save",
            trigger: ':iframe .s_text_image img:not([src$="s_text_image_default_image"])',
            run() {
                const img = this.anchor;
                if (!img?.srcset) {
                    throw new Error("Modified image should have a srcset");
                }
                const candidates = img.srcset
                    .split(",")
                    .map((entry) => entry.trim())
                    .filter(Boolean);
                if (candidates.length < 2) {
                    throw new Error("Expected multiple srcset candidates, got: " + img.srcset);
                }
                if (img.getAttribute("sizes") !== "100vw") {
                    throw new Error('Modified image should declare sizes="100vw" after save');
                }
            },
        },
        ...clickOnEditAndWaitEditMode(),
        {
            content: "Re-select the image to adjust its quality",
            trigger: ":iframe .s_text_image img",
            run: "click",
        },
        {
            content: "Set high quality",
            trigger:
                ".o_customize_tab div[data-container-title='Image'] div[data-action-id='setImageQuality'] input",
            run: "range 99",
        },
        {
            content: "Wait for image update: back to original image",
            trigger: ':iframe .s_text_image img[src$="S55YBaZ4YLuRoopv55ZIqZKBC8uATEEUgAAA="]',
        },
        {
            content: "Check image size",
            trigger:
                ".o_customize_tab [data-container-title='Image'] span[title='Size']:contains('22.8')",
        },
    ]
);
