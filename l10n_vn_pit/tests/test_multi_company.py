from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPITMultiCompany(TransactionCase):
    """Biểu thuế và mức giảm trừ riêng của công ty khác không lộ; mức dùng chung vẫn thấy."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'PIT Company B'})
        cls.user_a = new_test_user(
            cls.env, login='pit_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])

    def _as_user_a(self, model):
        return self.env[model].with_user(self.user_a).with_context(allowed_company_ids=self.company_a.ids)

    def test_brackets_of_another_company_are_hidden(self):
        Bracket = self.env['l10n_vn.pit.bracket']
        own_b = Bracket.create({'name': 'B', 'threshold_from': 1, 'rate': 5, 'effective_date': '2030-01-01',
                                'company_id': self.company_b.id})
        shared = Bracket.create({'name': 'Shared', 'threshold_from': 1, 'rate': 5, 'effective_date': '2030-01-01'})
        visible = self._as_user_a('l10n_vn.pit.bracket').search([('id', 'in', (own_b | shared).ids)])
        self.assertEqual(visible, shared)

    def test_deductions_of_another_company_are_hidden(self):
        Deduction = self.env['l10n_vn_pit.deduction']
        own_b = Deduction.create({'effective_date': '2030-01-01', 'self_amount': 1, 'dependent_amount': 1,
                                  'company_id': self.company_b.id})
        shared = Deduction.create({'effective_date': '2030-01-01', 'self_amount': 1, 'dependent_amount': 1})
        visible = self._as_user_a('l10n_vn_pit.deduction').search([('id', 'in', (own_b | shared).ids)])
        self.assertEqual(visible, shared)
