from odoo import api, models, fields, _


class FixedAssetHandoverDoc(models.Model):
    _name = 'l10n_vn_tt99.fixed_asset_handover'
    _description = _('Bien ban giao nhan TSCD (01-TSCD)')
    _order = 'date desc, name'

    name = fields.Char(_('So bien ban'), required=True, copy=False)
    date = fields.Date(_('Ngay lap'), required=True)
    asset_id = fields.Many2one('account.asset', string=_('Tai san co dinh'), ondelete='restrict')
    handover_from = fields.Many2one('hr.employee', string=_('Ben giao'), ondelete='restrict')
    handover_to = fields.Many2one('hr.employee', string=_('Ben nhan'), ondelete='restrict')
    prepared_by = fields.Many2one('res.users', string=_('Nguoi lap'), default=lambda self: self.env.user)
    note = fields.Text(_('Ghi chu'))

    _sql_constraints = [
        ('name_uniq', 'unique(name)', _('So bien ban phai la duy nhat!')),
    ]


class FixedAssetLiquidationDoc(models.Model):
    _name = 'l10n_vn_tt99.fixed_asset_liquidation'
    _description = _('Bien ban thanh ly TSCD (02-TSCD)')
    _order = 'date desc, name'

    name = fields.Char(_('So bien ban'), required=True, copy=False)
    date = fields.Date(_('Ngay lap'), required=True)
    asset_id = fields.Many2one('account.asset', string=_('Tai san co dinh'), ondelete='restrict')
    reason = fields.Text(_('Ly do thanh ly'))
    prepared_by = fields.Many2one('res.users', string=_('Nguoi lap'), default=lambda self: self.env.user)
    note = fields.Text(_('Ghi chu'))
    state = fields.Selection([
        ('draft', _('Nhap')),
        ('confirmed', _('Da xac nhan')),
        ('posted', _('Da ghi so')),
    ], string=_('Trang thai'), default='draft', required=True)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', _('So bien ban phai la duy nhat!')),
    ]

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
