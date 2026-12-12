from odoo import api, fields, models, _


class LicenseFee(models.Model):
    _name = 'l10n_vn_tax_compliance.license_fee'
    _description = 'Annual Business License Fee'

    name = fields.Char('Ten phi', required=True)
    year = fields.Integer('Nam', required=True, default=lambda self: fields.Date.today().year)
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

    @api.model
    def _cron_create_annual_fees(self):
        """Auto-create license fees for all companies at year start."""
        current_year = fields.Date.today().year
        companies = self.env['res.company'].search([])
        for company in companies:
            existing = self.search([
                ('company_id', '=', company.id),
                ('year', '=', current_year),
            ])
            if not existing:
                self.create({
                    'name': _('Phi kinh doanh - %(company)s - %(year)s', company=company.name, year=current_year),
                    'year': current_year,
                    'amount': 3000000,  # Default 3M VND
                    'company_id': company.id,
                })
