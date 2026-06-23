# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class PITBracket(models.Model):
    _name = 'l10n_vn.pit.bracket'
    _description = _('Vietnam PIT Progressive Tax Brackets')
    _order = 'threshold_from'

    name = fields.Char(_('Ten bac thue'), required=True)
    threshold_from = fields.Float(_('Tu (VND)'), required=True)
    threshold_to = fields.Float(_('Den (VND)'))
    is_last_bracket = fields.Boolean(
        _('La bac cuoi'),
        help=_('Danh dau bac thue cao nhat (khong co gioi han tren)'),
    )
    rate = fields.Float(_('Ty le thue (%)'), required=True)
    effective_date = fields.Date(_('Ngay co hieu luc'), required=True)
    company_id = fields.Many2one(
        'res.company',
        string=_('Cong ty'),
        default=lambda self: self.env.company,
        store=True,
        index=True,
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('unique_bracket_range',
         'unique(threshold_from, company_id)',
         _('Diem bat dau bac thue phai la duy nhat cho moi cong ty!')),
    ]

    @api.model
    def compute_pit(self, taxable_income, company=None):
        """Compute PIT for given taxable income using progressive brackets.

        :param taxable_income: Monthly taxable income after deductions
        :param company: Company to get brackets for (defaults to current company)
        :return: PIT amount
        """
        if not company:
            company = self.env.company

        brackets = self.search([
            ('company_id', '=', company.id),
            ('active', '=', True),
        ], order='threshold_from')

        if not brackets:
            return 0.0

        tax = 0.0
        remaining = taxable_income

        for bracket in brackets:
            if remaining <= 0:
                break
            # For last bracket (no upper limit), use remaining
            if bracket.is_last_bracket:
                bracket_income = remaining
            else:
                bracket_max = bracket.threshold_to if bracket.threshold_to else remaining
                bracket_income = min(remaining, bracket_max - bracket.threshold_from)
            tax += bracket_income * bracket.rate / 100
            remaining -= bracket_income

        return tax

    @api.model
    def compute_taxable_income(self, gross_income, insurance, dependents_count=0):
        """Compute taxable income after deductions.

        Deduction amounts are configurable via System Parameters:
        - l10n_vn_pit.self_deduction (default: 15,500,000)
        - l10n_vn_pit.dependent_deduction (default: 6,200,000)

        :param gross_income: Gross salary
        :param insurance: Total insurance deductions (BHXH + BHYT + BHTN)
        :param dependents_count: Number of dependents
        :return: Taxable income
        """
        # PIT deduction amounts - configurable via system parameters
        self_deduction = float(
            self.env['ir.config_parameter'].sudo().get_param(
                'l10n_vn_pit.self_deduction', 15_500_000
            )
        )
        dependent_deduction = float(
            self.env['ir.config_parameter'].sudo().get_param(
                'l10n_vn_pit.dependent_deduction', 6_200_000
            )
        )

        taxable = gross_income - insurance - self_deduction - (dependents_count * dependent_deduction)
        return max(0, taxable)

    @api.model
    def compute_pit_from_gross(self, gross_income, insurance=0, dependents_count=0):
        """Compute PIT directly from gross income.

        :param gross_income: Gross salary
        :param insurance: Total insurance deductions
        :param dependents_count: Number of dependents
        :return: PIT amount
        """
        taxable = self.compute_taxable_income(gross_income, insurance, dependents_count)
        return self.compute_pit(taxable)

    @api.model
    def compute_pit_for_employee(self, employee, gross_income, insurance=0):
        """Compute PIT based on employee's configured calculation method.

        Supports three methods:
        - progressive: Standard 5-bracket progressive system
        - fixed: Fixed percentage of taxable income
        - exempt: No PIT (0)

        :param employee: hr.employee or hr.contract record
        :param gross_income: Gross salary
        :param insurance: Total insurance deductions
        :return: PIT amount
        """
        if not employee:
            # Default to progressive if no employee specified
            taxable = self.compute_taxable_income(gross_income, insurance, 0)
            return self.compute_pit(taxable)

        method = employee.pit_calculation_method
        fixed_rate = employee.pit_fixed_rate
        dependents = employee.pit_dependents_count

        if method == 'exempt':
            return 0.0

        if method == 'fixed' and fixed_rate:
            taxable = self.compute_taxable_income(gross_income, insurance, dependents)
            return taxable * fixed_rate / 100

        # Default: progressive brackets
        taxable = self.compute_taxable_income(gross_income, insurance, dependents)
        return self.compute_pit(taxable)
