{
    'name': 'Vietnam - Thong tu 99 Tax Reports',
    'version': '19.0.1.0.3',
    'category': 'Accounting/Localizations',
    'description': 'Tax reports for Thong tu 99/2025/TT-BTC: 01A/GTGT, CIT, PIT',
    'author': 'Your Company',
    'depends': ['account_reports', 'l10n_vn', 'l10n_vn_reports', 'l10n_vn_tt99_core'],
    'data': [
        'data/form_01a_gtgt.xml',
        'data/vat_invoice_listing.xml',
        'data/cit_temporary.xml',
        'data/cit_final.xml',
        'data/pit_report.xml',
        'data/tax_menus.xml',
        'security/ir.model.access.csv',
    ],
    'license': 'LGPL-3',
}
