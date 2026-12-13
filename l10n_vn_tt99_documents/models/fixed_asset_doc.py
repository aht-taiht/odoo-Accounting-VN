from odoo import api, models, fields, _


class FixedAssetHandoverDoc(models.Model):
    _name = 'l10n_vn_tt99.fixed_asset_handover'
    _description = 'Bien ban giao nhan TSCD (01-TSCD)'
    _order = 'date desc, name'

    name = fields.Char('So bien ban', required=True, copy=False)
    date = fields.Date('Ngay lap', required=True)
    asset_id = fields.Many2one('account.asset', string='Tai san co dinh', ondelete='restrict')
    company_id = fields.Many2one('res.company', 'Công ty', required=True, index=True,
                                 default=lambda self: self.env.company)
    handover_from = fields.Many2one('hr.employee', string='Ben giao', ondelete='restrict')
    handover_to = fields.Many2one('hr.employee', string='Ben nhan', ondelete='restrict')
    prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    note = fields.Text('Ghi chu')

    _name_uniq = models.Constraint('unique(company_id, name)', 'Số biên bản phải là duy nhất trong mỗi công ty!')


class FixedAssetLiquidationDoc(models.Model):
    _name = 'l10n_vn_tt99.fixed_asset_liquidation'
    _description = 'Bien ban thanh ly TSCD (02-TSCD)'
    _order = 'date desc, name'

    name = fields.Char('So bien ban', required=True, copy=False)
    date = fields.Date('Ngay lap', required=True)
    asset_id = fields.Many2one('account.asset', string='Tai san co dinh', ondelete='restrict')
    company_id = fields.Many2one('res.company', 'Công ty', required=True, index=True,
                                 default=lambda self: self.env.company)
    reason = fields.Text('Ly do thanh ly')
    prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    note = fields.Text('Ghi chu')
    state = fields.Selection([
        ('draft', 'Nhap'),
        ('confirmed', 'Da xac nhan'),
        ('posted', 'Da ghi so'),
    ], string='Trang thai', default='draft', required=True)

    _name_uniq = models.Constraint('unique(company_id, name)', 'Số biên bản phải là duy nhất trong mỗi công ty!')

    def action_confirm(self):
        """Confirm the liquidation document."""
        self.ensure_one()
        if self.state != 'draft':
            return
        self.write({'state': 'confirmed'})

    def action_post(self):
        """Post the liquidation document to create accounting entries."""
        self.ensure_one()
        if self.state != 'confirmed':
            return
        self.write({'state': 'posted'})

    @api.model_create_multi
    def create(self, vals_list):
        """Auto-assign liquidation number from sequence if not provided."""
        for vals in vals_list:
            if not vals.get('name'):
                try:
                    vals['name'] = self.env['ir.sequence'].next_by_code('l10n_vn_tt99.asset_liquidation')
                except Exception:
                    vals['name'] = f'TS-{fields.Date.today().strftime("%Y%m%d%H%M%S")}'
        return super().create(vals_list)
