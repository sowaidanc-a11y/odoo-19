import { BuilderInputBase } from "./builder_input_base";

export class BuilderNumberInputBase extends BuilderInputBase {
    static template = "html_builder.BuilderNumberInputBase";
    static props = {
        ...super.props,
        nonComposableNumber: { type: Boolean, optional: true },
        min: { type: Number, optional: true },
        max: { type: Number, optional: true },
        step: { type: Number, optional: true },
    };
}
