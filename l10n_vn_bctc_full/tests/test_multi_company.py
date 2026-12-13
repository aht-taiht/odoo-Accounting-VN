from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestDetailLedgerMultiCompany(TransactionCase):
    """Sổ chi tiết của công ty khác không lộ cho người dùng chỉ được phép ở công ty mình."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'BCTC Company B'})
        cls.user_a = new_test_user(
            cls.env, login='bctc_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])

    def test_detail_ledger_of_another_company_is_hidden(self):
        Ledger = self.env['l10n_vn_bctc_full.detail_ledger']
        own_a = Ledger.create({'name': 'A', 'date': '2026-01-31', 'company_id': self.company_a.id})
        own_b = Ledger.create({'name': 'B', 'date': '2026-01-31', 'company_id': self.company_b.id})
        visible = Ledger.with_user(self.user_a).with_context(allowed_company_ids=self.company_a.ids).search(
            [('id', 'in', (own_a | own_b).ids)])
        self.assertEqual(visible, own_a)
