import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

export class Whatsapp extends Interaction {
    static selector = ".s_whatsapp";
    dynamicSelectors = {
        ...this.dynamicSelectors,
        fab: () => this.el.querySelector("#wa-fab"),
        sendBtn: () => this.el.querySelector(".wa-send"),
        ctaBtn: () => this.el.querySelector(".cta-btn"),
        closeBtn: () => this.el.querySelector(".close-btn"),
    };
    dynamicContent = {
        fab: { "t-on-click": this.toggleChat },
        sendBtn: { "t-on-click": this.sendMessage },
        ctaBtn: { "t-on-click": this.sendMessage },
        closeBtn: { "t-on-click": this.closeChat },
    };

    setup() {
        this.chatbox = this.el.querySelector(".chatbox");
        this.input = this.el.querySelector(".wa-user-message");
    }

    async willStart() {
        if (this.el.dataset.whatsappNumber) {
            return;
        }
        this.companyNumber = await rpc("/website/company_phone");
    }

    start() {
        // If no WhatsApp number is configured, we set the company phone number
        // as default WhatsApp number.
        if (!this.el.dataset.whatsappNumber && this.companyNumber) {
            this.el.dataset.whatsappNumber = this.companyNumber.replace(/\D/g, "");
        }
    }

    toggleChat() {
        this.chatbox.classList.toggle("d-none");
    }

    closeChat() {
        this.chatbox.classList.add("d-none");
    }

    sendMessage() {
        const messageText = this.input.value.trim() || "";
        const rawCompanyNumber = this.el.dataset.whatsappNumber;
        if (!rawCompanyNumber) {
            console.warn("WhatsApp number is not configured.");
            return;
        }
        // clean the number to keep only digits
        const companyNumber = rawCompanyNumber.replace(/\D/g, "");
        const whatsappUrl = `https://wa.me/${companyNumber}?text=${encodeURIComponent(messageText)}`;
        window.open(whatsappUrl, "_blank");
    }
}

registry.category("public.interactions").add("website.whatsapp", Whatsapp);
registry.category("public.interactions.edit").add("website.whatsapp", {
    Interaction: Whatsapp,
});
