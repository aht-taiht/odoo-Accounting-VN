from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestDocumentsSecurity(TransactionCase):
    """Accountants prepare payroll sheets and cannot delete them; read-only users do not see them."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.accountant = new_test_user(cls.env, login='documents_accountant', groups='account.group_account_user')
        cls.readonly = new_test_user(cls.env, login='documents_readonly', groups='account.group_account_readonly')
        cls.employee = cls.env['hr.employee'].create({'name': 'Employee S'})

    def _sheet(self, user):
        return self.env['l10n_vn_tt99.payroll_sheet'].with_user(user).create({
            'name': 'BL-SEC', 'month': '01/2026',
            'line_ids': [(0, 0, {'employee_id': self.employee.id, 'salary_base': 5})]})

    def test_accountant_creates_and_edits_but_cannot_delete(self):
        sheet = self._sheet(self.accountant)
        sheet.write({'month': '02/2026'})
        self.assertEqual(sheet.line_ids.total, 5)
        with self.assertRaises(AccessError):
            sheet.unlink()
        with self.assertRaises(AccessError):
            sheet.line_ids.unlink()

    def test_readonly_user_has_no_access(self):
        with self.assertRaises(AccessError):
            self._sheet(self.readonly)
        sheet = self._sheet(self.accountant)
        with self.assertRaises(AccessError):
            sheet.with_user(self.readonly).read(['name'])
