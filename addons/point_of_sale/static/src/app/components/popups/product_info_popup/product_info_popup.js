import { Dialog } from "@web/core/dialog/dialog";
import { usePos } from "@point_of_sale/app/hooks/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { Component, onMounted, onWillUnmount, xml, useState } from "@odoo/owl";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

const { DateTime } = luxon;

export class ProductInfoPopup extends Component {
    static template = "point_of_sale.ProductInfoPopup";
    static components = { Dialog };
    static props = ["info", "productTemplate", "close"];

    setup() {
        this.pos = usePos();
        this.ui = useService("ui");
        this.dialog = useService("dialog");
        this.state = useState({ countdown: "", activeSnooze: undefined });

        this.backendDateFormat = "yyyy-MM-dd HH:mm:ss";
        this.countdownInterval = null;
        const snoozes = this.pos.config.pos_snooze_ids || [];
        this.state.activeSnooze = snoozes.find(
            (snooze) =>
                snooze.product_template_id?.id == this.props.productTemplate?.id &&
                snooze.start_time <= DateTime.now().toUTC() &&
                (snooze.end_time ? snooze.end_time >= DateTime.now().toUTC() : true) &&
                snooze.pos_config_id?.id == this.pos.config.id
        );

        onMounted(() => {
            if (this.state.activeSnooze) {
                this.updateCountdown();
                this.countdownInterval = setInterval(() => {
                    this.updateCountdown();
                }, 1000);
            }
        });

        onWillUnmount(() => {
            clearInterval(this.countdownInterval);
        });
    }
    searchProduct(productName) {
        this.pos.setSelectedCategory(0);
        this.pos.searchProductWord = productName;
        this.props.close();
    }
    _hasMarginsCostsAccessRights() {
        if (!this.pos.config.is_margins_costs_accessible_to_every_user) {
            return false;
        }
        return ["manager", "cashier"].includes(this.pos.getCashier()._role);
    }
    editProduct() {
        this.pos.editProduct(this.props.productTemplate);
        this.props.close();
    }
    get allowProductEdition() {
        return true; // Overrided in pos_hr
    }
    toggleFavorite() {
        this.pos.data.write("product.template", [this.props.productTemplate.id], {
            is_favorite: !this.props.productTemplate.is_favorite,
        });
    }
    updateCountdown() {
        const now = DateTime.now().toUTC();
        if (!this.state.activeSnooze.end_time) {
            this.state.countdown = "next session";
            return;
        }
        const diff = this.state.activeSnooze.end_time.diff(now, ["hours", "minutes", "seconds"]);
        if (diff.as("seconds") <= 0) {
            this.state.countdown = "";
            this.state.activeSnooze = undefined;
            clearInterval(this.countdownInterval);
            return;
        }

        this.state.countdown = diff.toFormat("hh:mm:ss");
        if (!this.ui.isSmall) {
            this.state.countdown + " left";
        }
    }
    async snooze(hours) {
        const start_time = DateTime.now().toUTC();
        const end_time = hours
            ? start_time.plus({ hours: hours }).toFormat(this.backendDateFormat)
            : null;
        const snooze = {
            start_time: start_time.toFormat(this.backendDateFormat),
            end_time: end_time,
            pos_config_id: this.pos.config.id,
            product_template_id: this.props.productTemplate.id,
        };
        const id = (await this.pos.data.create("pos.snooze", [snooze]))[0].id;
        this.state.activeSnooze = await this.pos.models["pos.snooze"].get(id);
        this.updateCountdown();
        this.countdownInterval = setInterval(() => {
            this.updateCountdown();
        }, 1000);
    }
    openSnoozeDialog() {
        if (this.state.activeSnooze) {
            this.dialog.add(ConfirmationDialog, {
                title: _t("Stop Snooze"),
                body: _t(
                    "Do you want to stop the snooze early and make the product available again immediately?"
                ),
                confirmLabel: _t("Yes"),
                confirm: () => {
                    this.pos.data.write("pos.snooze", [this.state.activeSnooze.id], {
                        end_time: DateTime.now().toUTC().toFormat(this.backendDateFormat),
                    });
                    this.state.activeSnooze = undefined;
                    this.state.countdown = "";

                    clearInterval(this.countdownInterval);
                },
                confirmClass: "btn-primary flex-grow-1 flrex-sm-grow-0",
                cancelClass: "btn-secondary flex-grow-1 flrex-sm-grow-0",
                cancelLabel: _t("Cancel"),
                cancel: () => {},
            });
            return;
        }
        this.dialog.add(SnoozeDialog, {
            name: this.props.productTemplate.display_name,
            onSave: async (hours) => {
                await this.snooze(hours);
            },
        });
    }
}

class SnoozeDialog extends Component {
    static components = { Dialog };
    static props = ["close", "name", "onSave"];
    static template = xml`
        <Dialog size="'sm'">
            <t t-set-slot="header">
                <h3>
                    Make
                    <t t-esc="this.props.name" />
                    unavailable for:
                </h3>
            </t>
            <div class="btn-group d-flex flex-column gap-2" role="group">
                <div class="row">
                    <label class="col form-check-label" for="1hour">1 Hour</label>
                    <div class="col text-end pe-4">
                        <input type="radio" class="form-check-input" name="btnradio" id="1hour" t-on-click="() => this.select(1)" checked="true"/>
                    </div>
                </div>
                <div class="row">
                    <label class="col form-check-label" for="2hour">2 Hour</label>
                    <div class="col text-end pe-4">
                        <input type="radio" class="form-check-input" name="btnradio" id="2hour" t-on-click="() => this.select(2)"/>
                    </div>
                </div>
                <div class="row">
                    <label class="col form-check-label" for="4hour">4 Hour</label>
                    <div class="col text-end pe-4">
                        <input type="radio" class="form-check-input" name="btnradio" id="4hour" t-on-click="() => this.select(4)"/>
                    </div>
                </div>
                <div class="row">
                    <label class="col form-check-label" for="session">Session</label>
                    <div class="col text-end pe-4">
                        <input type="radio" class="form-check-input" name="btnradio" id="session" t-on-click="() => this.select(0)"/>
                    </div>
                </div>
            </div>
            <t t-set-slot="footer">
                <div class="d-flex flex-row gap-2 w-100">
                    <button class="btn btn-primary flex-grow-1 flex-sm-grow-0" t-on-click="save">Apply</button>
                    <button class="btn btn-secondary flex-grow-1 flex-sm-grow-0" t-on-click="props.close">Discard</button>
                </div>
            </t>
        </Dialog>
    `;
    setup() {
        this.state = useState({ hours: 1 });
    }
    select(hours) {
        this.state.hours = hours;
    }
    save() {
        this.props.onSave(this.state.hours);
        this.props.close();
    }
}
