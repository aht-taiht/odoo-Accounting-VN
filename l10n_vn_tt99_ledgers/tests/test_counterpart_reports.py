# -*- coding: utf-8 -*-
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestCounterpartReports(TransactionCase):
    """Tang bao cao doc tai khoan doi ung: S03a (cot), S03b So Cai, S38 chi tiet."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        A = cls.env['account.account']
        cls.cash = A.create({
            'name': 'Tien mat', 'code': '1111', 'account_type': 'asset_cash',
            'company_ids': [cls.company.id]})
        cls.rev = A.create({
            'name': 'Doanh thu', 'code': '5111', 'account_type': 'income',
            'company_ids': [cls.company.id]})
        cls.tax = A.create({
            'name': 'Thue', 'code': '33311', 'account_type': 'liability_current',
            'company_ids': [cls.company.id]})
        cls.exp = A.create({
            'name': 'Chi phi', 'code': '6421', 'account_type': 'expense',
            'company_ids': [cls.company.id]})
        cls.ap = A.create({
            'name': 'Phai tra NCC', 'code': '3311', 'account_type': 'liability_payable',
            'company_ids': [cls.company.id]})
        cls.inv = A.create({
            'name': 'Hang hoa', 'code': '1561', 'account_type': 'asset_current',
            'company_ids': [cls.company.id]})
        cls.ar = A.create({
            'name': 'Phai thu KH', 'code': '1311', 'account_type': 'asset_receivable',
            'company_ids': [cls.company.id]})
        # gan nhom doi ung (seed tags cua module counterpart) cho cac TK
        ref = cls.env.ref
        cls.cash.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_cash')
        cls.rev.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_revenue')
        cls.tax.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_tax')
        cls.exp.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_expense')
        cls.ap.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_ap')
        cls.inv.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_inventory')
        cls.ar.counterpart_tag_id = ref('l10n_vn_tt99_counterpart.tag_ar')
        cls.journal = cls.env['account.journal'].search([
            ('type', '=', 'general'), ('company_id', '=', cls.company.id)], limit=1)
        if not cls.journal:
            cls.journal = cls.env['account.journal'].create({
                'name': 'Misc', 'code': 'CPTR', 'type': 'general',
                'company_id': cls.company.id})
        cls.options = {
            'date': {'date_from': '2026-01-01', 'date_to': '2026-12-31'},
            'company_ids': [cls.company.id],
        }

    def _post(self, lines):
        move = self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.journal.id, 'date': '2026-03-10',
            'line_ids': [(0, 0, {
                'account_id': a.id, 'name': n, 'debit': d, 'credit': c,
            }) for (a, n, d, c) in lines],
        })
        move.action_post()
        return move

    @staticmethod
    def _gen(handler, report, options):
        return handler._dynamic_lines_generator(report, options, {})

    def test_s03a_emits_counterpart_column(self):
        move = self._post([(self.cash, 'thu', 100, 0), (self.rev, 'dt', 0, 100)])
        handler = self.env['l10n_vn_tt99.s03a_general_journal.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        cash_line = move.line_ids.filtered(lambda l: l.account_id == self.cash)
        line = next(l for (_i, l) in lines
                    if l['id'] == f'aml~account.move.line~{cash_line.id}')
        # cot S03a: [date, voucher, counterpart, debit, credit]
        self.assertEqual(line['columns'][2]['name'], '5111')

    def _parse_ledger(self, lines, cp_idx):
        """Gom movement theo TK section. cp_idx = vi tri cot TK doi ung."""
        movements, current = {}, None
        for (_i, l) in lines:
            lid = l['id']
            if lid.startswith('account~account.account~'):
                current = int(lid.rsplit('~', 1)[1])
                movements.setdefault(current, [])
            elif lid.startswith('pair~') and current is not None:
                cols = l['columns']
                movements[current].append((
                    cols[cp_idx]['name'],          # counterpart code
                    cols[cp_idx + 1]['name'],      # debit
                    cols[cp_idx + 2]['name'],      # credit
                ))
        return movements

    def test_s03b_general_ledger_rows(self):
        self._post([(self.cash, 'thu', 110, 0),
                    (self.rev, 'dt', 0, 100), (self.tax, 'thue', 0, 10)])
        handler = self.env['l10n_vn_tt99.s03b_general_ledger.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        # cot S03b: [date, voucher, counterpart, debit, credit, balance] -> cp_idx=2
        movements = self._parse_ledger(lines, cp_idx=2)
        triples = {(r[0], r[1], r[2]) for r in movements.get(self.cash.id, [])}
        self.assertIn(('5111', 100, 0), triples)
        self.assertIn(('33311', 10, 0), triples)

    def test_s38_account_detail_has_counterpart(self):
        self._post([(self.cash, 'thu', 100, 0), (self.rev, 'dt', 0, 100)])
        handler = self.env['l10n_vn_tt99.s38_account_detail.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        self.assertTrue(lines)
        names = [c['name'] for (_i, l) in lines for c in l.get('columns', [])]
        self.assertIn('5111', names)

    # Cot so dac thu: [date, voucher, money, REV, AR, AP, EXP, TAX, OTHER]
    def test_s03a1_cash_receipts_columns(self):
        """Thu tien ban hang co thue: No tien 110, Co Doanh thu 100 + Thue 10."""
        self._post([(self.cash, 'thu', 110, 0),
                    (self.rev, 'dt', 0, 100), (self.tax, 'thue', 0, 10)])
        handler = self.env['l10n_vn_tt99.s03a1_cash_receipts.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        row = next(l for (_i, l) in lines if l['id'].startswith('move~'))
        cols = row['columns']
        self.assertEqual(cols[2]['name'], 110)   # Ghi No tien
        self.assertEqual(cols[3]['name'], 100)   # cot Doanh thu (REV)
        self.assertEqual(cols[7]['name'], 10)    # cot Thue (TAX)

    def test_s03a2_cash_disbursements_columns(self):
        """Chi tien tra chi phi: Co tien 50, Ghi No Chi phi 50."""
        self._post([(self.exp, 'cp', 50, 0), (self.cash, 'chi', 0, 50)])
        handler = self.env['l10n_vn_tt99.s03a2_cash_disbursements.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        row = next(l for (_i, l) in lines if l['id'].startswith('move~'))
        cols = row['columns']
        self.assertEqual(cols[2]['name'], 50)    # Ghi Co tien
        self.assertEqual(cols[6]['name'], 50)    # cot Chi phi (EXP)

    def test_s03a3_purchases_columns(self):
        """Mua hang chiu: Ghi Co Phai tra 100, Ghi No Hang ton 100.

        Cot S03a3: [date, voucher, money, INV, EXP, TAX, OTHER]
        """
        self._post([(self.inv, 'mua', 100, 0), (self.ap, 'pt', 0, 100)])
        handler = self.env['l10n_vn_tt99.s03a3_purchases.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        row = next(l for (_i, l) in lines if l['id'].startswith('move~'))
        cols = row['columns']
        self.assertEqual(cols[2]['name'], 100)   # Ghi Co 331 (Phai tra)
        self.assertEqual(cols[3]['name'], 100)   # cot Hang ton (INV)

    def test_s03a4_sales_columns(self):
        """Ban chiu co thue: Ghi No Phai thu 110, Ghi Co Doanh thu 100 + Thue 10.

        Cot S03a4: [date, voucher, money, REV, TAX, OTHER]
        """
        self._post([(self.ar, 'ban', 110, 0),
                    (self.rev, 'dt', 0, 100), (self.tax, 'thue', 0, 10)])
        handler = self.env['l10n_vn_tt99.s03a4_sales.handler']
        lines = self._gen(handler, self.env['account.report'].browse(), self.options)
        row = next(l for (_i, l) in lines if l['id'].startswith('move~'))
        cols = row['columns']
        self.assertEqual(cols[2]['name'], 110)   # Ghi No 131 (Phai thu)
        self.assertEqual(cols[3]['name'], 100)   # cot Doanh thu (REV)
        self.assertEqual(cols[4]['name'], 10)    # cot Thue (TAX)
