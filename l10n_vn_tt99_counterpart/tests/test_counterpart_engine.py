# -*- coding: utf-8 -*-
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestCounterpartEngine(TransactionCase):
    """RED-first: hanh vi cua account.move._generate_counterpart_pairs."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company

        Tag = cls.env['l10n_vn_tt99.account.tag']
        cls.tag_cash = Tag.create({'name': 'Tien mat', 'code': 'CASH'})
        cls.tag_rev = Tag.create({'name': 'Doanh thu', 'code': 'REV'})
        cls.tag_tax = Tag.create({'name': 'Thue', 'code': 'TAX'})
        cls.tag_ar = Tag.create({'name': 'Phai thu', 'code': 'AR'})

        Account = cls.env['account.account']
        cls.acc_cash = Account.create({
            'name': 'Tien mat', 'code': '1111', 'account_type': 'asset_cash',
            'company_ids': [cls.company.id], 'counterpart_tag_id': cls.tag_cash.id})
        cls.acc_rev = Account.create({
            'name': 'Doanh thu', 'code': '5111', 'account_type': 'income',
            'company_ids': [cls.company.id], 'counterpart_tag_id': cls.tag_rev.id})
        cls.acc_tax = Account.create({
            'name': 'Thue GTGT dau ra', 'code': '33311',
            'account_type': 'liability_current',
            'company_ids': [cls.company.id], 'counterpart_tag_id': cls.tag_tax.id})
        cls.acc_ar = Account.create({
            'name': 'Phai thu KH', 'code': '1311', 'account_type': 'asset_receivable',
            'company_ids': [cls.company.id], 'counterpart_tag_id': cls.tag_ar.id})
        # TK khong gan nhom -> de test fallback waterfall
        cls.acc_exp = Account.create({
            'name': 'Chi phi', 'code': '6421', 'account_type': 'expense',
            'company_ids': [cls.company.id]})

        Rule = cls.env['l10n_vn_tt99.counterpart.rule']
        Rule.create({'source_tag_id': cls.tag_cash.id,
                     'counterpart_tag_id': cls.tag_rev.id, 'sequence': 10})
        Rule.create({'source_tag_id': cls.tag_cash.id,
                     'counterpart_tag_id': cls.tag_tax.id, 'sequence': 20})

        cls.journal = cls.env['account.journal'].search([
            ('type', '=', 'general'), ('company_id', '=', cls.company.id),
        ], limit=1)
        if not cls.journal:
            cls.journal = cls.env['account.journal'].create({
                'name': 'TT99 Counterpart Test', 'code': 'CPT99',
                'type': 'general', 'company_id': cls.company.id})

        cls.Pair = cls.env['l10n_vn_tt99.counterpart.pair']

    def _post_move(self, lines):
        """lines = [(account, label, debit, credit), ...]"""
        move = self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': self.journal.id,
            'date': '2026-01-15',
            'line_ids': [(0, 0, {
                'account_id': acc.id, 'name': label, 'debit': d, 'credit': c,
            }) for (acc, label, d, c) in lines],
        })
        move.action_post()
        return move

    def _pairs(self, move):
        return self.Pair.search([('move_id', '=', move.id)])

    def test_simple_one_to_one(self):
        """But toan 1-1 -> 1 cap (No, Co, so tien)."""
        move = self._post_move([
            (self.acc_cash, 'thu', 100, 0),
            (self.acc_rev, 'dt', 0, 100),
        ])
        pairs = self._pairs(move)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs.debit_account_id, self.acc_cash)
        self.assertEqual(pairs.credit_account_id, self.acc_rev)
        self.assertEqual(pairs.amount, 100)

    def test_one_debit_many_credits(self):
        """1-n: 1 dong No doi ung nhieu dong Co theo dung so tien tung Co."""
        move = self._post_move([
            (self.acc_cash, 'thu', 110, 0),
            (self.acc_rev, 'dt', 0, 100),
            (self.acc_tax, 'thue', 0, 10),
        ])
        pairs = self._pairs(move)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs.mapped('debit_account_id'), self.acc_cash)
        amt_by_credit = {p.credit_account_id.id: p.amount for p in pairs}
        self.assertEqual(amt_by_credit[self.acc_rev.id], 100)
        self.assertEqual(amt_by_credit[self.acc_tax.id], 10)

    def test_nm_rule_priority(self):
        """n-m: rule (sequence) quyet dinh ghep cap co y nghia.

        No 111=100, No 131=100 ; Co 511=150, Co 33311=50.
        Rule CASH->REV (seq10) -> 111 ghep tron voi 511 = 100, khong dinh toi 33311.
        """
        move = self._post_move([
            (self.acc_cash, 'tm', 100, 0),
            (self.acc_ar, 'pt', 100, 0),
            (self.acc_rev, 'dt', 0, 150),
            (self.acc_tax, 'thue', 0, 50),
        ])
        pairs = self._pairs(move)
        cash_pairs = pairs.filtered(lambda p: p.debit_account_id == self.acc_cash)
        self.assertEqual(cash_pairs.credit_account_id, self.acc_rev)
        self.assertEqual(sum(cash_pairs.mapped('amount')), 100)
        self.assertNotIn(self.acc_tax, cash_pairs.mapped('credit_account_id'))

    def test_amount_invariant(self):
        """Tong so tien cac cap = tong phat sinh; bao toan theo tung TK No."""
        move = self._post_move([
            (self.acc_cash, 'tm', 100, 0),
            (self.acc_ar, 'pt', 100, 0),
            (self.acc_rev, 'dt', 0, 150),
            (self.acc_tax, 'thue', 0, 50),
        ])
        pairs = self._pairs(move)
        self.assertEqual(sum(pairs.mapped('amount')), 200)
        cash_total = sum(
            pairs.filtered(lambda p: p.debit_account_id == self.acc_cash)
            .mapped('amount'))
        self.assertEqual(cash_total, 100)

    def test_move_line_convenience_fields(self):
        """move.line.counterpart_account_id = cap lon nhat; codes = sort & ghep ';'."""
        move = self._post_move([
            (self.acc_cash, 'thu', 110, 0),
            (self.acc_rev, 'dt', 0, 100),
            (self.acc_tax, 'thue', 0, 10),
        ])
        cash_line = move.line_ids.filtered(lambda l: l.account_id == self.acc_cash)
        self.assertEqual(cash_line.counterpart_account_id, self.acc_rev)
        self.assertEqual(cash_line.counterpart_codes, '33311;5111')

    def test_idempotent_repost(self):
        """Reset->repost khong nhan doi cap."""
        move = self._post_move([
            (self.acc_cash, 'thu', 100, 0),
            (self.acc_rev, 'dt', 0, 100),
        ])
        self.assertEqual(len(self._pairs(move)), 1)
        move.button_draft()
        move.action_post()
        self.assertEqual(len(self._pairs(move)), 1)

    def test_waterfall_no_rule_deterministic(self):
        """n-m khong rule -> waterfall theo ma TK, xac dinh & bao toan tong."""
        move = self._post_move([
            (self.acc_ar, 'pt', 100, 0),
            (self.acc_exp, 'cp', 50, 0),
            (self.acc_rev, 'dt', 0, 90),
            (self.acc_tax, 'thue', 0, 60),
        ])
        got = {
            (p.debit_account_id.code, p.credit_account_id.code, p.amount)
            for p in self._pairs(move)
        }
        # sort ma: No[1311,6421], Co[33311,5111] -> ar-tax 60, ar-rev 40, exp-rev 50
        self.assertEqual(got, {
            ('1311', '33311', 60),
            ('1311', '5111', 40),
            ('6421', '5111', 50),
        })
        self.assertEqual(sum(self._pairs(move).mapped('amount')), 150)

    def test_wizard_backfill_regenerates_pairs(self):
        """Wizard tinh lai sinh lai pairs cho but toan da xoa doi ung (backfill)."""
        move = self._post_move([
            (self.acc_cash, 'thu', 100, 0), (self.acc_rev, 'dt', 0, 100)])
        self._pairs(move).unlink()  # gia lap du lieu lich su chua co doi ung
        self.assertEqual(len(self._pairs(move)), 0)
        wizard = self.env['l10n_vn_tt99.counterpart.recompute.wizard'].create({
            'date_from': '2026-01-01', 'date_to': '2026-12-31',
            'company_id': self.company.id,
        })
        wizard.action_recompute()
        self.assertEqual(len(self._pairs(move)), 1)

    def test_wizard_respects_date_range(self):
        """Wizard chi tinh lai but toan trong khoang ngay."""
        move = self._post_move([
            (self.acc_cash, 'thu', 100, 0), (self.acc_rev, 'dt', 0, 100)])
        self._pairs(move).unlink()
        wizard = self.env['l10n_vn_tt99.counterpart.recompute.wizard'].create({
            'date_from': '2026-02-01', 'date_to': '2026-02-28',  # move o 2026-01-15
            'company_id': self.company.id,
        })
        wizard.action_recompute()
        self.assertEqual(len(self._pairs(move)), 0)

    def test_multi_company_rule_isolation(self):
        """Rule gan cong ty khac KHONG anh huong but toan cong ty hien tai."""
        company_b = self.env['res.company'].create({'name': 'TT99 Company B'})
        # rule cong ty B: AR->REV uu tien cao (seq 1) - neu ro ri se doi ket qua
        self.env['l10n_vn_tt99.counterpart.rule'].create({
            'source_tag_id': self.tag_ar.id,
            'counterpart_tag_id': self.tag_rev.id,
            'sequence': 1, 'company_id': company_b.id})
        move = self._post_move([
            (self.acc_cash, 'tm', 100, 0),
            (self.acc_ar, 'pt', 100, 0),
            (self.acc_rev, 'dt', 0, 100),
            (self.acc_tax, 'thue', 0, 100),
        ])
        got = {
            (p.debit_account_id.code, p.credit_account_id.code)
            for p in self._pairs(move)
        }
        # rule B bi bo qua -> CASH->REV (global) chay truoc: cash-rev, ar-tax
        self.assertIn(('1111', '5111'), got)
        self.assertIn(('1311', '33311'), got)
        self.assertNotIn(('1311', '5111'), got)
