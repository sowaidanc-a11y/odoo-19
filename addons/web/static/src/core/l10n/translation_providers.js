import { router } from "@web/core/browser/router";
import { localization } from "@web/core/l10n/localization";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

function activateTranslations() {
    router.pushState({ translate: getLangFromCode(localization.code) }, { reload: true });
}

function deactivateTranslations() {
    router.pushState({ translate: "" }, { reload: true });
}

/**
 * @param {string} code
 */
function getLangFromCode(code) {
    return code.split("-")[0].split("_")[0];
}

const commandProviderRegistry = registry.category("command_provider");

commandProviderRegistry.add("translate", {
    provide: (env, _options) => {
        const results = [];
        if (env.translate) {
            results.push({
                action: deactivateTranslations,
                category: "translate",
                name: _t("Deactivate translate mode"),
            });
        } else if (localization.code !== "en") {
            results.push({
                action: activateTranslations,
                category: "translate",
                name: `${_t("Activate translate mode (%(code)s)", {
                    code: getLangFromCode(localization.code),
                })}`,
            });
        }
        return results;
    },
});
