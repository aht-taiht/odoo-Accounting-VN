{
    'name': 'Vietnam TT99 Migration Wizard',
    'version': '19.0.1.0.1',
    'category': 'Accounting/Localisation',
    'summary': 'Chuyen doi so du ke toan theo Thong tu 99/2025/TT-BTC',
    'description': """
        ======================================
        Vietnam TT99 Migration Wizard
        ======================================
        Migrate account balances to comply with TT99/2025/TT-BTC

        A wizard proposes the TT99 transfers (TT 99/2025/TT-BTC Đ29-30) whose source account exists
        with a balance; the accountant enters the detail amount, reviews the draft entry and posts it.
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
    'installable': True,
    'application': False,
    'auto_install': False,
}
