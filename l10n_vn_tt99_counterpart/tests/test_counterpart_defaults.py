from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestCounterpartDefaults(AccountTestInvoicingCommon):
    """Accounts of the Vietnamese chart get their counterpart group, so pairing follows the rules
    (not only the code-order waterfall), and pairs follow the move's state."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country('vn')
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.misc_journal = cls.company_data['default_journal_misc']

    def _acc(self, code):
        Account = self.env['account.account']
        for candidate in (code, code.ljust(4, '0')):
            account = Account.search([*Account._check_company_domain(self.company), ('code', '=', candidate)], limit=1)
            if account:
                return account
        self.fail(f'account {code} missing from the VN chart')

    def _group(self, code):
        return self._acc(code).counterpart_tag_id.code

    def _entry(self, *lines, post=True):
        move = self.env['account.move'].create({
            'journal_id': self.misc_journal.id, 'date': '2026-03-10',
            'line_ids': [Command.create({'account_id': self._acc(code).id, 'debit': debit, 'credit': credit,
                                         'name': code}) for code, debit, credit in lines],
        })
        if post:
            move.action_post()
        return move

    def _pairs(self, move):
        pairs = self.env['l10n_vn_tt99.counterpart.pair'].search([('move_id', '=', move.id)])
        return sorted((p.debit_account_id.code, p.credit_account_id.code, p.amount) for p in pairs)

    def test_vn_chart_accounts_get_counterpart_groups(self):
        expected = {'1110': 'CASH', '1121': 'BANK', '1311': 'AR', '3311': 'AP', '156': 'INV', '511': 'REV',
                    '711': 'REV', '632': 'EXP', '6421': 'EXP', '811': 'EXP', '1331': 'TAX', '33311': 'TAX',
                    '41111': 'EQ', '4211': 'EQ'}
        self.assertEqual({code: self._group(code) for code in expected}, expected)

    def test_manual_group_is_kept(self):
        account = self._acc('13881')
        account.counterpart_tag_id = self.env.ref('l10n_vn_tt99_counterpart.tag_ar')
        self.env['l10n_vn_tt99.account.tag']._l10n_vn_assign_default_groups(self.company)
        self.assertEqual(account.counterpart_tag_id.code, 'AR')

    def test_sale_invoice_with_cost_of_goods_pairs(self):
        # Nợ 1311 110, Nợ 632 60 / Có 511 100, Có 3331 10, Có 156 60
        move = self._entry(('1311', 110, 0), ('632', 60, 0), ('511', 0, 100), ('33311', 0, 10), ('156', 0, 60))
        expected = sorted([
            (self._acc('1311').code, self._acc('511').code, 100),
            (self._acc('1311').code, self._acc('33311').code, 10),
            (self._acc('632').code, self._acc('156').code, 60),
        ])
        self.assertEqual(self._pairs(move), expected)

    def test_reset_to_draft_removes_pairs(self):
        move = self._entry(('1110', 500, 0), ('511', 0, 500))
        self.assertTrue(self._pairs(move))
        move.button_draft()
        self.assertEqual(self._pairs(move), [])

    def test_cancel_removes_pairs(self):
        move = self._entry(('1110', 500, 0), ('511', 0, 500))
        move.button_draft()
        move.button_cancel()
        self.assertEqual(self._pairs(move), [])

    def test_repost_after_draft_recreates_pairs(self):
        move = self._entry(('1110', 500, 0), ('511', 0, 500))
        move.button_draft()
        move.action_post()
        self.assertEqual(self._pairs(move), [(self._acc('1110').code, self._acc('511').code, 500)])

    def _generic_company(self):
        company = self.env['res.company'].create({'name': 'Generic chart company'})
        self.env.user.company_ids |= company
        self.env['account.chart.template'].try_loading('generic_coa', company=company, install_demo=False)
        return company

    def _generic_account(self, company, code):
        Account = self.env['account.account'].with_company(company)
        account = Account.search([*Account._check_company_domain(company), ('code', '=', code)], limit=1)
        self.assertTrue(account, f'{code} missing from the generic chart')
        return account

    def test_other_charts_get_no_default_group(self):
        # The prefixes are the Vietnamese chart's: in the generic chart 400000 is sales, not equity.
        company = self._generic_company()
        self.assertFalse(self._generic_account(company, '400000').counterpart_tag_id)
        self.assertFalse(self._generic_account(company, '151000').counterpart_tag_id)

