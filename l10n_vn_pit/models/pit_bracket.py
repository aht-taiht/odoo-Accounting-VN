# -*- coding: utf-8 -*-
from odoo import api, fields, models

class PITBracket(models.Model):
    _name = 'l10n_vn.pit.bracket'
    _description = 'Vietnam PIT Progressive Tax Brackets'
    _order = 'threshold_from'

    name = fields.Char('Tên bậc thuế', required=True)
    threshold_from = fields.Float('Từ (VND)', required=True)
    threshold_to = fields.Float('Đến (VND)')
    is_last_bracket = fields.Boolean(
        'Là bậc cuối',
        help='Đánh dấu bậc thuế cao nhất (không có giới hạn trên)',
    )
    rate = fields.Float('Thuế suất (%)', required=True)
    effective_date = fields.Date('Ngày hiệu lực', required=True)
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        index=True,
        help="Để trống: biểu thuế dùng chung cho mọi công ty.",
    )
    active = fields.Boolean(default=True)

    # Luật 109/2025/QH15 Đ21: người không cư trú chịu 20% trên thu nhập từ tiền lương, không giảm trừ.
    NON_RESIDENT_RATE = 0.20

    _sql_constraints = [
        ('unique_bracket_range', 'unique(threshold_from, company_id, effective_date)', 'Điểm bắt đầu bậc thuế phải là duy nhất cho mỗi công ty và ngày hiệu lực!'),
    ]

    def init(self):
        super().init()
        # Bản ghi dùng chung không có công ty, mà NULL khác nhau trong ràng buộc unique
        # ở trên, nên cần thêm index một phần cho company_id IS NULL.
        self.env.cr.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS l10n_vn_pit_bracket_unique_shared_bracket "
            "ON l10n_vn_pit_bracket (threshold_from, effective_date) WHERE company_id IS NULL")

    @api.model
    def _l10n_vn_require_date(self, on_date):
        if not on_date:
            raise ValueError("on_date is required: the PIT table and deductions depend on the period's date")

    @api.model
    def _get_brackets(self, company, on_date):
        """Biểu thuế có ngày hiệu lực gần nhất ≤ `on_date`; biểu riêng của công ty ưu tiên hơn biểu dùng chung."""
        for company_domain in ([('company_id', '=', company.id)], [('company_id', '=', False)]):
            brackets = self.sudo().search(
                [('active', '=', True), ('effective_date', '<=', on_date), *company_domain])
            if brackets:
                latest = max(brackets.mapped('effective_date'))
                return brackets.filtered(lambda b: b.effective_date == latest).sorted('threshold_from')
        return self.browse()

    @api.model
    def compute_pit(self, taxable_income, company=None, on_date=None):
        """Thuế TNCN lũy tiến từng phần trên thu nhập tính thuế tháng, theo biểu hiệu lực ngày `on_date`."""
        self._l10n_vn_require_date(on_date)
        company = company or self.env.company
        tax = 0.0
        remaining = taxable_income
        for bracket in self._get_brackets(company, on_date):
            if remaining <= 0:
                break
            if bracket.is_last_bracket or not bracket.threshold_to:
                bracket_income = remaining
            else:
                bracket_income = min(remaining, bracket.threshold_to - bracket.threshold_from)
            tax += bracket_income * bracket.rate / 100
            remaining -= bracket_income
        return tax

    @api.model
    def compute_taxable_income(self, gross_income, insurance, dependents_count=0, company=None, on_date=None):
        """Thu nhập tính thuế = tổng thu nhập − bảo hiểm bắt buộc − giảm trừ gia cảnh hiệu lực ngày `on_date`."""
        self._l10n_vn_require_date(on_date)
        company = company or self.env.company
        self_amount, dependent_amount = self.env['l10n_vn_pit.deduction']._get_deductions(company, on_date)
        taxable = gross_income - insurance - self_amount - dependents_count * dependent_amount
        return max(0.0, taxable)

    @api.model
    def compute_pit_from_gross(self, gross_income, insurance=0, dependents_count=0, company=None, on_date=None):
        taxable = self.compute_taxable_income(gross_income, insurance, dependents_count, company, on_date)
        return self.compute_pit(taxable, company, on_date)

    @api.model
    def compute_pit_for_employee(self, employee, gross_income, insurance=0, on_date=None):
        """Thuế TNCN theo phương pháp của nhân viên: lũy tiến, tỷ lệ cố định, không cư trú (20%) hoặc miễn."""
        if not employee:
            return self.compute_pit_from_gross(gross_income, insurance, 0, on_date=on_date)
        company = employee.company_id or self.env.company
        method = employee.pit_calculation_method
        if method == 'exempt':
            return 0.0
        if method == 'non_resident':
            return gross_income * self.NON_RESIDENT_RATE
        dependents = employee.pit_dependents_count
        if method == 'fixed' and employee.pit_fixed_rate:
            taxable = self.compute_taxable_income(gross_income, insurance, dependents, company, on_date)
            return taxable * employee.pit_fixed_rate / 100
        return self.compute_pit_from_gross(gross_income, insurance, dependents, company, on_date)
