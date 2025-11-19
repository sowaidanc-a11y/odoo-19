import { Component } from "@odoo/owl";

export class TipReceipt extends Component {
    static template = "pos_restaurant.TipReceipt";
    static props = ["data", "total", "order"];

    get total() {
        return this.props.total;
    }
}
