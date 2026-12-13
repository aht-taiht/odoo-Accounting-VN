{
    'name': 'Vietnam - Personal Income Tax (PIT)',
    'version': '19.0.1.0.3',
    'category': 'Accounting/Localizations',
    'summary': 'Vietnam PIT brackets and calculation (5-bracket system, effective 2026)',
    'description': """
        ======================================
        Vietnam Personal Income Tax (PIT)
        ======================================
        Provides PIT bracket model and calculation for Vietnam.
        Compatible with 2026 tax law (5-bracket progressive system).

        Features:
        - PIT bracket configuration (5 brackets: 5%, 10%, 20%, 30%, 35%)
        - Family deductions as dated records (Accounting > Configuration > PIT)
        - Per-employee calculation method (progressive/fixed/exempt)
    """,
    'author': 'Your Company',
    'website': '',
    'license': 'LGPL-3',
    'depends': [
        'account',
        'hr',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/pit_brackets_2025.xml',
        'data/pit_brackets_2026.xml',
        'data/pit_deductions.xml',
        'views/pit_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
