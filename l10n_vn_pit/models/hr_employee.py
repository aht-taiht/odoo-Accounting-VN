# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    pit_calculation_method = fields.Selection([
        ('progressive', _('Luy tien (5 bac)')),
        ('fixed', _('Ty le co dinh')),
        ('exempt', _('Duoc mien thue')),
    ], string=_('Phuong phap tinh thue TNCN'), default='progressive',
       help=_('Cach tinh thue thu nhap ca nhan cho nhan vien nay:\n'
              '- Luy tien: He thong 5 bac tieu chuan (2026)\n'
              '- Ty le co dinh: Phan tram co dinh tren thu nhap chiu thue (cho chuyen gia nuoc ngoai, v.v.)\n'
              '- Duoc mien thue: Khong co thue (truong hop dac biet: ngoai giao, v.v.)'))
    pit_fixed_rate = fields.Float(
        _('Ty le thue TNCN co dinh (%)'),
        digits=(5, 2),
        help=_('Ty le thue TNCN co dinh neu phuong phap tinh la "Ty le co dinh". '
               'Ty le thong thuong: 10% (khong cu tru), 20% (tu doanh nhan).'),
    )
    pit_exempt_reason = fields.Char(
        _('Ly do mien thue TNCN'),
        help=_('Ly do duoc mien thue TNCN (vi du: quyen miễn ngoai giao, hợp đồng thuế, v.v.).'),
    )
    pit_dependents_count = fields.Integer(
        _('So nguoi phu thuoc'),
        default=0,
        help=_('So nguoi phu thuoc de tinh khoan khau tru thue TNCN.'),
    )
