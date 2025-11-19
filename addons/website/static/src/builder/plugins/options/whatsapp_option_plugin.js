import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";
import { BuilderAction } from "@html_builder/core/builder_action";
import { BaseOptionComponent } from "@html_builder/core/utils";
import { BEGIN } from "@html_builder/utils/option_sequence";
import { withSequence } from "@html_editor/utils/resource";

export class WhatsappOption extends BaseOptionComponent {
    static template = "website.WhatsappOption";
    static selector = ".s_whatsapp";
}

class WhatsappOptionPlugin extends Plugin {
    static id = "whatsappOption";
    static dependencies = ["history"];
    resources = {
        builder_options: [withSequence(BEGIN, WhatsappOption)],
        builder_actions: {
            AgentNameAction,
            AgentDescriptionAction,
            DefaultMessageAction,
        },
        clean_for_save_handlers: this.cleanForSave.bind(this),
    };
    cleanForSave({ root }) {
        root.querySelector(".s_whatsapp_container .chatbox")?.classList.add("d-none");
    }
}

export class AgentNameAction extends BuilderAction {
    static id = "agentName";
    static dependencies = ["whatsappOption"];
    apply({ editingElement, value }) {
        editingElement.querySelector(".agent-name").textContent = value;
    }
}

export class AgentDescriptionAction extends BuilderAction {
    static id = "agentDescription";
    static dependencies = ["whatsappOption"];
    apply({ editingElement, value }) {
        editingElement.querySelector(".agent-description").textContent = value;
    }
}

export class DefaultMessageAction extends BuilderAction {
    static id = "defaultMessage";
    static dependencies = ["whatsappOption"];
    apply({ editingElement, value }) {
        editingElement.querySelector(".agent-msg").textContent = value;
    }
}

registry.category("website-plugins").add(WhatsappOptionPlugin.id, WhatsappOptionPlugin);
