import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

export class StateFormField extends Interaction {
    static selector =
        ".s_website_form:has([name='country_id']) .s_website_form_input[data-link-state-to-country='true']";
    dynamicSelectors = {
        ...this.dynamicSelectors,
        _countryField: () =>
            this.el.closest("form").querySelector(".s_website_form_input[name='country_id']"),
    };
    dynamicContent = {
        _root: {
            "t-on-change": this.onStateFieldChange,
            "t-att-disabled": (el) =>
                // disable the state field if there is no option to select,
                // or if there's only the empty one
                (el.options.length <= 1 && !el.options[0]?.value) || undefined,
        },
        _countryField: {
            "t-on-change": this.onCountryFieldChange,
        },
    };

    setup() {
        // Cloning ensures we keep a detached copy that we can re-append later.
        this.allOptions = Array.from(this.el.querySelectorAll("option")).map((opt) =>
            opt.cloneNode(true)
        );

        this.countryField = this.el
            .closest("form")
            .querySelector(".s_website_form_input[name='country_id']");
        this.selectedCountryId =
            this.countryField.value || this.countryField.querySelector("[selected]")?.value || "";

        this.availableCountriesIds = Array.from(this.countryField.querySelectorAll("option")).map(
            (opt) => opt.value
        );
        this.updateStateOptionsBasedOnCountry();
    }

    destroy() {
        if (this.allOptions) {
            this.el.innerHTML = "";
            for (const opt of this.allOptions) {
                this.el.appendChild(opt.cloneNode(true));
            }
        }
    }

    onCountryFieldChange() {
        this.selectedCountryId = this.countryField.value;
        this.updateStateOptionsBasedOnCountry();
    }

    onStateFieldChange() {
        this.selectedStateId = this.el.value;
        if (!this.selectedStateId) {
            return;
        }
        this.selectedCountryId =
            Array.from(this.el.options).find((option) => option.value === this.selectedStateId)
                ?.dataset.countryId || "";
        this.countryField.value = this.selectedCountryId;
        this.updateStateOptionsBasedOnCountry();
    }

    updateStateOptionsBasedOnCountry() {
        if (!this.allOptions) {
            return;
        }

        const currentValue = this.el.value;
        this.el.innerHTML = "";

        for (const optClone of this.allOptions) {
            const optionCountryId = optClone.getAttribute("data-country-id") || "";
            if (
                (!this.selectedCountryId && this.availableCountriesIds.includes(optionCountryId)) ||
                !optClone.value ||
                optionCountryId === this.selectedCountryId
            ) {
                this.el.appendChild(optClone.cloneNode(true));
            }
        }

        // If previous selected value is no longer present, clear selection.
        const stillPresent = Array.from(this.el.options).some((opt) => opt.value === currentValue);
        if (currentValue && stillPresent) {
            this.el.value = currentValue;
        }
    }
}

registry.category("public.interactions").add("website.state_form_field", StateFormField);
