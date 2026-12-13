# -*- coding: utf-8 -*-
from odoo import api, fields, models

# Vietnamese chart (TT99): account code prefix → counterpart group code. The longest matching prefix wins.
DEFAULT_GROUP_PREFIXES = {
    '111': 'CASH',
    '112': 'BANK', '113': 'BANK',
    '131': 'AR',
    '331': 'AP',
    '15': 'INV',
    '511': 'REV', '515': 'REV', '521': 'REV', '711': 'REV',
    '6': 'EXP', '811': 'EXP', '821': 'EXP',
    '133': 'TAX', '333': 'TAX',
    '4': 'EQ',
}


class L10nVnTT99AccountTag(models.Model):
    """Nhom tai khoan (phuc vu xac dinh tai khoan doi ung).

    Model rieng, quan he m2o voi account.account (moi TK dung 1 nhom) - tach
    khoi account.account.tag (m2m, dung chung voi thue/BCTC).
    """

    _name = 'l10n_vn_tt99.account.tag'
    _description = 'TT99 Account Group (counterpart)'
    _order = 'code, name'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(help='Ma ngan de seed/tham chieu (vd CASH, AR, REV)')
    company_id = fields.Many2one('res.company', help='Để trống: áp dụng cho mọi công ty')
    active = fields.Boolean(default=True)

    @api.model
    def _l10n_vn_default_group_code(self, account_code):
        """Group code for an account code by the longest matching prefix, or False."""
        prefixes = [p for p in DEFAULT_GROUP_PREFIXES if (account_code or '').startswith(p)]
        return DEFAULT_GROUP_PREFIXES[max(prefixes, key=len)] if prefixes else False

    @api.model
    def _l10n_vn_assign_default_groups(self, companies=None, accounts=None):
        """Give accounts without a counterpart group the default one for their code.

        Only companies on the Vietnamese chart. Groups chosen by hand are kept. Without `accounts`, every
        account of `companies` (default: all).
        """
        Account = self.env['account.account'].sudo()
        companies = companies if companies is not None else self.env['res.company'].search([])
        # The prefixes are the Vietnamese chart's: other charts number accounts differently (400000 = sales).
        for company in companies.filtered(lambda c: c.root_id.chart_template == 'vn'):
            todo = accounts.filtered(lambda a: company in a.company_ids) if accounts is not None else \
                Account.search(Account._check_company_domain(company))
            todo = todo.with_company(company).filtered(lambda a: not a.counterpart_tag_id)
            if not todo:
                continue
            groups = self.sudo().search([('company_id', 'in', [False, company.id])], order='company_id')
            by_code = {}
            for group in groups:
                by_code.setdefault(group.code, group)  # a company's own group wins over a shared one
            for account in todo:
                group = by_code.get(self._l10n_vn_default_group_code(account.code))
                if group:
                    account.counterpart_tag_id = group

