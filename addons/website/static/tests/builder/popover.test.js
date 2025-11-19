import { setSelection } from "@html_editor/../tests/_helpers/selection";
import { expandToolbar } from "@html_editor/../tests/_helpers/toolbar";
import { expect, test } from "@odoo/hoot";
import { queryFirst, queryOne, scroll, waitFor, waitUntil } from "@odoo/hoot-dom";
import { contains } from "@web/../tests/web_test_helpers";
import { defineWebsiteModels, setupWebsiteBuilder } from "./website_helpers";
import { animationFrame } from "@odoo/hoot-mock";

defineWebsiteModels();

test("Popovers scroll with iframe", async () => {
    await setupWebsiteBuilder(`<p>plop</p>`);
    const body = queryFirst(":iframe body");
    const p = queryOne(":iframe p");
    // Make sure we can scroll
    p.style.height = "1000px";
    setSelection({
        anchorNode: p.firstChild,
        anchorOffset: 0,
        focusOffset: 4,
    });

    await waitFor(".o-we-toolbar");
    await expandToolbar();

    const expectScroll = async (popoverSelector) => {
        const popover = await waitFor(popoverSelector);
        const previousTop = parseFloat(popover.style.top);
        popover.style.top = "0px";
        // Wait for the initial call of `reposition`
        await waitUntil(() => popover.style.top !== "0px", { timeout: 500 });

        const delta = 100;
        await scroll(body, { y: delta }, { scrollable: false, force: true });
        await animationFrame();
        expect(popover).toHaveStyle({
            top: `${previousTop - delta}px`,
        });
        await scroll(body, { y: 0 }, { scrollable: false });
        await animationFrame();
        expect(popover).toHaveStyle({
            top: `${previousTop}px`,
        });
    };

    await contains(".o-we-toolbar button.o-select-color-background").click();
    await expectScroll(".o_popover:has(> .o_font_color_selector)");

    await contains(".o-we-toolbar div[name=websiteDecoration] > button").click();
    await expectScroll(".o_popover");

    await contains(".o-we-toolbar button.o-select-highlight").click();
    await expectScroll(".o_popover");

    await contains(".o-we-toolbar button[title='Animate Text']").click();
    await expectScroll(".o_popover:has(> .o_animate_text_popover)");

    await contains(".o-we-toolbar button[name=link]").click();
    await contains(".o-we-linkpopover button[name=link_type]").click();
    await contains(".o_popover .o-dropdown-item span:contains(custom)").click();
    await contains(".o-we-linkpopover button.custom-text-picker").click();
    await expectScroll(".o_popover:has(> .o_font_color_selector)");
});

test("button preview updates according to button shape, size, and theme colors", async () => {
    await setupWebsiteBuilder(
        `<div class="o_cc o_cc1"><a class="btn btn-primary">My Button</a></div>`,
        {
            loadIframeBundles: true,
            styleContent: /*css*/ `
                .o_cc1 .btn-primary {
                    --btn-bg: #FF0000;
                    --btn-border-color: #CE0000;
                }
                .o_cc1 .btn-secondary {
                    --btn-bg: #ff9c00;
                    --btn-border-color: #BD9400;
                }
            `,
        }
    );
    const btnEl = queryOne(":iframe .o_cc1 a");
    setSelection({
        anchorNode: btnEl.firstChild.nextSibling,
        anchorOffset: 0,
        focusOffset: 1,
    });
    await waitFor(".o-we-toolbar");
    await contains("button[name='link']").click();

    const buttonShapeSelectEl = queryOne("select[name='link_style_shape']");
    buttonShapeSelectEl.value = "flat";
    buttonShapeSelectEl.dispatchEvent(new Event("change"));
    const buttonSizeSelectEl = queryOne("select[name='link_style_size']");
    buttonSizeSelectEl.value = "lg";
    buttonSizeSelectEl.dispatchEvent(new Event("change"));

    expect("select[name='link_style_shape']").toHaveValue("flat");
    expect("select[name='link_style_size']").toHaveValue("lg");

    await contains("button[name='link_type']").click();
    expect(".dropdown-item span:contains(Button Primary)").toHaveStyle({
        "background-color": "rgb(255, 0, 0)",
        "text-transform": "uppercase",
    });
    expect(".dropdown-item span:contains(Button Secondary)").toHaveClass("flat btn-lg");
    expect(".dropdown-item span:contains(Button Secondary)").toHaveStyle({
        "background-color": "rgb(255, 156, 0)",
    });
    await contains(".dropdown-item span:contains(Button Primary)").click();

    buttonShapeSelectEl.value = "outline";
    buttonShapeSelectEl.dispatchEvent(new Event("change"));
    await contains("button[name='link_type']").click();
    expect(".dropdown-item span:contains(Button Secondary)").toHaveClass("btn-outline-secondary");
});
