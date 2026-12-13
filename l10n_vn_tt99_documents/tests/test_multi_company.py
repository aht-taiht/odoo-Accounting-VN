import importlib.util
import os

from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestDocumentsMultiCompany(TransactionCase):
    """Bảng lương và biên bản TSCĐ thuộc một công ty: không lộ sang công ty khác, đánh số riêng từng công ty."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'Documents Company B'})
        cls.user_a = new_test_user(
            cls.env, login='documents_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])
        cls.user_b = new_test_user(
            cls.env, login='documents_user_b', groups='account.group_account_manager',
            company_id=cls.company_b.id, company_ids=[Command.set(cls.company_b.ids)])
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

    def test_asset_documents_of_another_company_are_hidden(self):
        for model in ('l10n_vn_tt99.fixed_asset_handover', 'l10n_vn_tt99.fixed_asset_liquidation'):
            Doc = self.env[model]
            own_a = Doc.create({'name': 'TS-A', 'date': '2026-01-31', 'company_id': self.company_a.id})
            own_b = Doc.create({'name': 'TS-B', 'date': '2026-01-31', 'company_id': self.company_b.id})
            self.assertEqual(self._visible_to_a(own_a | own_b), own_a, model)

    def test_same_number_allowed_in_two_companies(self):
        Sheet = self.env['l10n_vn_tt99.payroll_sheet']
        Sheet.create({'name': 'BL-001', 'month': '01/2026', 'company_id': self.company_a.id})
        other = Sheet.create({'name': 'BL-001', 'month': '01/2026', 'company_id': self.company_b.id})
        self.assertTrue(other)

    def test_migration_gives_existing_documents_their_company(self):
        # -u fills the new column with the main company; the migration moves each document to the company
        # of its department, employees or preparer.
        department_b = self.env['hr.department'].create({'name': 'Dept B', 'company_id': self.company_b.id})
        Sheet = self.env['l10n_vn_tt99.payroll_sheet']
        by_department = Sheet.create({'name': 'M-1', 'month': '01/2026', 'department_id': department_b.id,
                                      'company_id': self.company_a.id})
        by_employee = Sheet.create({'name': 'M-2', 'month': '01/2026', 'company_id': self.company_a.id,
                                    'line_ids': [Command.create({'employee_id': self.employee_b.id})]})
        handover = self.env['l10n_vn_tt99.fixed_asset_handover'].create({
            'name': 'M-3', 'date': '2026-01-31', 'prepared_by': self.user_b.id, 'company_id': self.company_a.id})
        untouched = Sheet.create({'name': 'M-4', 'month': '01/2026', 'company_id': self.company_a.id})
        path = os.path.join(os.path.dirname(__file__), '..', 'migrations', '19.0.1.0.4', 'post-migrate.py')
        spec = importlib.util.spec_from_file_location('vn_documents_company', path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, '19.0.1.0.3')
        self.env.invalidate_all()
        self.assertEqual(by_department.company_id, self.company_b)
        self.assertEqual(by_employee.company_id, self.company_b)
        self.assertEqual(by_employee.line_ids.company_id, self.company_b)
        self.assertEqual(handover.company_id, self.company_b)
        self.assertEqual(untouched.company_id, self.company_a)
