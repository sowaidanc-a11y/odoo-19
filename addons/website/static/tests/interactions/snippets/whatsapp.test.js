import { expect, test } from "@odoo/hoot";
import { setupInteractionWhiteList, startInteractions } from "@web/../tests/public/helpers";
import { click } from "@odoo/hoot-dom";

setupInteractionWhiteList("website.whatsapp");

const whatsappSnippet = `
<section class="s_whatsapp o_not_editable" data-whatsapp-number="1234567890">
    <div class="s_whatsapp_container position-fixed bottom-0 end-0 mb-3 ">
        <div class="wa-icon-wrapper position-relative d-inline-flex">
            <i class="fa fa-2x fa-whatsapp rounded-circle d-flex align-items-center justify-content-center shadow-lg o_pos_right" id="wa-fab"></i>
            <span class="notification-badge position-absolute rounded-circle"></span>
        </div>
        <div class="chatbox bg-white rounded-3 position-absolute bottom-100 end-0 shadow-lg overflow-hidden mb-2 d-none" style="width: 300px;">
            <div class="header d-flex align-items-center p-2 text-white">
                <img class="agent-img rounded-circle" src="/website/static/src/img/snippets_demo/s_whatsapp_agent.png" style="width: 40px; height: 40px; alt="agent"/>
                <div class="agent-info ms-2 me-auto flex-grow-1">
                    <strong class="agent-name">Jane Doe</strong>
                    <span class="agent-description">Online</span>
                </div>
                <button class="close-btn btn btn-link text-white">×</button>
            </div>
            <div class="messages p-2">
                <div class="agent-chat">
                    <p class="agent-msg bg-white rounded-3 p-2 m-0 fs-6">Hi there 👋
                        <br/>How can I help you?
                    </p>
                </div>
            </div>
            <!-- Regular input box -->
            <div class="input-box border-top d-flex">
                <input type="text" class="wa-user-message flex-grow-1 p-2 border-0" placeholder="Enter Your Message..."/>
                <button class="wa-send border-0 p-2 text-white fs-5">➤</button>
            </div>
            <!-- CTA mode -->
            <div class="cta-box justify-content-center p-2 border-top d-none">
                <button class="cta-btn d-flex align-items-center gap-2 px-5 py-3 fw-semibold rounded-4 shadow-sm border-0 text-white" >
                    <i class="fa fa-whatsapp"></i>Start Conversation
                </button>
            </div>
        </div>
    </div>
</section>
`;

test("Drop Whatsapp snippet and verify redirection to company number", async () => {
    await startInteractions(whatsappSnippet);
    expect(".s_whatsapp").toHaveCount(1);
    const whatsappEl = document.querySelector(".s_whatsapp");
    // Simulate opening the chatbox
    await click("#wa-fab");
    const chatboxEl = whatsappEl.querySelector(".chatbox");
    expect(chatboxEl).not.toHaveClass("d-none");

    // Simulate entering a message
    const inputEl = whatsappEl.querySelector(".wa-user-message");
    inputEl.value = "Hello, I need help!";

    // Mock window.open
    let openedUrl = "";
    window.open = (url) => {
        openedUrl = url;
    };

    // Click send button
    const sendBtnEl = whatsappEl.querySelector(".wa-send");
    sendBtnEl.click();

    // Verify the opened URL
    expect(openedUrl).toBe("https://wa.me/1234567890?text=Hello%2C%20I%20need%20help!");
});
