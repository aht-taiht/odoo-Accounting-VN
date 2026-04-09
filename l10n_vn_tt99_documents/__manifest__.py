{
    'name': 'Vietnam - Thong tu 99 Documents',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localizations',
    'description': 'Accounting documents for Thong tu 99/2025/TT-BTC: receipts, payments, warehouse slips, payroll',
    'depends': ['account', 'stock', 'l10n_vn_tt99_core'],
    'data': [
        'data/ir_sequences.xml',
        'data/report_actions.xml',
        'views/document_views.xml',
        'security/ir.model.access.csv',
    ],
    'license': 'LGPL-3',
}
