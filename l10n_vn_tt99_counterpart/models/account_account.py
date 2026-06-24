# -*- coding: utf-8 -*-
from odoo import fields, models


class AccountAccount(models.Model):
    _inherit = 'account.account'

    counterpart_tag_id = fields.Many2one(
        'l10n_vn_tt99.account.tag',
        string='Nhom doi ung (TT99)',
        index=True,
        help='Nhom tai khoan dung de xac dinh tai khoan doi ung khi len so.')
