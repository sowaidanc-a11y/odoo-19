import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { renderToElement } from "@web/core/utils/render";

class HttpError403 extends Interaction {
    static selector = ".s_403_error";
    dynamicContent = {
        ".debug_block": { "t-att-class": () => ({ "d-none": true }) },
    };

    start() {
        this.appendDemoErrorCard();
    }

    appendDemoErrorCard() {
        const errorBlockEl = this.el.querySelector(".error_block");
        if (errorBlockEl && !errorBlockEl.querySelector(".demo_card")) {
            const demoErrorCard = renderToElement(
                "website.http_error_403_demo_template"
            );
            errorBlockEl.replaceChild(demoErrorCard, errorBlockEl.firstElementChild);
        }
    }
}

registry.category("public.interactions.edit").add("website.http_error_403", {
    Interaction: HttpError403,
});
