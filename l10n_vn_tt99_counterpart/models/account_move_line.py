# -*- coding: utf-8 -*-
from odoo import fields, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    # Field tien ich (set boi account.move._generate_counterpart_pairs) - phuc vu
    # So Nhat ky chung (S03a) va hien thi tren form chung tu.
    counterpart_account_id = fields.Many2one(
        'account.account', string='TK đối ứng chính',
        store=True, index=True, readonly=True)
    counterpart_codes = fields.Char(
        string='Các TK đối ứng', store=True, readonly=True,
        help='Tất cả TK đối ứng của dòng, nối bằng ";" theo thứ tự')

    def _update_counterpart_fields(self):
        """Set counterpart_account_id (cap lon nhat) + counterpart_codes tu pairs."""
        if not self:
            return
        Pair = self.env['l10n_vn_tt99.counterpart.pair'].sudo()
        pairs = Pair.search([
            '|', ('debit_line_id', 'in', self.ids),
            ('credit_line_id', 'in', self.ids),
        ])
        by_line = {}
        for p in pairs:
            if p.debit_line_id:
                by_line.setdefault(p.debit_line_id.id, []).append(
                    (p.credit_account_id, p.amount))
            if p.credit_line_id:
                by_line.setdefault(p.credit_line_id.id, []).append(
                    (p.debit_account_id, p.amount))
        for line in self:
            entries = by_line.get(line.id)
            if not entries:
                line.counterpart_account_id = False
                line.counterpart_codes = False
                continue
            primary = max(entries, key=lambda e: e[1])[0]
            codes = sorted({acc.code for acc, _amt in entries if acc.code})
            line.counterpart_account_id = primary.id
            line.counterpart_codes = ';'.join(codes)
