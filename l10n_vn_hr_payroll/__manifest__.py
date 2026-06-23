{
    'name': 'Vietnam - HR Payroll',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'author': 'Your Company',
    'summary': 'Vietnam HR Payroll - PIT and insurance integration with hr_payroll',
    'depends': [
        'hr_payroll',
        'l10n_vn',
        'l10n_vn_pit',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/insurance_rates.xml',
        'views/payslip_vn_views.xml',
    ],
    'installable': True,
    'application': False,
}