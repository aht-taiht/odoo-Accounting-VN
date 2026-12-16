from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .numbering import is_manager, next_free_document_number, without_forged_defaults


class PayrollSheet(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet'
    _description = 'Payroll Sheet (01-LDTL)'
    _order = 'date desc, name'
    _check_company_auto = True

    name = fields.Char('Number', index=True, copy=False)
    date = fields.Date('Date', default=fields.Date.context_today, required=True)
    month = fields.Char('Month/Year', required=True)
    department_id = fields.Many2one('hr.department', string='Department', ondelete='set null', check_company=True)
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True,
                                 default=lambda self: self.env.company)
    line_ids = fields.One2many('l10n_vn_tt99.payroll_sheet_line', 'sheet_id', string='Lines')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
    ], default='draft', string='Status', copy=False)
    prepared_by = fields.Many2one('res.users', string='Prepared by', default=lambda self: self.env.user)
    approved_by = fields.Many2one('res.users', string='Approved by', copy=False)
    total_amount = fields.Float('Total amount', compute='_compute_total', store=True)

    _name_uniq = models.Constraint('unique(company_id, name)', 'The number must be unique in each company.')

    @api.depends('line_ids.total')
    def _compute_total(self):
        for record in self:
            record.total_amount = sum(record.line_ids.mapped('total'))

    @api.model_create_multi
    def create(self, vals_list):
        """A sheet starts as a draft; an accounting advisor may load approved ones (old data).

        The approval is applied once the lines exist: a line cannot be added to an approved sheet.
        """
        self = without_forged_defaults(self, 'state', 'approved_by')
        approvals = []
        clean = []
        for vals in vals_list:
            vals = dict(vals)
            approvals.append({key: vals.pop(key) for key in ('state', 'approved_by') if key in vals})
            clean.append(vals)
        if not is_manager(self.env) and any(a.get('state', 'draft') != 'draft' or a.get('approved_by') for a in approvals):
            raise AccessError(self.env._("Only an accounting advisor can approve a payroll sheet or set it back to draft."))
        sheets = super().create(clean)
        for sheet in sheets.filtered(lambda s: not s.name):
            # the sequence numbers the sheet, whoever creates it: not a change made by the user
            number = next_free_document_number(
                self.env, 'l10n_vn_tt99.payroll_sheet', sheet.company_id, self._name, 'name')
            super(PayrollSheet, sheet).write({'name': number})
        for sheet, approval in zip(sheets, approvals):
            if approval:
                super(PayrollSheet, sheet).write(approval)
        return sheets

    def write(self, vals):
        # Approving is for the accounting advisor; an approved sheet is changed only after it is set back to draft.
        if ('state' in vals or 'approved_by' in vals) and not is_manager(self.env):
            raise AccessError(self.env._("Only an accounting advisor can approve a payroll sheet or set it back to draft."))
        if set(vals) - {'state', 'approved_by'} and self.filtered(lambda sheet: sheet.state == 'approved'):
            raise UserError(self.env._("An approved payroll sheet cannot be changed: set it back to draft first."))
        return super().write(vals)

    def action_approve(self):
        self.write({'state': 'approved', 'approved_by': self.env.user.id})

    def action_draft(self):
        self.write({'state': 'draft', 'approved_by': False})


class PayrollSheetLine(models.Model):
    _name = 'l10n_vn_tt99.payroll_sheet_line'
    _description = 'Payroll Sheet Line'
    _order = 'sheet_id, employee_id'
    _check_company_auto = True

    sheet_id = fields.Many2one('l10n_vn_tt99.payroll_sheet', string='Payroll sheet', required=True, ondelete='cascade')
    company_id = fields.Many2one(related='sheet_id.company_id', store=True, index=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, ondelete='restrict', check_company=True)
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

    def _check_sheet_is_open(self, sheets):
        if sheets.filtered(lambda sheet: sheet.state == 'approved'):
            raise UserError(self.env._("An approved payroll sheet cannot be changed: set it back to draft first."))

    @api.model_create_multi
    def create(self, vals_list):
        self._check_sheet_is_open(self.env['l10n_vn_tt99.payroll_sheet'].browse(
            [vals['sheet_id'] for vals in vals_list if vals.get('sheet_id')]))
        return super().create(vals_list)

    def write(self, vals):
        self._check_sheet_is_open(self.sheet_id)
        if 'sheet_id' in vals:
            self._check_sheet_is_open(self.env['l10n_vn_tt99.payroll_sheet'].browse(vals['sheet_id']))
        return super().write(vals)

    def unlink(self):
        self._check_sheet_is_open(self.sheet_id)
        return super().unlink()
