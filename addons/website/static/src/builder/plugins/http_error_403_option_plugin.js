import { Plugin } from "@html_editor/plugin";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { BaseOptionComponent } from "@html_builder/core/utils";


export class HttpError403Option extends BaseOptionComponent {
    static template = "website.HttpError403Option";
    static selector = ".s_403_error";
    title = _t("403 Error Message");
}
/**
 * This plugin adds a builder option to the website editor to allow
 * the user to configure a 403 Forbidden error message display.
 */
class HttpError403OptionPlugin extends Plugin {
    static id = "httpError403Option";

    resources = {
        builder_options: [ HttpError403Option ],
    };
}

registry
    .category("website-plugins")
    .add(HttpError403OptionPlugin.id, HttpError403OptionPlugin);
