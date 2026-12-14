from odoo import api, fields, models

class PITDeduction(models.Model):
    """Giảm trừ gia cảnh theo ngày hiệu lực (NQ 954/2020/UBTVQH14, NQ 110/2025/UBTVQH15)."""
    _name = 'l10n_vn_pit.deduction'
    _description = 'Vietnam PIT family deduction'
    _order = 'effective_date desc'

    effective_date = fields.Date('Ngày hiệu lực', required=True)
    self_amount = fields.Monetary('Giảm trừ bản thân (VND/tháng)', required=True, currency_field='currency_id')
    dependent_amount = fields.Monetary('Giảm trừ mỗi người phụ thuộc (VND/tháng)', required=True,
                                       currency_field='currency_id')
    company_id = fields.Many2one('res.company', 'Công ty', help="Để trống: áp dụng cho mọi công ty.")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.ref('base.VND'))

    _sql_constraints = [
        ('unique_date', 'unique(effective_date, company_id)', 'Mỗi ngày hiệu lực chỉ có một mức giảm trừ cho mỗi công ty.'),
    ]

    def init(self):
        super().init()
        # Bản ghi dùng chung không có công ty, mà NULL khác nhau trong ràng buộc unique
        # ở trên, nên cần thêm index một phần cho company_id IS NULL.
        self.env.cr.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS l10n_vn_pit_deduction_unique_shared_date "
            "ON l10n_vn_pit_deduction (effective_date) WHERE company_id IS NULL")

    @api.model
    def _get_deductions(self, company, on_date):
        """(bản thân, mỗi người phụ thuộc) đang hiệu lực ngày `on_date`; mức riêng của công ty được ưu tiên."""
        for company_domain in ([('company_id', '=', company.id)], [('company_id', '=', False)]):
            deduction = self.sudo().search(
                [('effective_date', '<=', on_date), *company_domain], order='effective_date desc', limit=1)
            if deduction:
                return deduction.self_amount, deduction.dependent_amount
        return 0.0, 0.0
