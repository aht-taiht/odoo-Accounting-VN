{
    'name': 'Vietnam - Retail Method Pricing',
    'version': '19.0.1.0.2',
    'license': 'LGPL-3',
    'category': 'Accounting/Localizations',
    'author': 'Your Company',
    'summary': 'Tính giá vốn hàng bán theo phương pháp giá bán lẻ — TT 99/2025/TT-BTC',
    'depends': [
        'l10n_vn',
        'stock_account',
        'l10n_vn_tt99_core',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/retail_security.xml',
        'views/product_category_views.xml',
        'views/retail_period_config_views.xml',
        'views/menuitems.xml',
        'data/retail_sequences.xml',
    ],
    'installable': True,
    'application': False,
}
