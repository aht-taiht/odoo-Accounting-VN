# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    pit_calculation_method = fields.Selection([
        ('progressive', 'Lũy tiến từng phần'),
        ('fixed', 'Tỷ lệ cố định trên thu nhập tính thuế'),
        ('non_resident', 'Không cư trú (20% trên thu nhập, không giảm trừ)'),
        ('exempt', 'Được miễn thuế'),
    ], string='Phuong phap tinh thue TNCN', default='progressive',
       help='Cách tính thuế TNCN cho nhân viên này:\n'
            '- Lũy tiến: biểu thuế theo ngày hiệu lực (7 bậc đến 2025, 5 bậc từ 2026)\n'
            '- Tỷ lệ cố định: phần trăm trên thu nhập tính thuế sau giảm trừ\n'
            '- Không cư trú: 20% trên thu nhập từ tiền lương, không giảm trừ (Luật 109/2025/QH15 Đ21)\n'
            '- Được miễn thuế: không tính thuế')
    pit_fixed_rate = fields.Float(
        'Ty le thue TNCN co dinh (%)',
        digits=(5, 2),
        help='Tỷ lệ áp dụng khi phương pháp là "Tỷ lệ cố định". Người không cư trú dùng phương pháp '
             '"Không cư trú" (20%), không dùng tỷ lệ này.',
    )
    pit_exempt_reason = fields.Char(
        'Ly do mien thue TNCN',
        help='Ly do duoc mien thue TNCN (vi du: quyen miễn ngoai giao, hợp đồng thuế, v.v.).',
    )
    pit_dependents_count = fields.Integer(
        'So nguoi phu thuoc',
        default=0,
        help='So nguoi phu thuoc de tinh khoan khau tru thue TNCN.',
    )
