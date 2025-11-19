import { ShareTargetItem } from "@web/webclient/share_target/share_target_item";
import { ProjectShareTargetItem } from "@project/webclient/share_target/project_share_target_item";
import { registry } from "@web/core/registry";

export class TodoProjectShareTargetItem extends ProjectShareTargetItem {
    static name = "To-Do";
    static template = ShareTargetItem.template;

    get defaultState() {
        return {
            ...super.defaultState,
            default_project_id: false,
        };
    }

    async updateProjects() {}

    get context() {
        return {
            ...super.context,
            form_view_ref: "project_todo.project_task_view_todo_form",
            default_project_id: false,
        };
    }
}

registry.category("share_target_items").add("todo_project", TodoProjectShareTargetItem);
