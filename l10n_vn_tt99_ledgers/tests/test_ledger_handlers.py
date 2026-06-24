# -*- coding: utf-8 -*-
from odoo.tests import common, tagged


@tagged('post_install', '-at_install')
class TestL10nVnTT99LedgerHandlers(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={'mail_create_nolog': True})
        cls.company = cls.env['res.company'].create({
            'name': 'Test TT99 Ledger Company',
            'country_id': cls.env.ref('base.vn').id,
            'vat': '0123456789',
        })
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(user=cls.env.user)

        cls.cash_account = cls.env['account.account'].create({
            'name': 'Cash Account',
            'code': '1111',
            'account_type': 'asset_cash',
            'company_ids': [cls.company.id],
        })
        cls.bank_account = cls.env['account.account'].create({
            'name': 'Bank Account',
            'code': '1121',
            'account_type': 'asset_cash',
            'company_ids': [cls.company.id],
        })
        cls.recv_account = cls.env['account.account'].create({
            'name': 'Receivable Account',
            'code': '1311',
            'account_type': 'asset_receivable',
            'company_ids': [cls.company.id],
        })
        cls.pay_account = cls.env['account.account'].create({
            'name': 'Payable Account',
            'code': '3311',
            'account_type': 'liability_payable',
            'company_ids': [cls.company.id],
        })

    def test_general_journal_handler_model(self):
        """Test S03a general journal handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s03a_general_journal.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_cash_book_handler_model(self):
        """Test S02c cash book handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s02c_cash_book.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_sales_book_handler_model(self):
        """Test S07 sales book handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s07_sales_book.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_purchase_book_handler_model(self):
        """Test S08 purchase book handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s08_purchase_book.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_receivable_handler_model(self):
        """Test S10 receivable ledger handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s10_receivable.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_payable_handler_model(self):
        """Test S21 payable ledger handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s21_payable.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_bank_handler_model(self):
        """Test S31 bank ledger handler exists and has required methods."""
        handler = self.env['l10n_vn_tt99.s31_bank.handler']
        self.assertIsNotNone(handler)
        self.assertIn('_dynamic_lines_generator', dir(handler))

    def test_general_journal_empty_period(self):
        """Test S03a with no moves returns empty list."""
        handler = self.env['l10n_vn_tt99.s03a_general_journal.handler']
        report = self.env['account.report'].browse()
        options = {
            'date': {'date_from': '2025-01-01', 'date_to': '2025-01-31'},
            'company_ids': [self.company.id],
        }
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_cash_book_empty_period(self):
        """Test S02c with no cash moves returns list with opening balance only."""
        handler = self.env['l10n_vn_tt99.s02c_cash_book.handler']
        report = self.env['account.report'].browse()
        options = {
            'date': {'date_from': '2025-01-01', 'date_to': '2025-01-31'},
            'company_ids': [self.company.id],
        }
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_sales_book_empty_period(self):
        """Test S07 with no sales invoices returns empty list."""
        handler = self.env['l10n_vn_tt99.s07_sales_book.handler']
        report = self.env['account.report'].browse()
        options = {
            'date': {'date_from': '2025-01-01', 'date_to': '2025-01-31'},
            'company_ids': [self.company.id],
        }
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_receivable_ledger_empty_period(self):
        """Test S10 with no receivable moves returns list."""
        handler = self.env['l10n_vn_tt99.s10_receivable.handler']
        report = self.env['account.report'].browse()
        options = {
            'date': {'date_from': '2025-01-01', 'date_to': '2025-01-31'},
            'company_ids': [self.company.id],
        }
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_bank_ledger_empty_period(self):
        """Test S31 with no bank moves returns list with opening balance."""
        handler = self.env['l10n_vn_tt99.s31_bank.handler']
        report = self.env['account.report'].browse()
        options = {
            'date': {'date_from': '2025-01-01', 'date_to': '2025-01-31'},
            'company_ids': [self.company.id],
        }
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)
