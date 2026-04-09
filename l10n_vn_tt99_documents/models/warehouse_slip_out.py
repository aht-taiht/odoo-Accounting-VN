from odoo import models, fields


class WarehouseSlipOut(models.Model):
    _inherit = 'stock.picking'

    tt99_slip_number = fields.Char('So phieu xuat', index=True, copy=False)
    tt99_slip_date = fields.Date('Ngay phieu')
    tt99_slip_reason = fields.Text('Noi dung')
    tt99_slip_prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    tt99_slip_approver = fields.Many2one('res.users', string='Nguoi duyet')
