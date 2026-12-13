from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PayrollSheet(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet'
    _description = 'Bang thanh toan tien luong (01-LDTL)'
    _order = 'date desc, name'

    name = fields.Char('So phieu', required=True, copy=False)
    date = fields.Date('Ngay lap', default=fields.Date.context_today, required=True)
    month = fields.Char('Thang nam', required=True)
    department_id = fields.Many2one('hr.department', string='Phong ban', ondelete='set null')
    company_id = fields.Many2one('res.company', 'Công ty', required=True, index=True,
                                 default=lambda self: self.env.company)
    line_ids = fields.One2many('l10n_vn_tt99.payroll_sheet_line', 'sheet_id', string='Dong')
    state = fields.Selection([
        ('draft', 'Nham ban'),
        ('approved', 'Da duyet'),
    ], default='draft', string='Trang thai')
    prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    approved_by = fields.Many2one('res.users', string='Nguoi duyet')
    total_amount = fields.Float('Tong tien', compute='_compute_total', store=True)

    _name_uniq = models.Constraint('unique(company_id, name)', 'Số phiếu phải là duy nhất trong mỗi công ty!')

    @api.depends('line_ids.total')
    def _compute_total(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('total'))


class PayrollSheetLine(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet_line'
    _description = 'Dong bang luong'
    _order = 'sheet_id, employee_id'

    sheet_id = fields.Many2one('l10n_vn_tt99.payroll_sheet', string='Bang luong', required=True, ondelete='cascade')
    company_id = fields.Many2one(related='sheet_id.company_id', store=True, index=True)
    employee_id = fields.Many2one('hr.employee', string='Nhan vien', required=True, ondelete='restrict')
    position = fields.Char('Chuc vu')
    salary_base = fields.Float('Luong co ban')
    allowance = fields.Float('Phu cap')
    deduction = fields.Float('Khau tru')
    bonus = fields.Float('Thuong')
    total = fields.Float('Thanh tien', compute='_compute_total_line', store=True)
    note = fields.Text('Ghi chu')

    @api.depends('salary_base', 'allowance', 'deduction', 'bonus')
    def _compute_total_line(self):
        for line in self:
            line.total = line.salary_base + line.allowance + line.bonus - line.deduction

    @api.constrains('sheet_id', 'employee_id')
    def _check_unique_employee(self):
        for line in self:
            if line.sheet_id and line.employee_id:
                dup = self.search([
                    ('sheet_id', '=', line.sheet_id.id),
                    ('employee_id', '=', line.employee_id.id),
                    ('id', '!=', line.id),
                ])
                if dup:
                    raise ValidationError(_(
                        'Nhan vien "%(name)s" da ton tai trong bang luong!',
                        name=line.employee_id.name,
                    ))
