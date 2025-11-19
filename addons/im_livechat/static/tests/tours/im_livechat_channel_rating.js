import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("livechat_operator_cannot_access_other_operator_session", {
    steps: () => [
        {
            trigger: ".o_kanban_record:contains('Support Session') a",
            run: "click",
        },
        {
            trigger: ".o_kanban_record:contains('Livechat Agent')",
            run: "click",
        },
        {
            trigger: ".modal .o_error_dialog:contains('Access Error')",
        },
    ],
});
