from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestDocumentsMultiCompany(TransactionCase):
    """A payroll sheet belongs to one company: not visible from another one, numbered apart."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'Documents Company B'})
        cls.user_a = new_test_user(
            cls.env, login='documents_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])
        cls.employee_b = cls.env['hr.employee'].create({'name': 'Employee B', 'company_id': cls.company_b.id})

    def _visible_to_a(self, records):
        return self.env[records._name].with_user(self.user_a).with_context(
            allowed_company_ids=self.company_a.ids).search([('id', 'in', records.ids)])

    def test_new_documents_belong_to_the_current_company(self):
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].with_company(self.company_b).create(
            {'name': 'BL-1', 'month': '01/2026'})
        self.assertEqual(sheet.company_id, self.company_b)

    def test_payroll_sheets_and_lines_of_another_company_are_hidden(self):
        Sheet = self.env['l10n_vn_tt99.payroll_sheet']
        own_a = Sheet.create({'name': 'BL-A', 'month': '01/2026', 'company_id': self.company_a.id})
        own_b = Sheet.create({'name': 'BL-B', 'month': '01/2026', 'company_id': self.company_b.id,
                              'line_ids': [Command.create({'employee_id': self.employee_b.id, 'salary_base': 1})]})
        self.assertEqual(self._visible_to_a(own_a | own_b), own_a)
        self.assertFalse(self._visible_to_a(own_b.line_ids))

    def test_same_number_allowed_in_two_companies(self):
        Sheet = self.env['l10n_vn_tt99.payroll_sheet']
        Sheet.create({'name': 'BL-001', 'month': '01/2026', 'company_id': self.company_a.id})
        self.assertTrue(Sheet.create({'name': 'BL-001', 'month': '01/2026', 'company_id': self.company_b.id}))
