import { Component } from '@odoo/owl';
import { registry } from '@web/core/registry';
import { standardWidgetProps } from '@web/views/widgets/standard_widget_props';

export class SectionState extends Component {
    static template = 'account.SectionState';
    static props = {
        ...standardWidgetProps,
        iconMapping: { type: Object, optional: true }
    };

    get iconInfo(){
        for (const [field, icon] of Object.entries(this.props.iconMapping)) {
            if (this.props.record.data[field]) {
                return {
                    iconClass: icon,
                    title: this.props.record.fields[field].help,
                };
            }
        }

        return {
            iconClass: '',
            title: '',
        };
    }
}

export const sectionStateWidget = {
    component: SectionState,
    extractProps: ({ options }) => ({
        iconMapping: options || {}
    }),
    listViewWidth: 20,
};

registry.category('view_widgets').add('section_state', sectionStateWidget);
