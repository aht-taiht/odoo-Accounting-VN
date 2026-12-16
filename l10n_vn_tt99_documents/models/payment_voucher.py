from odoo import api, fields, models

from .numbering import forbid_renumbering, forbid_supplied_number, next_document_number, without_forged_defaults


class AccountPaymentTT99(models.Model):
    _inherit = 'account.payment'

    tt99_voucher_number = fields.Char('TT99 voucher number', index=True, copy=False)
    tt99_voucher_date = fields.Date('Voucher date')
    tt99_voucher_reason = fields.Text('Reason', default=lambda self: self.env._('Payment'))
    tt99_voucher_prepared_by = fields.Many2one('res.users', string='Prepared by', default=lambda self: self.env.user)
    tt99_voucher_approver = fields.Many2one('res.users', string='Approver')
    tt99_voucher_attached = fields.Char('Attached documents')

    _tt99_voucher_number_uniq = models.Constraint(
        'unique(company_id, tt99_voucher_number)', 'The voucher number must be unique in each company.')

    @api.model_create_multi
    def create(self, vals_list):
        """Number the voucher from the series of its own type (receipt 01-TT / payment 02-TT) and company."""
        self = without_forged_defaults(self, 'tt99_voucher_number')
        forbid_supplied_number(self.env, vals_list, 'tt99_voucher_number')
        for vals in vals_list:
            if not vals.get('tt99_voucher_date'):
                vals['tt99_voucher_date'] = fields.Date.context_today(self)
        payments = super().create(vals_list)
        for payment in payments.filtered(lambda p: not p.tt99_voucher_number):
            code = 'l10n_vn_tt99.receipt_voucher' if payment.payment_type == 'inbound' else 'l10n_vn_tt99.payment_voucher'
            # the sequence numbers the voucher, whoever creates it: not a change made by the user
            payment.sudo().tt99_voucher_number = next_document_number(self.env, code, payment.company_id)
        return payments

    def write(self, vals):
        forbid_renumbering(self, vals, 'tt99_voucher_number')
        return super().write(vals)
