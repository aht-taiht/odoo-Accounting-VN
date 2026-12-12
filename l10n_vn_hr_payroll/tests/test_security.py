from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPayslipAccess(TransactionCase):
    """Payslips are only for payroll users: this module must not open them to everyone."""

    def test_internal_user_cannot_read_payslips(self):
        user = new_test_user(self.env, login='plain_vn', groups='base.group_user')
        with self.assertRaises(AccessError):
            self.env['hr.payslip'].with_user(user).check_access('read')

    def test_payroll_user_can_read_payslips(self):
        user = new_test_user(self.env, login='payroll_vn', groups='hr_payroll.group_hr_payroll_user')
        self.env['hr.payslip'].with_user(user).check_access('read')
