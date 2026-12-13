{
    'name': 'Vietnam - Full BCTC Reports',
    'version': '19.0.1.0.1',
    'license': 'LGPL-3',
    'category': 'Accounting/Localizations',
    'author': 'Your Company',
    'summary': 'Detail ledger by product/category for BCTC - Nhập xuất tồn theo mặt hàng',
    'depends': [
        'l10n_vn_tt99_reports',
        'account_reports',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/bctc_security.xml',
        'views/detail_ledger_views.xml',
        'views/menuitems.xml',
    ],
    'installable': True,
    'application': False,
}