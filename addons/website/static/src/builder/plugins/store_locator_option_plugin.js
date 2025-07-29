import { BuilderAction } from "@html_builder/core/builder_action";
import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";
import { StoreLocatorOption } from "./store_locator_option";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

class StoreLocatorOptionPlugin extends Plugin {
    static id = "storeLocatorOption";
    resources = {
        builder_options: [StoreLocatorOption],
        builder_actions: {
            addLocationToStoreLocatorAction,
            refreshAllLocationsAction,
        },
        clean_for_save_handlers: this.cleanForSave.bind(this),
    };

    cleanForSave({ root }) {
        // Remove store_locator snippets without entries
        const storeLocatorSnippets = root.querySelectorAll(".s_store_locator");
        storeLocatorSnippets.forEach((snippet) => {
            const locationList = JSON.parse(snippet.dataset.renderListItems || "[]");
            if (locationList.length == 0) {
                snippet.remove();
            }
        });
    }
}

export class addLocationToStoreLocatorAction extends BuilderAction {
    static id = "addLocationToStoreLocator";

    setup() {
        // this.openingHoursListProm is intentionally not awaited for here. The
        // awaiting happens in load(), so that the ORM call executes only once
        // on the first load().
        this.openingHoursListProm = getOpeningHoursList(this.services.orm);
    }

    async load({ editingElement, value }) {
        const newLocationsList = JSON.parse(value);
        const oldLocationsList = JSON.parse(editingElement.dataset.renderListItems || "[]");
        if (oldLocationsList.length < newLocationsList.length) {
            // We are adding a location (apply is called also when removing an item)
            const newLocation = newLocationsList.at(-1);
            if (!newLocation.partner_latitude && !newLocation.partner_longitude) {
                // If the new entry does not have geolocation yet, we geolocalize it now
                // (the geolocation data may have been added already by other modules)
                await this.services.orm.call("res.partner", "geo_localize", [newLocation.id]);
                const newLocationCoordinates = await this.services.orm.read(
                    "res.partner",
                    [newLocation.id],
                    ["partner_latitude", "partner_longitude"]
                );
                newLocation.partner_latitude = newLocationCoordinates[0].partner_latitude;
                newLocation.partner_longitude = newLocationCoordinates[0].partner_longitude;
            }
            const openingHoursData = await this.openingHoursListProm;
            if (openingHoursData) {
                const newLocationOpeningHours = openingHoursData.find(
                    (entry) => entry.partner_id?.at(0) === newLocation.id
                );
                if (newLocationOpeningHours?.opening_hours) {
                    const newLocationCalendar = await this.services.orm.searchRead(
                        "resource.calendar.attendance",
                        [
                            ["day_period", "!=", "lunch"],
                            ["calendar_id", "=", newLocationOpeningHours.opening_hours[0]],
                        ],
                        ["calendar_id", "dayofweek", "day_period", "hour_from", "hour_to"]
                    );
                    newLocation.opening_hours = formatOpeningHours(newLocationCalendar);
                }
            }
        }
        return JSON.stringify(newLocationsList);
    }

    async apply({ editingElement, value, loadResult }) {
        let newLocationsList;
        if (loadResult) {
            newLocationsList = JSON.parse(loadResult);
        } else {
            newLocationsList = JSON.parse(value || "[]");
        }
        const oldLocationsList = JSON.parse(editingElement.dataset.renderListItems || "[]");
        if (oldLocationsList.length < newLocationsList.length) {
            const newLocation = newLocationsList.at(-1);
            if (!newLocation.partner_latitude && !newLocation.partner_longitude) {
                // If geolocation failed, we display an error message and do not add the entry
                this.services.dialog.add(ConfirmationDialog, {
                    title: _t("Geolocation Failed"),
                    body: _t(
                        "This location could not be geolocalized. Please make sure that the address is complete and correct."
                    ),
                });
                return;
            }
        }
        editingElement.dataset.renderListItems = JSON.stringify(newLocationsList);
    }

    getValue({ editingElement }) {
        return editingElement.dataset.renderListItems;
    }
}
export class refreshAllLocationsAction extends BuilderAction {
    static id = "refreshAllLocations";

    setup() {
        this.openingHoursListProm = getOpeningHoursList(this.services.orm);
    }

    async apply({ editingElement }) {
        const selectedLocations = JSON.parse(editingElement.dataset.renderListItems || "[]");
        const locationIds = selectedLocations.map((location) => location.id);
        if (!locationIds) {
            return;
        }

        // Force a new geolocalization of the entries
        const geolocalizeProms = [];
        locationIds.map((id) =>
            geolocalizeProms.push(this.services.orm.call("res.partner", "geo_localize", [id]))
        );
        await Promise.all(geolocalizeProms);

        // Update every field
        const updatedLocationsData = await this.services.orm.read("res.partner", locationIds, [
            "city",
            "contact_address_inline",
            "commercial_company_name",
            "country_id",
            "display_name",
            "email",
            "name",
            "partner_latitude",
            "partner_longitude",
            "phone",
            "street",
            "zip",
        ]);
        updatedLocationsData.forEach((locationData) => {
            const location = selectedLocations.find((loc) => loc.id === locationData.id);
            if (location) {
                Object.assign(location, locationData);
            }
        });

        // Update the opening hours
        const openingHoursData = await this.openingHoursListProm;
        if (openingHoursData) {
            await this.updateOpeningHours(selectedLocations, openingHoursData);
        }

        // Record the changes onto editingElement
        editingElement.dataset.renderListItems = JSON.stringify(selectedLocations);
    }

    updateOpeningHours(locations, openingHoursData) {
        const proms = [];
        locations.map((location) => {
            const locationOpeningHours = openingHoursData.find(
                (entry) => entry.partner_id?.at(0) === location.id
            );
            if (locationOpeningHours?.opening_hours) {
                proms.push(
                    this.services.orm
                        .searchRead(
                            "resource.calendar.attendance",
                            [
                                ["day_period", "!=", "lunch"],
                                ["calendar_id", "=", locationOpeningHours.opening_hours[0]],
                            ],
                            ["calendar_id", "dayofweek", "day_period", "hour_from", "hour_to"]
                        )
                        .then(
                            (locationCalendar) =>
                                (location.openingHours = formatOpeningHours(locationCalendar))
                        )
                );
            }
        });
        return Promise.all(proms);
    }
}

/**
 * Returns the list of partner_id and opening_hours from stock.warehouse.
 * If the list cannot be retrieved (e.g. if the module is not installed) returns
 * an empty array instead.
 *
 * @param {Object} ormService the ORM service to invoke
 *
 * @returns {Array}
 */
async function getOpeningHoursList(ormService) {
    let openingHours;
    await ormService.searchRead("stock.warehouse", [], ["partner_id", "opening_hours"]).then(
        (results) => (openingHours = results),
        () => (openingHours = [])
    );
    return openingHours;
}

/**
 * Formats opening hours information to make it compatible with the
 * LocationSelectorComponent. Returns an object containing an array of strings
 * for each day of the week. The strings are time periods in the format
 * "start_time - end_time".
 *
 * @param {Array} openingHours list of opening period objects to format
 *
 * @returns {Object}
 */
function formatOpeningHours(openingHours) {
    function toTimeString(hour) {
        const h = Math.floor(hour);
        const m = Math.round((hour - h) * 60);
        return `${h}:${m.toString().padStart(2, "0")}`;
    }
    const formattedOpeningHours = {
        0: [],
        1: [],
        2: [],
        3: [],
        4: [],
        5: [],
        6: [],
    };
    openingHours.forEach((period) => {
        formattedOpeningHours[period.dayofweek].push(
            `${toTimeString(period.hour_from)} - ${toTimeString(period.hour_to)}`
        );
    });
    return formattedOpeningHours;
}

registry.category("website-plugins").add(StoreLocatorOptionPlugin.id, StoreLocatorOptionPlugin);
