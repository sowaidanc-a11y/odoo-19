import {
    onWillStart,
    useEffect,
    useState,
} from '@odoo/owl';
import { patch } from '@web/core/utils/patch';
import { rpc } from '@web/core/network/rpc';
import { SelectMenu } from '@web/core/select_menu/select_menu';
import { _t } from '@web/core/l10n/translation';

import {
    LocationSelectorDialog
} from '@delivery/js/location_selector/location_selector_dialog/location_selector_dialog';

patch(LocationSelectorDialog, {
    components: {
        ...LocationSelectorDialog.components,
        SelectMenu,
    },
    props: {
        ...LocationSelectorDialog.props,
        productId: { type: Number, optional: true },
        isProductPage: { type: Boolean, optional: true },
        uomId: { type: Number, optional: true },
        countryCode: { type: String, optional: true },
        deliveryMethodId: Number,
        deliveryMethodType: String,
    },
});

patch(LocationSelectorDialog.prototype, {
    setup() {
        super.setup();
        if (this.isClickAndCollect) {
            this.state = useState({
                ...this.state,
                countries: [],
                savedZipCodes: {},
                selectedCountry: {},
                allPickupLocations: []
            });
            onWillStart(async () => {
                this.state.countries = await this._getCountries();
                if (this.state.countries.length > 0) {
                    let selectedCountryCode = this.state.countries[0].value;
                    if (this.props.countryCode) {
                        selectedCountryCode = this.state.countries.find(
                            (country) => country.value.code == this.props.countryCode
                        ).value;
                    }
                    this.setSelectedCountry(selectedCountryCode);
                }
            });

            // Save zipcode to current country.
            useEffect(
                (zipCode) => {
                    this.state.savedZipCodes[this.state.selectedCountry.code] = zipCode;
                },
                () => [this.state.zipCode]
            );
        }
    },

    /**
     * Check if delivery type is click & collect
     *
     */
    get isClickAndCollect() {
        return this.props.deliveryMethodType == 'in_store';
    },

    _getLocationsParams() {
        let params = super._getLocationsParams(...arguments);
        if (this.props.isProductPage) {
            params.product_id = this.props.productId;
            params.uom_id = this.props.uomId;
        }
        if (this.isClickAndCollect && this.state.selectedCountry.code) {
            params.country_code = this.state.selectedCountry.code;
        }
        return params;
    },

    /**
     * Override
     * Check if country was changed for click and collect in checkout page.
     *
     * @return {Boolean} Whether we need to show tax recomputation warning.
     */
    get taxRecomputationWarning() {
        if (
            !this.props.isProductPage &&
            this.isClickAndCollect &&
            this.props.countryCode !== '' &&
            this.props.countryCode !== this.state.selectedCountry.code
        )
            return _t("This address may require to recompute taxes.");
        return "";
    },

    /**
     * Set the selectedCountry in the state, and save the zipcode to be displayed,
     * if a previously selected country is reselected.
     *
     * @param {String} country_code - The selected country code.
     *
     * @returns {void}
     */
    setSelectedCountry(value) {
        this.state.selectedCountry = value;
        this.state.zipCode = this.state.savedZipCodes[value.code];
        this.filterLocationsByCountry(true);
    },

    /**
     * Filter locations by the selected country
     *
     * @returns {void}
     */
    filterLocationsByCountry(resetLocations = false) {
        if (this.state.selectedCountry.code) {
            const locations = resetLocations ? this.state.allPickupLocations : this.state.locations;
            this.state.locations = locations.filter(
                (l) => l.country_code == this.state.selectedCountry.code
            );
        }

    },

    setPickupLocations(locations) {
        super.setPickupLocations(locations);
        this.filterLocationsByCountry();
    },

    /**
     * Fetch the available countries for the delivery method.
     *
     * @private
     * @return {Object} The result values.
     */
    async _getCountries() {
        await this._updateLocations();
        this.state.allPickupLocations = this.state.locations;
        let countries = new Map();
        for (const location of this.state.locations) {
            const country_code = location.country.value.code;
            if (!countries.has(country_code)) {
                countries.set(country_code, location.country);
            }
        }
        return [...countries.values()];
    },

    /**
     * Override
     * Check if list view is needed if there's  multiple countries.
     *
     * @return {Boolean} Whether we need to show list view.
     */
    get showListView() {
        return super.showListView || this.state.countries.length > 1;
    },
});
