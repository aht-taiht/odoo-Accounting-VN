from odoo import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestCounterpartMultiCompany(AccountTestInvoicingCommon):
    """Cặp đối ứng, nhóm và luật của công ty khác không lộ cho người dùng chỉ được phép ở công ty mình."""

    @classmethod
    def setUpClass(cls, chart_template_ref='vn'):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.company_a = cls.env.company
        cls.data_b = cls.setup_company_data('TT99 Company B', chart_template='vn')
        cls.company_b = cls.data_b['company']
        cls.user_a = new_test_user(
            cls.env, login='tt99_counterpart_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])

    def _as_user_a(self, model):
        return self.env[model].with_user(self.user_a).with_context(allowed_company_ids=self.company_a.ids)

    def _post(self, data, env=None):
        env = env or self.env
        move = env['account.move'].with_company(data['company']).create({
            'journal_id': data['default_journal_misc'].id, 'date': '2026-03-10',
            'line_ids': [
                Command.create({'account_id': data['default_account_receivable'].id, 'debit': 100, 'name': 'x'}),
                Command.create({'account_id': data['default_account_revenue'].id, 'credit': 100, 'name': 'x'}),
            ],
        })
        move.action_post()
        return move

    def test_pairs_of_another_company_are_hidden(self):
        move_b = self._post(self.data_b)
        Pair = self.env['l10n_vn_tt99.counterpart.pair']
        self.assertTrue(Pair.search([('move_id', '=', move_b.id)]), 'company B entry should have pairs')
        self.assertFalse(self._as_user_a('l10n_vn_tt99.counterpart.pair').search([('move_id', '=', move_b.id)]))

    def test_user_posting_in_own_company_gets_pairs(self):
        move_a = self._post(self.company_data, env=self.env(user=self.user_a, context={
            'allowed_company_ids': self.company_a.ids}))
        self.assertTrue(self._as_user_a('l10n_vn_tt99.counterpart.pair').search([('move_id', '=', move_a.id)]))

    def test_groups_and_rules_of_another_company_are_hidden(self):
        Tag = self.env['l10n_vn_tt99.account.tag']
        tag_b = Tag.create({'name': 'B only', 'code': 'BONLY', 'company_id': self.company_b.id})
        shared = Tag.create({'name': 'Shared', 'code': 'SHARED'})
        rule_b = self.env['l10n_vn_tt99.counterpart.rule'].create({
            'source_tag_id': shared.id, 'counterpart_tag_id': tag_b.id, 'company_id': self.company_b.id})
        visible = self._as_user_a('l10n_vn_tt99.account.tag').search([('id', 'in', (tag_b | shared).ids)])
        self.assertEqual(visible, shared)
        self.assertFalse(self._as_user_a('l10n_vn_tt99.counterpart.rule').search([('id', '=', rule_b.id)]))
