from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PayrollSheet(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet'
    _description = 'Payroll Sheet (01-LDTL)'
    _order = 'date desc, name'

    name = fields.Char('Number', required=True, copy=False)
    date = fields.Date('Date', default=fields.Date.context_today, required=True)
    month = fields.Char('Month/Year', required=True)
    department_id = fields.Many2one('hr.department', string='Department', ondelete='set null')
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True,
                                 default=lambda self: self.env.company)
    line_ids = fields.One2many('l10n_vn_tt99.payroll_sheet_line', 'sheet_id', string='Lines')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
    ], default='draft', string='Status')
    prepared_by = fields.Many2one('res.users', string='Prepared by', default=lambda self: self.env.user)
    approved_by = fields.Many2one('res.users', string='Approved by')
    total_amount = fields.Float('Total amount', compute='_compute_total', store=True)

    _name_uniq = models.Constraint('unique(company_id, name)', 'The number must be unique in each company.')

    @api.depends('line_ids.total')
    def _compute_total(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('total'))


class PayrollSheetLine(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet_line'
    _description = 'Payroll Sheet Line'
    _order = 'sheet_id, employee_id'

    sheet_id = fields.Many2one('l10n_vn_tt99.payroll_sheet', string='Payroll sheet', required=True, ondelete='cascade')
    company_id = fields.Many2one(related='sheet_id.company_id', store=True, index=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, ondelete='restrict')
    position = fields.Char('Position')
    salary_base = fields.Float('Base salary')
    allowance = fields.Float('Allowance')
    deduction = fields.Float('Deduction')
    bonus = fields.Float('Bonus')
    total = fields.Float('Amount', compute='_compute_total_line', store=True)
    note = fields.Text('Note')

    @api.depends('salary_base', 'allowance', 'deduction', 'bonus')
    def _compute_total_line(self):
        for line in self:
            line.total = line.salary_base + line.allowance + line.bonus - line.deduction

    @api.constrains('sheet_id', 'employee_id')
    def _check_unique_employee(self):
        for line in self:
            if line.sheet_id and line.employee_id:
                duplicate = self.search([
                    ('sheet_id', '=', line.sheet_id.id),
                    ('employee_id', '=', line.employee_id.id),
                    ('id', '!=', line.id),
                ])
                if duplicate:
                    raise ValidationError(self.env._(
                        'Employee "%(name)s" is already in this payroll sheet.', name=line.employee_id.name))
