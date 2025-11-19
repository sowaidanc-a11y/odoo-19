{
    'name': "France - PDP E-reporting",
    'version': '1.0',
    'category': "Accounting/Localizations/Reporting",
    'summary': "Building blocks for France PDP e-reporting flows",
    'author': 'Odoo',
    'depends': [
        'l10n_fr_pdp',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/pdp_cron.xml',
        'data/flux10_transaction_report_template.xml',
        'views/res_company_views.xml',
        'views/account_move_views.xml',
        'views/pdp_flow_views.xml',
    ],
    'installable': True,
    'auto_install': True,
    'license': 'LGPL-3',
}
