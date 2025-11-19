import { describe, expect, queryAll, queryOne, test } from "@odoo/hoot";
import { setupInteractionWhiteList, startInteractions } from "@web/../tests/public/helpers";

setupInteractionWhiteList("website.state_form_field");

describe.current.tags("interaction_dev");

test("States are linked to the selected country", async () => {
    const { core } = await startInteractions(
        `<section class="s_website_form"><form data-model_name="mail.mail">
            <div data-name="Country" class="s_website_form_field s_website_form_custom" data-type="many2one">
                <div>
                    <label class="s_website_form_label" for="country">
                        <span class="s_website_form_label_content">Country</span>
                    </label>
                    <div>
                        <select class="form-select s_website_form_input" name="country_id" id="country">
                            <option value=""></option>
                            <option value="1" selected="selected">Country 1 (A)</option>
                            <option value="2">Country 2 (B)</option>
                        </select>
                    </div>
                </div>
            </div>
            <div data-name="State" class="s_website_form_field s_website_form_custom" data-type="many2one">
                <div>
                    <label class="s_website_form_label" for="state">
                        <span class="s_website_form_label_content">State</span>
                    </label>
                    <div>
                        <select class="form-select s_website_form_input" data-link-state-to-country="true" name="state_id" id="state">
                            <option value=""></option>
                            <option data-country-id="1" value="s1">State 1 (A)</option>
                            <option data-country-id="2" value="s2">State 2 (B)</option>
                            <option data-country-id="2" value="s3">State 3 (B)</option>
                            <option data-country-id="1" value="s4">State 4 (A)</option>
                            <option data-country-id="2" value="s5">State 5 (B)</option>
                        </select>
                    </div>
                </div>
            </div>
        </form></section>`,
        { waitForStart: false }
    );

    expect(core.interactions).toHaveLength(1);

    expect(".s_website_form_input[name='country_id']").toHaveValue("1");
    expect(".s_website_form_input[name='state_id'] > option").toHaveCount(3);
    expect(
        queryAll(".s_website_form_input[name='state_id'] > option").every(
            (option) => !option.value || option.dataset.countryId === "1"
        )
    ).toBe(true);

    const countryField = queryOne(".s_website_form_input[name='country_id']");
    countryField.value = "2";
    countryField.dispatchEvent(new Event("change"));

    expect(".s_website_form_input[name='state_id'] > option").toHaveCount(4);
    expect(
        queryAll(".s_website_form_input[name='state_id'] > option").every(
            (option) => !option.value || option.dataset.countryId === "2"
        )
    ).toBe(true);
});
