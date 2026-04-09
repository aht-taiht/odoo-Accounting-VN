{
    'name': 'Vietnam - Thong tu 99 Reports',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localizations',
    'description': 'Financial reports B01-DN, B02-DN, B03-DN, B09-DN for Thong tu 99/2025/TT-BTC',
    'depends': ['account_reports', 'l10n_vn_reports', 'l10n_vn_tt99_core'],
    'data': [
        'data/balance_sheet_b01dn.xml',
        'data/profit_loss_b02dn.xml',
        'data/cash_flow_b03dn.xml',
        'data/financial_notes_b09dn.xml',
        'report/report_actions.xml',
        'security/ir.model.access.csv',
    ],
    'license': 'LGPL-3',
}
