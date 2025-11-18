import { setupEditor } from "@html_editor/../tests/_helpers/editor";
import { getContent } from "@html_editor/../tests/_helpers/selection";
import { insertText } from "@html_editor/../tests/_helpers/user_actions";
import { describe, expect, test } from "@odoo/hoot";
import {
    click,
    manuallyDispatchProgrammaticEvent,
    press,
    queryAll,
    queryOne,
} from "@odoo/hoot-dom";
import { animationFrame } from "@odoo/hoot-mock";
import { contains, defineModels, fields, models } from "@web/../tests/web_test_helpers";

import { DYNAMIC_FIELD_PLUGINS } from "@html_editor/others/dynamic_field/dynamic_field_plugin";
import { MAIN_PLUGINS } from "@html_editor/plugin_sets";

describe.current.tags("desktop");

class SomeModel extends models.Model {
    _name = "some.model";

    field = fields.Char({ string: "My little field" });
}

defineModels([SomeModel]);

function getEditorOptions() {
    return {
        config: {
            Plugins: [...MAIN_PLUGINS, ...DYNAMIC_FIELD_PLUGINS],
            classList: ["odoo-editor-qweb"],
            dynamicResModel: "some.model",
        },
        props: {
            iframe: true,
            copyCss: true,
        },
    };
}

test("add dynamic field", async () => {
    const { editor, el } = await setupEditor(`<div>[hop hop]</div>`, getEditorOptions());
    await insertText(editor, "/");
    await contains(".o-we-powerbox .o-we-command-name:contains(/^Field$/)").click();

    await contains(".o-dynamic-field-popover .o_model_field_selector_value").click();
    await contains(".o_model_field_selector_popover_page li[data-name='field'] button").click();
    expect(".o-dynamic-field-popover input[name='label_value']").toHaveValue("My little field");

    await contains(".o-dynamic-field-popover button.btn-primary").click();
    await animationFrame();
    expect(getContent(el.firstElementChild)).toBe(
        '<span data-oe-expression-readable="My little field" t-field="object.field" data-oe-demo="My little field" data-oe-protected="true" contenteditable="false">My little field</span>[]'
    );
});

test("select all t-field", async () => {
    const { el } = await setupEditor(
        `<div>a<span t-field="object.field" data-oe-expression-readable="human > expr"></span></div>`,
        getEditorOptions()
    );
    await contains(":iframe span[t-field]").click();
    expect(getContent(el)).toBe(
        `<div class="o-paragraph">a[<span t-field="object.field" data-oe-expression-readable="human > expr" data-oe-protected="true" contenteditable="false">human > expr</span>]</div>`
    );
});

test("copy t-field", async () => {
    const options = getEditorOptions();
    // Disable iframe for now: seems that hoot.press doesn't properly handle it.
    options.props.iframe = false;

    const { editor, el } = await setupEditor(
        `<div>a<span t-field="object.field" data-oe-expression-readable="human ... expr"></span></div>`,
        options
    );
    await contains("span[t-field]").click();
    const clipboardData = new DataTransfer();
    await press(["ctrl", "c"], { dataTransfer: clipboardData });
    expect(clipboardData.getData("application/vnd.odoo.odoo-editor")).toBe(
        `<div><span t-field="object.field" data-oe-expression-readable="human ... expr" data-oe-protected="true" contenteditable="false"></span></div>`
    );

    editor.shared.selection.setSelection({ anchorNode: queryOne(".odoo-editor-editable div") });
    await manuallyDispatchProgrammaticEvent(el, "paste", { clipboardData });

    expect(getContent(el)).toBe(
        `<div class="o-paragraph"><span t-field="object.field" data-oe-expression-readable="human ... expr" data-oe-protected="true" contenteditable="false">human ... expr</span>[]a<span t-field="object.field" data-oe-expression-readable="human ... expr" data-oe-protected="true" contenteditable="false">human ... expr</span></div>`
    );
});

test("disable formatting stuff on t-att-class and t-att-style (and their format counterparts)", async () => {
    await setupEditor(
        `<div>a<span t-field="object.field" data-oe-expression-readable="human > expr" t-att-class="expr_class"></span></div>`,
        getEditorOptions()
    );
    await contains(":iframe span[t-field]").click();
    await contains(".o-we-toolbar [name=expand_toolbar]").click();
    const allDisabled = queryAll(".o-we-toolbar button:disabled");
    expect(allDisabled.map((el) => el.title)).toEqual([
        "Select font style",
        "Select font size",
        "Toggle bold",
        "Toggle italic",
        "Toggle underline",
        "Apply Font Color",
        "Add a link",
    ]);
});

test("edit t-field and back", async () => {
    const { editor, el } = await setupEditor(
        `<div>a<span t-field="object.field" data-oe-expression-readable="human > expr" data-oe-demo="demo brol"></span></div>`,
        getEditorOptions()
    );
    expect(getContent(el)).toBe(
        `<div class="o-paragraph">a<span t-field="object.field" data-oe-expression-readable="human > expr" data-oe-demo="demo brol" data-oe-protected="true" contenteditable="false">demo brol</span></div>`
    );

    await contains(":iframe span[t-field]").click();
    await contains(".o-we-toolbar button[name='editDynamicField']").click();
    await contains(".o-dynamic-field-popover .o_model_field_selector_value").click();
    await contains(
        ".o_model_field_selector_popover_page li[data-name='display_name'] button"
    ).click();
    await contains(".o-dynamic-field-popover input[name='label_value']").edit("edited", {
        confirm: false,
    });
    await contains(".o-dynamic-field-popover button.btn-primary").click();

    expect(getContent(el)).toBe(
        `<div class="o-paragraph">a[<span t-field="object.display_name" data-oe-expression-readable="Display name" data-oe-demo="edited" data-oe-protected="true" contenteditable="false">edited</span>]</div>`
    );

    expect(getContent(editor.getElContent())).toBe(
        `<div>a<span t-field="object.display_name" data-oe-expression-readable="Display name" data-oe-demo="edited"></span></div>`
    );

    editor.shared.history.undo();
    await animationFrame();
    expect(getContent(el)).toBe(
        `<div class="o-paragraph">[]a<span t-field="object.field" data-oe-expression-readable="human > expr" data-oe-demo="demo brol" data-oe-protected="true" contenteditable="false">demo brol</span></div>`
    );
});

test.skip("inserted value from dynamic field should contain the data-oe-t-inline attribute", async () => {
    const { editor } = await setupEditor("<p>test[]</p>", {
        config: {
            Plugins: [...MAIN_PLUGINS, ...DYNAMIC_FIELD_PLUGINS],
            dynamicResModel: "some.model",
        },
    });

    await insertText(editor, "/dynamicplaceholder");
    await press("Enter");
    await animationFrame();

    const popover_search_input = document.querySelector(
        ".o_model_field_selector_popover_search .o_input"
    );
    popover_search_input.value = "displayname";
    await manuallyDispatchProgrammaticEvent(popover_search_input, "input", {
        inputType: "insertText",
    });
    await press("Enter");
    await animationFrame();

    const default_value_input = document.querySelector(
        ".o_model_field_selector_default_value_input .o_input"
    );
    await click(default_value_input);
    await manuallyDispatchProgrammaticEvent(default_value_input, "input", {
        inputType: "insertText",
    });
    default_value_input.value = "Test";
    await manuallyDispatchProgrammaticEvent(default_value_input, "input", {
        inputType: "insertText",
    });
    await press("Enter");
    await animationFrame();

    expect("span[data-oe-t-inline]").toHaveCount(1);
});
