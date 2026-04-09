from odoo import models, fields


class FixedAssetHandoverDoc(models.Model):
    _name = 'l10n_vn_tt99.fixed_asset_handover'
    _description = 'Bien ban giao nhan TSCD (01-TSCD)'

    name = fields.Char('So bien ban', required=True)
    date = fields.Date('Ngay lap', required=True)
    asset_id = fields.Many2one('account.asset', string='Tai san co dinh')
    handover_from = fields.Many2one('res.partner', string='Ben giao')
    handover_to = fields.Many2one('res.partner', string='Ben nhan')
    prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    note = fields.Text('Ghi chu')


class FixedAssetLiquidationDoc(models.Model):
    _name = 'l10n_vn_tt99.fixed_asset_liquidation'
    _description = 'Bien ban thanh ly TSCD (02-TSCD)'

    name = fields.Char('So bien ban', required=True)
    date = fields.Date('Ngay lap', required=True)
    asset_id = fields.Many2one('account.asset', string='Tai san co dinh')
    reason = fields.Text('Ly do thanh ly')
    prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    note = fields.Text('Ghi chu')
