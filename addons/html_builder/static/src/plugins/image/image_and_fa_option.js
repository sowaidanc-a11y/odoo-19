import { BaseOptionComponent, useDomState } from "@html_builder/core/utils";
import { isIconElement } from "@html_editor/utils/dom_info";

export class ImageAndFaOption extends BaseOptionComponent {
    static template = "html_builder.ImageAndFaOption";
    static selector = "span.fa, i.fa, img";
    static exclude =
        "[data-oe-type='image'] > img, [data-oe-xpath], .s_social_media i.fa, .s_share i.fa";
    static name = "imageAndFaOption";

    setup() {
        super.setup();
        this.state = useDomState((editingElement) => ({
            isIcon: isIconElement(editingElement),
        }));
    }
}
