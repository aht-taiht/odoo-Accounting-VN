{
    'name': 'Vietnam - HR Payroll',
    'version': '19.0.1.0.1',
    'license': 'LGPL-3',
    'category': 'Human Resources/Payroll',
    'author': 'RobertHoang',
    'maintainer': 'RobertHoang',
    'website': 'https://innovasol.tech',
    'support': 'support@innovasol.tech',
    'summary': 'Vietnam HR Payroll - PIT and insurance integration with hr_payroll',
    'depends': [
        'hr_payroll',
        'l10n_vn',
        'l10n_vn_pit',
    ],
    'data': [
        'data/insurance_rates.xml',
        'views/payslip_vn_views.xml',
    ],
    'installable': True,
    'application': False,
}