from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestRetailMultiCompany(TransactionCase):
    """Kỳ giá bán lẻ và dự phòng của công ty khác không lộ cho người dùng chỉ được phép ở công ty mình."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'Retail Company B'})
        cls.user_a = new_test_user(
            cls.env, login='retail_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])
        cls.category = cls.env['product.category'].create({
            'name': 'Retail MC', 'property_cost_method': 'retail', 'retail_margin_ratio': 25.0})

    def _visible_to_a(self, records):
        return self.env[records._name].with_user(self.user_a).with_context(
            allowed_company_ids=self.company_a.ids).search([('id', 'in', records.ids)])

    def test_periods_of_another_company_are_hidden(self):
        Period = self.env['retail.period.config']
        vals = {'category_id': self.category.id, 'date_start': '2026-01-01', 'date_end': '2026-01-31'}
        own_a = Period.create({**vals, 'company_id': self.company_a.id})
        own_b = Period.create({**vals, 'company_id': self.company_b.id})
        self.assertEqual(self._visible_to_a(own_a | own_b), own_a)

    def test_provisions_of_another_company_are_hidden(self):
        Provision = self.env['retail.provision']
        own_a = Provision.create({'name': 'A', 'company_id': self.company_a.id})
        own_b = Provision.create({'name': 'B', 'company_id': self.company_b.id})
        self.assertEqual(self._visible_to_a(own_a | own_b), own_a)
