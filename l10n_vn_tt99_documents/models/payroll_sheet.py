from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PayrollSheet(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet'
    _description = _('Bang thanh toan tien luong (01-LDTL)')
    _order = 'date desc, name'

    name = fields.Char(_('So phieu'), required=True, copy=False)
    date = fields.Date(_('Ngay lap'), default=fields.Date.context_today, required=True)
    month = fields.Char(_('Thang nam'), required=True)
    department_id = fields.Many2one('hr.department', string=_('Phong ban'), ondelete='set null')
    line_ids = fields.One2many('l10n_vn_tt99.payroll_sheet_line', 'sheet_id', string=_('Dong'))
    state = fields.Selection([
        ('draft', _('Nham ban')),
        ('approved', _('Da duyet')),
    ], default='draft', string=_('Trang thai'))
    prepared_by = fields.Many2one('res.users', string=_('Nguoi lap'), default=lambda self: self.env.user)
    approved_by = fields.Many2one('res.users', string=_('Nguoi duyet'))
    total_amount = fields.Float(_('Tong tien'), compute='_compute_total', store=True)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', _('So phieu phai la duy nhat!')),
    ]

    @api.depends('line_ids.total')
    def _compute_total(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('total'))


class PayrollSheetLine(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet_line'
    _description = _('Dong bang luong')
    _order = 'sheet_id, employee_id'

    sheet_id = fields.Many2one('l10n_vn_tt99.payroll_sheet', string=_('Bang luong'), required=True, ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string=_('Nhan vien'), required=True, ondelete='restrict')
    position = fields.Char(_('Chuc vu'))
    salary_base = fields.Float(_('Luong co ban'))
    allowance = fields.Float(_('Phu cap'))
    deduction = fields.Float(_('Khau tru'))
    bonus = fields.Float(_('Thuong'))
    total = fields.Float(_('Thanh tien'), compute='_compute_total_line', store=True)
    note = fields.Text(_('Ghi chu'))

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
