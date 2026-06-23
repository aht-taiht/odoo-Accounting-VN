{
    'name': 'Vietnam TT99 Migration Wizard',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localisation',
    'summary': 'Chuyen doi so du ke toan theo Thong tu 99/2025/TT-BTC',
    'description': """
        ======================================
        Vietnam TT99 Migration Wizard
        ======================================
        Migrate account balances to comply with TT99/2025/TT-BTC

        Transfers:
        - 3388 -> 332 (Co tuc)
        - 2413 -> 2414 (Nang cap TSCD)
        - 441 -> 4118 (Von khac)
        - 466 -> 4118 (Von khac)
    """,
    'author': 'Your Company',
    'website': '',
    'license': 'LGPL-3',
    'depends': [
        'account',
        'l10n_vn_tt99_core',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/migration_wizard.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
