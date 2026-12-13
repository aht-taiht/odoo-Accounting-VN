# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    pit_calculation_method = fields.Selection([
        ('progressive', 'Lũy tiến từng phần'),
        ('fixed', 'Tỷ lệ cố định trên thu nhập tính thuế'),
        ('non_resident', 'Không cư trú (20% trên thu nhập, không giảm trừ)'),
        ('exempt', 'Được miễn thuế'),
    ], string='Phương pháp tính thuế TNCN', default='progressive',
       help='Cách tính thuế TNCN cho nhân viên này:\n'
            '- Lũy tiến: biểu thuế theo ngày hiệu lực (7 bậc đến 2025, 5 bậc từ 2026)\n'
            '- Tỷ lệ cố định: phần trăm trên thu nhập tính thuế sau giảm trừ\n'
            '- Không cư trú: 20% trên thu nhập từ tiền lương, không giảm trừ (Luật 109/2025/QH15 Đ21)\n'
            '- Được miễn thuế: không tính thuế')
    pit_fixed_rate = fields.Float(
        'Thuế suất TNCN cố định (%)',
        digits=(5, 2),
        help='Tỷ lệ áp dụng khi phương pháp là "Tỷ lệ cố định". Người không cư trú dùng phương pháp '
             '"Không cư trú" (20%), không dùng tỷ lệ này.',
    )
    pit_exempt_reason = fields.Char(
        'Lý do miễn thuế TNCN',
        help='Lý do được miễn thuế TNCN (ví dụ: quyền miễn trừ ngoại giao, hiệp định thuế, v.v.).',
    )
    pit_dependents_count = fields.Integer(
        'Số người phụ thuộc',
        default=0,
        help='Số người phụ thuộc dùng để tính giảm trừ gia cảnh.',
    )
