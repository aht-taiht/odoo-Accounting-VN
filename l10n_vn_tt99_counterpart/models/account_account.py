# -*- coding: utf-8 -*-
from odoo import api, fields, models


class AccountAccount(models.Model):
    _inherit = 'account.account'

    counterpart_tag_id = fields.Many2one(
        'l10n_vn_tt99.account.tag',
        string='Nhom doi ung (TT99)',
        index=True,
        help='Nhom tai khoan dung de xac dinh tai khoan doi ung khi len so.')

    @api.model_create_multi
    def create(self, vals_list):
        """New accounts (a company's chart included) get the default counterpart group of their code."""
        accounts = super().create(vals_list)
        self.env['l10n_vn_tt99.account.tag']._l10n_vn_assign_default_groups(
            accounts.company_ids, accounts=accounts)
        return accounts

