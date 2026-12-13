from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


LICENSE_FEE_ABOLISHED_FROM = 2026

class LicenseFee(models.Model):
    _name = 'l10n_vn_tax_compliance.license_fee'
    _description = 'Annual Business License Fee'

    name = fields.Char('Ten phi', required=True)
    year = fields.Integer('Nam', required=True)
    amount = fields.Float('So tien (VND)', required=True, digits=(10, 2))
    company_id = fields.Many2one('res.company', string='Cong ty', required=True, default=lambda self: self.env.company)
    due_date = fields.Date('Han thanh toan')
    state = fields.Selection([
        ('draft', 'Nhap'),
        ('paid', 'Da thanh toan'),
    ], default='draft')

    def action_mark_paid(self):
        """Mark the license fee as paid."""
        self.ensure_one()
        if self.state != 'draft':
            return
        self.state = 'paid'

    @api.constrains('year')
    def _check_year_not_abolished(self):
        """Lệ phí môn bài bãi bỏ từ 01/01/2026 (NQ 198/2025/QH15 Đ10): only earlier years can be recorded."""
        for fee in self:
            if fee.year >= LICENSE_FEE_ABOLISHED_FROM:
                raise ValidationError(_("Lệ phí môn bài đã bãi bỏ từ năm %(year)s.", year=LICENSE_FEE_ABOLISHED_FROM))
