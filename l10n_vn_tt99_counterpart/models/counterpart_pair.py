# -*- coding: utf-8 -*-
from odoo import fields, models


class L10nVnTT99CounterpartPair(models.Model):
    """Cap doi ung phan ra tu mot but toan: (TK No, TK Co, so tien).

    Nguon su that duy nhat cho So Cai / So chi tiet TK. Mot ban ghi the hien quan
    he song phuong -> ca hai so (ben No va ben Co) doc cung mot dong, khong trung.
    """

    _name = 'l10n_vn_tt99.counterpart.pair'
    _description = 'TT99 Counterpart Pair'
    _order = 'date, move_id, id'

    move_id = fields.Many2one(
        'account.move', required=True, ondelete='cascade', index=True, string='Bút toán')
    date = fields.Date(related='move_id.date', store=True, index=True, string='Ngày')
    company_id = fields.Many2one(
        'res.company', related='move_id.company_id', store=True, index=True, string='Công ty')
    debit_account_id = fields.Many2one(
        'account.account', required=True, index=True, string='Tài khoản Nợ')
    credit_account_id = fields.Many2one(
        'account.account', required=True, index=True, string='Tài khoản Có')
    debit_account_code = fields.Char(related='debit_account_id.code', string='TK Nợ')
    credit_account_code = fields.Char(related='credit_account_id.code', string='TK Có')
    debit_line_id = fields.Many2one('account.move.line', ondelete='cascade')
    credit_line_id = fields.Many2one('account.move.line', ondelete='cascade')
    amount = fields.Monetary(string='Số tiền')
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')
