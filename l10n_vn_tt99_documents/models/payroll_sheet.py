from odoo import models, fields


class PayrollSheet(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet'
    _description = 'Bang thanh toan tien luong (01-LDTL)'

    name = fields.Char('So phieu', required=True, copy=False)
    date = fields.Date('Ngay lap', default=fields.Date.context_today, required=True)
    month = fields.Char('Thang nam', required=True)
    department_id = fields.Many2one('hr.department', string='Phong ban')
    line_ids = fields.One2many('l10n_vn_tt99.payroll_sheet_line', 'sheet_id', string='Dong')
    state = fields.Selection([('draft', 'Nham ban'), ('approved', 'Da duyet')], default='draft', string='Trang thai')
    prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    approved_by = fields.Many2one('res.users', string='Nguoi duyet')
    total_amount = fields.Float('Tong tien', compute='_compute_total', store=True)

    def _compute_total(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('total'))


class PayrollSheetLine(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet_line'
    _description = 'Dong bang luong'

    sheet_id = fields.Many2one('l10n_vn_tt99.payroll_sheet', string='Bang luong', required=True, ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string='Nhan vien', required=True)
    position = fields.Char('Chuc vu')
    salary_base = fields.Float('Luong co ban')
    allowance = fields.Float('Phu cap')
    deduction = fields.Float('Khau tru')
    bonus = fields.Float('Thuong')
    total = fields.Float('Thanh tien')
    note = fields.Text('Ghi chu')
