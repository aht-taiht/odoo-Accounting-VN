{
    'name': 'Vietnam - Tax Compliance',
    'version': '19.0.1.0.5',
    'license': 'LGPL-3',
    'category': 'Accounting/Localizations',
    'author': 'Your Company',
    'summary': 'Tax compliance features: VAT declaration GDT XML export, license fee tracking',
    'depends': [
        'l10n_vn_tt99_tax',
        'l10n_vn_tt99_reports',
        'l10n_vn_pit',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/tax_compliance_security.xml',
        'views/vat_declaration_views.xml',
        'views/license_fee_views.xml',
        'views/menuitems.xml',
    ],
    'installable': True,
    'application': False,
}
