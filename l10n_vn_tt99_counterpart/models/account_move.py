# -*- coding: utf-8 -*-
from odoo import api, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _post(self, soft=True):
        posted = super()._post(soft=soft)
        posted._generate_counterpart_pairs()
        return posted

    def button_draft(self):
        # A move back in draft (or cancelled) is out of the books: drop its pairs; posting again recreates them.
        res = super().button_draft()
        self._remove_counterpart_pairs()
        return res

    def button_cancel(self):
        res = super().button_cancel()
        self._remove_counterpart_pairs()
        return res

    def _remove_counterpart_pairs(self):
        self.env['l10n_vn_tt99.counterpart.pair'].sudo().search([('move_id', 'in', self.ids)]).unlink()
        self.line_ids._update_counterpart_fields()

    @api.model
    def _recompute_counterpart_pairs(self, domain=None, batch_size=2000):
        """Tinh lai cap doi ung cho cac but toan thoa domain (backfill / on-demand).

        Mac dinh: moi but toan posted. Tra ve so but toan da xu ly.
        """
        domain = list(domain or [('state', '=', 'posted')])
        moves = self.search(domain)
        for index in range(0, len(moves), batch_size):
            moves[index:index + batch_size]._generate_counterpart_pairs()
        return len(moves)

    def _generate_counterpart_pairs(self):
        """Phan ra but toan thanh cac cap doi ung (TK No, TK Co, so tien).

        Thuat toan hybrid 2 pha:
          - Pha 1: ghep cap theo l10n_vn_tt99.counterpart.rule (uu tien ngu nghia).
          - Pha 2: waterfall phan du theo ma TK (dam bao phan bo het, xac dinh).
        Idempotent: xoa pairs cu cua move truoc khi tao lai.
        """
        Pair = self.env['l10n_vn_tt99.counterpart.pair'].sudo()
        Pair.search([('move_id', 'in', self.ids)]).unlink()
        all_vals = []
        for move in self:
            all_vals += move._compute_counterpart_pairs_vals()
        if all_vals:
            Pair.create(all_vals)
        self.line_ids._update_counterpart_fields()

    def _compute_counterpart_pairs_vals(self):
        """Tra ve list vals cap doi ung cho mot but toan."""
        self.ensure_one()
        curr = self.company_id.currency_id
        debits = [{'line': l, 'rem': l.debit} for l in self.line_ids if l.debit > 0]
        credits = [{'line': l, 'rem': l.credit} for l in self.line_ids if l.credit > 0]
        if not debits or not credits:
            return []
        vals = []

        def emit(d, c, amt):
            vals.append({
                'move_id': self.id,
                'debit_account_id': d['line'].account_id.id,
                'credit_account_id': c['line'].account_id.id,
                'debit_line_id': d['line'].id,
                'credit_line_id': c['line'].id,
                'amount': amt,
            })
            d['rem'] -= amt
            c['rem'] -= amt

        # Pha 1: ghep theo rule (theo sequence). sudo: cặp đối ứng là phần phụ của việc ghi sổ — người chỉ có quyền
        # Invoicing vẫn ghi sổ hoá đơn được mà không cần quyền đọc cấu hình; domain đã lọc đúng công ty của bút toán.
        rules = self.env['l10n_vn_tt99.counterpart.rule'].sudo().search([
            '|', ('company_id', '=', False),
            ('company_id', '=', self.company_id.id),
        ], order='sequence, id')
        for rule in rules:
            src, cp = rule.source_tag_id, rule.counterpart_tag_id
            for d in debits:
                dt = d['line'].account_id.counterpart_tag_id
                for c in credits:
                    if curr.is_zero(d['rem']):
                        break
                    if curr.is_zero(c['rem']):
                        continue
                    ct = c['line'].account_id.counterpart_tag_id
                    if (dt == src and ct == cp) or (dt == cp and ct == src):
                        emit(d, c, min(d['rem'], c['rem']))

        # Pha 2: waterfall phan du theo ma TK
        rem_d = sorted((d for d in debits if not curr.is_zero(d['rem'])),
                       key=lambda d: d['line'].account_id.code or '')
        rem_c = sorted((c for c in credits if not curr.is_zero(c['rem'])),
                       key=lambda c: c['line'].account_id.code or '')
        i = j = 0
        while i < len(rem_d) and j < len(rem_c):
            d, c = rem_d[i], rem_c[j]
            emit(d, c, min(d['rem'], c['rem']))
            if curr.is_zero(d['rem']):
                i += 1
            if curr.is_zero(c['rem']):
                j += 1
        return vals
