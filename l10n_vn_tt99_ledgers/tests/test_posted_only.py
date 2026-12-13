from odoo import Command
from odoo.tests import tagged

from odoo.addons.account_reports.tests.common import TestAccountReportsCommon


@tagged('post_install', '-at_install')
class TestLedgersPostedOnly(TestAccountReportsCommon):
    """Sổ kế toán chỉ ghi chứng từ đã ghi sổ: bút toán nháp hay đã huỷ không vào sổ."""

    @classmethod
    @TestAccountReportsCommon.setup_country('vn')
    def setUpClass(cls):
        super().setUpClass()
        cls.misc_journal = cls.company_data['default_journal_misc']

    def _acc(self, code):
        Account = self.env['account.account']
        company = self.env.company
        for candidate in (code, code.ljust(4, '0')):
            account = Account.search([*Account._check_company_domain(company), ('code', '=', candidate)], limit=1)
            if account:
                return account
        self.fail(f'account {code} missing from the VN chart')

    def _cash_payment(self, amount=5_000_000):
        return self.env['account.move'].create({
            'journal_id': self.misc_journal.id, 'date': '2026-03-10',
            'line_ids': [
                Command.create({'account_id': self._acc('6421').id, 'debit': amount, 'name': 'Phiếu chi'}),
                Command.create({'account_id': self._acc('1111').id, 'credit': amount, 'name': 'Phiếu chi'}),
            ],
        })

    def _ledger_aml_ids(self, xmlid):
        report = self.env.ref(xmlid)
        options = self._generate_options(report, '2026-03-01', '2026-03-31')
        handler = self.env[report.custom_handler_model_name]
        ids = set()
        for _seq, line in handler._dynamic_lines_generator(report, options, {}):
            marker = 'account.move.line~'
            if marker in str(line.get('id')):
                ids.add(int(str(line['id']).split(marker)[1].split('|')[0]))
        return ids

    def test_draft_entry_not_in_cash_book(self):
        move = self._cash_payment()
        self.assertFalse(set(move.line_ids.ids) & self._ledger_aml_ids('l10n_vn_tt99_ledgers.s02c_cash_book'))

    def test_cancelled_entry_not_in_cash_book(self):
        move = self._cash_payment()
        move.action_post()
        move.button_draft()
        move.button_cancel()
        self.assertEqual(move.state, 'cancel')
        self.assertFalse(set(move.line_ids.ids) & self._ledger_aml_ids('l10n_vn_tt99_ledgers.s02c_cash_book'))

    def test_posted_entry_is_in_cash_book(self):
        move = self._cash_payment()
        move.action_post()
        self.assertTrue(set(move.line_ids.ids) & self._ledger_aml_ids('l10n_vn_tt99_ledgers.s02c_cash_book'))

    def test_draft_entry_not_in_general_journal(self):
        move = self._cash_payment()
        self.assertFalse(set(move.line_ids.ids) & self._ledger_aml_ids('l10n_vn_tt99_ledgers.s03a_general_journal'))

    def test_draft_invoice_not_in_receivable_ledger(self):
        invoice = self._create_invoice_one_line(price_unit=1_000_000, invoice_date='2026-03-10', post=False)
        self.assertFalse(set(invoice.line_ids.ids) & self._ledger_aml_ids('l10n_vn_tt99_ledgers.s10_receivable'))

    def test_cancelled_entry_not_in_general_ledger(self):
        move = self._cash_payment()
        move.action_post()
        pairs = self.env['l10n_vn_tt99.counterpart.pair'].search([('move_id', '=', move.id)])
        self.assertTrue(pairs, 'posting creates counterpart pairs')
        move.button_draft()
        move.button_cancel()
        report = self.env.ref('l10n_vn_tt99_ledgers.s03b_general_ledger')
        options = self._generate_options(report, '2026-03-01', '2026-03-31')
        listed = self.env[report.custom_handler_model_name]._counterpart_pairs(options)
        self.assertFalse(listed & pairs.exists())

    def _cash_receipt(self, amount=7_000_000):
        # Special journals pick moves by the counterpart group of their accounts.
        self._acc('1111').counterpart_tag_id = self.env.ref('l10n_vn_tt99_counterpart.tag_cash')
        self._acc('511').counterpart_tag_id = self.env.ref('l10n_vn_tt99_counterpart.tag_revenue')
        move = self.env['account.move'].create({
            'journal_id': self.misc_journal.id, 'date': '2026-03-12',
            'line_ids': [
                Command.create({'account_id': self._acc('1111').id, 'debit': amount, 'name': 'Phiếu thu'}),
                Command.create({'account_id': self._acc('511').id, 'credit': amount, 'name': 'Phiếu thu'}),
            ],
        })
        move.action_post()
        return move

    def _special_journal_text(self, xmlid):
        report = self.env.ref(xmlid)
        options = self._generate_options(report, '2026-03-01', '2026-03-31')
        lines = self.env[report.custom_handler_model_name]._dynamic_lines_generator(report, options, {})
        return ' '.join(f"{line.get('id')} {line.get('name')}" for _seq, line in lines)

    def test_posted_receipt_is_in_cash_receipts_journal(self):
        move = self._cash_receipt()
        self.assertIn(move.name, self._special_journal_text('l10n_vn_tt99_ledgers.s03a1_cash_receipts'))

    def test_cancelled_receipt_not_in_cash_receipts_journal(self):
        move = self._cash_receipt()
        move.button_draft()
        move.button_cancel()
        self.assertNotIn(move.name, self._special_journal_text('l10n_vn_tt99_ledgers.s03a1_cash_receipts'))
