from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestTT99Transfer(AccountTestInvoicingCommon):
    """TT99 Đ29-30: balances move from TT200 accounts to TT99 accounts through a reviewed draft entry."""

    @classmethod
    def setUpClass(cls, chart_template_ref='vn'):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.company = cls.env.company
        cls.misc_journal = cls.company_data['default_journal_misc']
        # Hệ TK l10n_vn của Odoo 17 theo TT200: chưa có TK đích TT99 (332, 2414).
        cls.env['l10n_vn_tt99.migration.wizard']._create_missing_tt99_accounts(cls.company)

    def _acc(self, code):
        account = self.env['l10n_vn_tt99.migration.wizard']._find_account(self.company, code)
        self.assertTrue(account, f'account {code} missing from the VN chart')
        return account

    def _post(self, date, debit_code, credit_code, amount):
        move = self.env['account.move'].create({
            'journal_id': self.misc_journal.id, 'date': date,
            'line_ids': [
                Command.create({'account_id': self._acc(debit_code).id, 'debit': amount, 'name': 'opening'}),
                Command.create({'account_id': self._acc(credit_code).id, 'credit': amount, 'name': 'opening'}),
            ],
        })
        move.action_post()
        return move

    def _balance(self, code, date):
        lines = self.env['account.move.line'].search([
            ('account_id', '=', self._acc(code).id), ('parent_state', '=', 'posted'), ('date', '<=', date)])
        return sum(lines.mapped('balance'))

    def _wizard(self, pairs):
        wizard = self.env['l10n_vn_tt99.migration.wizard'].create({
            'company_id': self.company.id, 'date': fields.Date.to_date('2026-01-01'),
            'line_ids': [Command.clear()] + [Command.create({
                'source_account_id': self._acc(src).id, 'target_account_id': self._acc(dst).id,
                **({'amount': amount} if amount is not None else {}),
            }) for src, dst, amount in pairs],
        })
        return wizard

    def _logged_move(self):
        return self.env['l10n_vn_tt99.transfer.log'].search([('company_id', '=', self.company.id)]).move_id

    def test_module_installs_without_creating_entries(self):
        # No hook may post entries at install: a company created by the test would not reveal one.
        from odoo.modules.module import get_manifest
        manifest = get_manifest('l10n_vn_tt99_migration')
        self.assertFalse(manifest.get('post_init_hook') or manifest.get('pre_init_hook'))

    def test_debit_balance_moves_to_target(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        self._wizard([('2413', '2414', 1_000_000)]).action_create_entries()
        move = self._logged_move()
        self.assertEqual(move.state, 'draft', 'the transfer entry is left for the accountant to review')
        move.action_post()
        self.assertEqual(self._balance('2413', '2026-01-02'), 0.0)
        self.assertEqual(self._balance('2414', '2026-01-02'), 1_000_000.0)

    def test_partial_credit_balance(self):
        self._post('2025-12-31', '1121', '3388', 5_000_000)
        self._wizard([('3388', '332', 2_000_000)]).action_create_entries()
        self._logged_move().action_post()
        self.assertEqual(self._balance('3388', '2026-01-02'), -3_000_000.0)
        self.assertEqual(self._balance('332', '2026-01-02'), -2_000_000.0)

    def test_amount_above_balance_is_refused(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        with self.assertRaises(UserError):
            self._wizard([('2413', '2414', 1_500_000)]).action_create_entries()

    def test_transfer_twice_is_refused(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        self._wizard([('2413', '2414', 400_000)]).action_create_entries()
        with self.assertRaises(UserError):
            self._wizard([('2413', '2414', 400_000)]).action_create_entries()
        self.assertEqual(len(self.env['l10n_vn_tt99.transfer.log'].search([('company_id', '=', self.company.id)])), 1)

    def test_default_lines_suggest_existing_exact_codes(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        wizard = self.env['l10n_vn_tt99.migration.wizard'].with_company(self.company).create({
            'company_id': self.company.id, 'date': fields.Date.to_date('2026-01-01')})
        pairs = {(l.source_account_id.code, l.target_account_id.code, l.balance) for l in wizard.line_ids}
        self.assertEqual(pairs, {('2413', '2414', 1_000_000.0)})

    def test_redo_after_draft_entry_deleted(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        self._wizard([('2413', '2414', 400_000)]).action_create_entries()
        self._logged_move().unlink()  # wrong amount: the accountant deletes the draft and starts again
        self._wizard([('2413', '2414', 600_000)]).action_create_entries()
        self.assertEqual(self._logged_move().amount_total, 600_000)

    def test_redo_after_entry_cancelled(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        self._wizard([('2413', '2414', 400_000)]).action_create_entries()
        self._logged_move().button_cancel()
        self._wizard([('2413', '2414', 600_000)]).action_create_entries()
        live = self.env['l10n_vn_tt99.transfer.log'].search(
            [('company_id', '=', self.company.id), ('move_id.state', '!=', 'cancel')])
        self.assertEqual(live.move_id.amount_total, 600_000)

    def test_partial_pairs_default_to_zero(self):
        # TT99 Đ29: only the detail part of 2413 moves to 2414; the accountant enters it.
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        line = self._wizard([('2413', '2414', None)]).line_ids
        self.assertEqual((line.balance, line.amount), (1_000_000, 0))

    def test_full_pairs_default_to_balance(self):
        self._post('2025-12-31', '1121', '412', 2_000_000)
        line = self._wizard([('412', '4211', None)]).line_ids
        self.assertEqual(line.amount, 2_000_000)

    def test_same_pair_twice_in_one_run_is_refused(self):
        self._post('2025-12-31', '2413', '41111', 1_000_000)
        with self.assertRaises(UserError):
            self._wizard([('2413', '2414', 300_000), ('2413', '2414', 300_000)]).action_create_entries()

    def test_lines_of_one_source_cannot_exceed_its_balance(self):
        self._post('2025-12-31', '1121', '3388', 5_000_000)
        with self.assertRaises(UserError):
            self._wizard([('3388', '332', 3_000_000), ('3388', '331', 3_000_000)]).action_create_entries()

    def _tt200_company(self, name):
        return self.setup_company_data(name, chart_template='vn')['company']

    def test_tt200_chart_lists_missing_tt99_targets(self):
        company = self._tt200_company('TT200 only')
        wizard = self.env['l10n_vn_tt99.migration.wizard'].with_company(company).create({'company_id': company.id})
        self.assertEqual(wizard.missing_tt99_codes, '332, 2414')

    def test_create_missing_tt99_accounts_once(self):
        company = self._tt200_company('TT200 create')
        Wizard = self.env['l10n_vn_tt99.migration.wizard'].with_company(company)
        wizard = Wizard.create({'company_id': company.id})
        wizard.action_create_tt99_accounts()
        created = {code: Wizard._find_account(company, code) for code in ('332', '2414')}
        self.assertEqual({code: (acc.account_type, acc.reconcile) for code, acc in created.items()},
                         {'332': ('liability_payable', True), '2414': ('asset_non_current', False)})
        self.assertFalse(wizard.missing_tt99_codes)
        count = self.env['account.account'].search_count([('company_id', '=', company.id)])
        wizard.action_create_tt99_accounts()
        self.assertEqual(self.env['account.account'].search_count([('company_id', '=', company.id)]), count)

    def test_created_targets_are_suggested(self):
        company = self._tt200_company('TT200 suggest')
        Wizard = self.env['l10n_vn_tt99.migration.wizard'].with_company(company)
        journal = self.env['account.journal'].search([('company_id', '=', company.id), ('type', '=', 'general')], limit=1)
        move = self.env['account.move'].with_company(company).create({
            'journal_id': journal.id, 'date': '2025-12-31',
            'line_ids': [
                Command.create({'account_id': Wizard._find_account(company, '2413').id, 'debit': 700_000, 'name': 'x'}),
                Command.create({'account_id': Wizard._find_account(company, '41111').id, 'credit': 700_000, 'name': 'x'}),
            ],
        })
        move.action_post()
        wizard = Wizard.create({'company_id': company.id, 'date': fields.Date.to_date('2026-01-01')})
        self.assertFalse(wizard.line_ids)  # chưa có 2414 thì không có cặp nào để gợi ý
        wizard.action_create_tt99_accounts()
        self.assertEqual({(l.source_account_id.code, l.target_account_id.code, l.balance) for l in wizard.line_ids},
                         {('2413', '2414', 700_000.0)})
