from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import Form, common, new_test_user, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestL10nVnTT99Documents(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={'mail_create_nolog': True})
        cls.company = cls.env['res.company'].create({
            'name': 'Test TT99 Documents Company',
            'country_id': cls.env.ref('base.vn').id,
            'vat': '0123456789',
        })
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(user=cls.env.user)

    def _employee(self, name):
        return self.env['hr.employee'].create({'name': name, 'company_id': self.company.id})

    def _sheet(self, name, month):
        """A sheet of the company of the employees (an employee must belong to the company of the sheet)."""
        return self.env['l10n_vn_tt99.payroll_sheet'].create(
            {'name': name, 'month': month, 'company_id': self.company.id})

    def test_payroll_sheet_model(self):
        sheet = self._sheet('P/2025/01', '01/2025')
        self.assertTrue(sheet)
        self.assertEqual(sheet.state, 'draft')

    def test_payroll_sheet_line_computes_its_total(self):
        sheet = self._sheet('P/2025/01', '01/2025')
        line = self.env['l10n_vn_tt99.payroll_sheet_line'].create({
            'sheet_id': sheet.id, 'employee_id': self._employee('Test Employee').id,
            'salary_base': 10000000, 'allowance': 2000000, 'deduction': 500000, 'bonus': 1000000,
        })
        self.assertEqual(line.total, 12500000)

    def test_payroll_sheet_total_is_the_sum_of_its_lines(self):
        sheet = self._sheet('P/2025/02', '02/2025')
        for name, base in (('Test Employee 2', 15000000), ('Test Employee 3', 5000000)):
            self.env['l10n_vn_tt99.payroll_sheet_line'].create({
                'sheet_id': sheet.id, 'employee_id': self._employee(name).id, 'salary_base': base,
                'allowance': 3000000 if base == 15000000 else 0, 'deduction': 1000000 if base == 15000000 else 0})
        self.assertEqual(sheet.total_amount, 17000000 + 5000000)

    def test_payroll_sheet_name_is_unique_per_company(self):
        self.env['l10n_vn_tt99.payroll_sheet'].create({'name': 'UNIQUE/SHEET/001', 'month': '03/2025'})
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            self.env['l10n_vn_tt99.payroll_sheet'].create({'name': 'UNIQUE/SHEET/001', 'month': '04/2025'})
            self.env.flush_all()

    def test_an_employee_appears_once_per_sheet(self):
        sheet = self._sheet('P/2025/05', '05/2025')
        employee = self._employee('Unique Test Employee')
        Line = self.env['l10n_vn_tt99.payroll_sheet_line']
        Line.create({'sheet_id': sheet.id, 'employee_id': employee.id, 'salary_base': 10000000})
        with self.assertRaises(ValidationError):
            Line.create({'sheet_id': sheet.id, 'employee_id': employee.id, 'salary_base': 12000000})

    def test_payment_has_the_voucher_fields(self):
        payment = self.env['account.payment'].create({'payment_type': 'outbound', 'partner_type': 'supplier', 'amount': 5000000})
        for name in ('tt99_voucher_number', 'tt99_voucher_date', 'tt99_voucher_reason', 'tt99_voucher_prepared_by'):
            self.assertIn(name, payment._fields)
        self.assertEqual(payment.tt99_voucher_reason, 'Payment')

    def test_picking_has_the_slip_fields(self):
        picking = self.env['stock.picking'].create({
            'picking_type_id': self.env.ref('stock.picking_type_in').id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.env.ref('stock.stock_location_stock').id,
        })
        for name in ('tt99_slip_type', 'tt99_slip_number', 'tt99_slip_date', 'tt99_slip_reason'):
            self.assertIn(name, picking._fields)

    def test_the_module_needs_no_enterprise_app(self):
        """R6: the asset documents (01/02-TSCD) are not here — they need ``account_asset`` of Enterprise."""
        module = self.env['ir.module.module'].search([('name', '=', 'l10n_vn_tt99_documents')])
        self.assertNotIn('account_asset', module.dependencies_id.mapped('name'))
        self.assertNotIn('l10n_vn_tt99.fixed_asset_handover', self.env)


@tagged('post_install', '-at_install')
class TestFieldLabels(common.TransactionCase):
    """Two fields of one model with the same label are ambiguous in search, import and export."""

    def test_voucher_attachment_label_differs_from_chatter_attachments(self):
        fields_ = self.env['account.payment']._fields
        self.assertNotEqual(fields_['tt99_voucher_attached'].string, fields_['attachment_ids'].string)


@tagged('post_install', '-at_install')
class TestPayrollSheetNumbering(common.TransactionCase):
    """A payroll sheet is numbered from its sequence when the user leaves the number empty."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.accountant = new_test_user(cls.env, login='payroll_num_accountant', groups='account.group_account_user')
        cls.Sheet = cls.env['l10n_vn_tt99.payroll_sheet']

    def test_the_form_saves_without_a_typed_number(self):
        """The Number field is not required on the form: the sequence gives it at save."""
        with Form(self.Sheet.with_user(self.accountant)) as form:
            form.month = '01/2026'
        sheet = form.record
        self.assertTrue(sheet.name.startswith('01-LDTL-'), sheet.name)

    def test_each_sheet_gets_the_next_number(self):
        first = self.Sheet.with_user(self.accountant).create({'month': '01/2026'})
        second = self.Sheet.with_user(self.accountant).create({'month': '02/2026'})
        self.assertNotEqual(first.name, second.name)
        self.assertTrue(second.name.startswith('01-LDTL-'))

    def test_a_number_typed_by_hand_is_kept_and_skipped_by_the_sequence(self):
        sequence = self.env['ir.sequence'].search([('code', '=', 'l10n_vn_tt99.payroll_sheet')], limit=1)
        taken = sequence.get_next_char(sequence.number_next_actual)
        manual = self.Sheet.create({'name': taken, 'month': '03/2026'})
        self.assertEqual(manual.name, taken)
        automatic = self.Sheet.with_user(self.accountant).create({'month': '04/2026'})
        self.assertNotEqual(automatic.name, taken)

    def test_a_copy_gets_a_new_number(self):
        sheet = self.Sheet.with_user(self.accountant).create({'month': '05/2026'})
        self.assertNotEqual(sheet.copy().name, sheet.name)

    def test_another_company_numbers_its_own_sheets(self):
        other = self.env['res.company'].create({'name': 'Payroll Numbering Company B'})
        sheet = self.Sheet.create({'month': '06/2026', 'company_id': other.id})
        self.assertTrue(sheet.name.startswith('01-LDTL-'), sheet.name)
        self.assertEqual(sheet.company_id, other)
