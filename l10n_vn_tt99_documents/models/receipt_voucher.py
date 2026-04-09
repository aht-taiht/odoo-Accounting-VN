from odoo import models, fields


class AccountPayment(models.Model):
    _inherit = 'account.payment'
    tt99_voucher_number = fields.Char('So chung tu TT99', index=True, copy=False)
    tt99_voucher_date = fields.Date('Ngay chung tu')
    tt99_voucher_reason = fields.Text('Noi dung', default='Thu tien')
    tt99_voucher_prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    tt99_voucher_approver = fields.Many2one('res.users', string='Nguoi duyet')
    tt99_voucher_attached = fields.Char('Kem theo')
