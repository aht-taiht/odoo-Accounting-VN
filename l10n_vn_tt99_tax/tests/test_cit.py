from datetime import date

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account_reports.tests.common import TestAccountReportsCommon


@tagged('post_install', '-at_install')
class TestCIT(TestAccountReportsCommon):
    """Thuế suất TNDN theo Luật 67/2025/QH15 Đ10; thuế đã nộp từ TK 3334; kết chuyển 911 bị loại."""

    @classmethod
    @TestAccountReportsCommon.setup_country('vn')
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.misc_journal = cls.company_data['default_journal_misc']
        cls.cit = cls.env['l10n_vn_tt99.cit_final.handler']

    def _acc(self, code):
        Account = self.env['account.account']
        for candidate in (code, code.ljust(4, '0')):
            account = Account.search([*Account._check_company_domain(self.company), ('code', '=', candidate)], limit=1)
            if account:
                return account
        self.fail(f'account {code} missing from the VN chart')

    def _post(self, day, *lines):
        """lines: (code, debit, credit)"""
        move = self.env['account.move'].create({
            'journal_id': self.misc_journal.id, 'date': day,
            'line_ids': [Command.create({'account_id': self._acc(code).id, 'debit': debit, 'credit': credit, 'name': code})
                         for code, debit, credit in lines],
        })
        move.action_post()
        return move

    def _revenue(self, day, amount):
        self._post(day, ('1121', amount, 0), ('511', 0, amount))

    def _amount(self, xmlid, date_from, date_to, name_start):
        report = self.env.ref(xmlid)
        options = self._generate_options(report, date_from, date_to)
        for line in report._get_lines(options):
            if line['name'].startswith(name_start):
                return next(col['no_format'] for col in line['columns'] if col['expression_label'] == 'amount')
        self.fail(f'no line starting with {name_start!r}')

    def test_rate_small_company_15(self):
        self._revenue('2025-06-30', 2_000_000_000)
        self.assertEqual(self.cit._l10n_vn_cit_rate(self.company, date(2026, 1, 1)), 0.15)

    def test_rate_boundary_3bn_is_15(self):
        self._revenue('2025-06-30', 3_000_000_000)
        self.assertEqual(self.cit._l10n_vn_cit_rate(self.company, date(2026, 1, 1)), 0.15)

    def test_rate_mid_company_17(self):
        self._revenue('2025-06-30', 10_000_000_000)
        self.assertEqual(self.cit._l10n_vn_cit_rate(self.company, date(2026, 1, 1)), 0.17)

    def test_rate_large_company_20(self):
        self._revenue('2025-06-30', 60_000_000_000)
        self.assertEqual(self.cit._l10n_vn_cit_rate(self.company, date(2026, 1, 1)), 0.20)

    def test_closing_entries_ignored(self):
        self._revenue('2025-06-30', 10_000_000_000)
        self._post('2025-12-31', ('511', 10_000_000_000, 0), ('911', 0, 10_000_000_000))
        self.assertEqual(self.cit._l10n_vn_cit_rate(self.company, date(2026, 1, 1)), 0.17)

    def test_paid_tax_reads_3334_not_243(self):
        self._post('2026-04-30', ('33341', 30_000_000, 0), ('1121', 0, 30_000_000))
        self._post('2026-04-30', ('243', 5_000_000, 0), ('8212', 0, 5_000_000))
        self.assertEqual(self.cit._l10n_vn_cit_paid(self.company, date(2026, 1, 1), date(2026, 12, 31)), 30_000_000)

    def test_temporary_tax_not_negative(self):
        self._revenue('2026-02-15', 100_000_000)
        self._post('2026-02-20', ('6421', 300_000_000, 0), ('1121', 0, 300_000_000))
        tax = self._amount('l10n_vn_tt99_tax.cit_temporary_report', '2026-01-01', '2026-03-31', 'E.')
        self.assertEqual(tax, 0)

    def test_final_report_tax_line(self):
        self._revenue('2025-06-30', 10_000_000_000)
        self._revenue('2026-06-30', 5_000_000_000)
        self._post('2026-07-31', ('6421', 3_000_000_000, 0), ('1121', 0, 3_000_000_000))
        tax = self._amount('l10n_vn_tt99_tax.cit_final_report', '2026-01-01', '2026-12-31', 'Thuế TNDN tính ra')
        self.assertEqual(tax, 340_000_000)
