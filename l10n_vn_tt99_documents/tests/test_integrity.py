from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestDocumentsIntegrity(TransactionCase):
    """Approval, company and numbering of the documents cannot be bent through the API."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.other = cls.env['res.company'].create({'name': 'Integrity Company B'})
        cls.accountant = new_test_user(cls.env, login='documents_int_accountant', groups='account.group_account_user')
        cls.manager = new_test_user(cls.env, login='documents_int_manager', groups='account.group_account_manager')
        cls.employee = cls.env['hr.employee'].create({'name': 'Employee I', 'company_id': cls.company.id})
        cls.partner = cls.env['res.partner'].create({'name': 'Integrity partner'})

    def sheet(self, user=None, **vals):
        values = dict({'name': f'INT-{self.env["l10n_vn_tt99.payroll_sheet"].search_count([])}', 'month': '01/2026',
                       'line_ids': [Command.create({'employee_id': self.employee.id, 'salary_base': 10})]}, **vals)
        return self.env['l10n_vn_tt99.payroll_sheet'].with_user(user or self.accountant).create(values)

    # -- approval -----------------------------------------------------------
    def test_only_a_manager_approves(self):
        sheet = self.sheet()
        with self.assertRaises(AccessError):
            sheet.action_approve()
        with self.assertRaises(AccessError):
            sheet.write({'state': 'approved'})
        with self.assertRaises(AccessError):
            sheet.write({'approved_by': self.manager.id})
        sheet.with_user(self.manager).action_approve()
        self.assertEqual((sheet.state, sheet.approved_by), ('approved', self.manager))

    def test_an_approved_sheet_is_frozen(self):
        sheet = self.sheet()
        sheet.with_user(self.manager).action_approve()
        with self.assertRaises(UserError):
            sheet.write({'month': '02/2026'})
        with self.assertRaises(UserError):
            sheet.line_ids.write({'salary_base': 999})
        with self.assertRaises(UserError):
            sheet.line_ids.unlink()
        with self.assertRaises(UserError):
            self.env['l10n_vn_tt99.payroll_sheet_line'].with_user(self.accountant).create({
                'sheet_id': sheet.id, 'employee_id': self.employee.id})
        self.assertEqual((sheet.month, sheet.total_amount), ('01/2026', 10))

    def test_the_manager_reopens_a_sheet_to_correct_it(self):
        sheet = self.sheet()
        sheet.with_user(self.manager).action_approve()
        with self.assertRaises(AccessError):
            sheet.action_draft()
        sheet.with_user(self.manager).action_draft()
        self.assertEqual((sheet.state, sheet.approved_by.id), ('draft', False))
        sheet.write({'month': '02/2026'})
        self.assertEqual(sheet.month, '02/2026')

    # -- company ------------------------------------------------------------
    def test_employee_and_department_belong_to_the_company_of_the_sheet(self):
        stranger = self.env['hr.employee'].create({'name': 'Employee of B', 'company_id': self.other.id})
        department = self.env['hr.department'].create({'name': 'Dept of B', 'company_id': self.other.id})
        with self.assertRaises(UserError):
            self.sheet(line_ids=[Command.create({'employee_id': stranger.id})])
        with self.assertRaises(UserError):
            self.sheet(department_id=department.id)

    # -- numbers ------------------------------------------------------------
    def test_a_voucher_number_is_unique_in_its_company(self):
        first = self.env['account.payment'].create({'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1})
        with self.assertRaises(IntegrityError) as raised, mute_logger('odoo.sql_db'):
            self.env['account.payment'].create({
                'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 2,
                'tt99_voucher_number': first.tt99_voucher_number})
            self.env.flush_all()
        self.assertIn('tt99_voucher_number', str(raised.exception))

    def test_a_slip_number_is_unique_in_its_company(self):
        vals = {'picking_type_id': self.env.ref('stock.picking_type_in').id,
                'location_id': self.env.ref('stock.stock_location_suppliers').id,
                'location_dest_id': self.env.ref('stock.stock_location_stock').id}
        first = self.env['stock.picking'].create(dict(vals, name='SLIP-UNIQ-A'))
        with self.assertRaises(IntegrityError) as raised, mute_logger('odoo.sql_db'):
            self.env['stock.picking'].create(dict(vals, name='SLIP-UNIQ-B', tt99_slip_number=first.tt99_slip_number))
            self.env.flush_all()
        self.assertIn('tt99_slip_number', str(raised.exception))

    def test_an_accountant_cannot_renumber_a_voucher_or_a_slip_a_manager_can(self):
        payment = self.env['account.payment'].create({'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1})
        picking = self.env['stock.picking'].create({
            'picking_type_id': self.env.ref('stock.picking_type_in').id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.env.ref('stock.stock_location_stock').id})
        for record, field in ((payment, 'tt99_voucher_number'), (picking, 'tt99_slip_number')):
            with self.assertRaises(AccessError):
                record.with_user(self.accountant).write({field: 'FORGED-1'})
            record.with_user(self.manager).write({field: 'CORRECTED-1'})
            self.assertEqual(record[field], 'CORRECTED-1')
        # the first number is given by the sequence, to everybody
        self.assertTrue(self.env['account.payment'].with_user(self.accountant).create({
            'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 3}).tt99_voucher_number)

    # -- the same gates when the document is created or copied ----------------
    def test_an_accountant_cannot_create_an_approved_sheet_nor_copy_an_approval(self):
        with self.assertRaises(AccessError):
            self.sheet(state='approved')
        with self.assertRaises(AccessError):
            self.sheet(approved_by=self.manager.id)
        approved = self.sheet(user=self.manager)
        approved.with_user(self.manager).action_approve()
        copy = approved.with_user(self.accountant).copy({'name': 'INT-COPY'})
        self.assertEqual((copy.state, copy.approved_by.id), ('draft', False))

    def test_a_manager_may_create_an_approved_sheet_to_load_old_data(self):
        sheet = self.sheet(user=self.manager, state='approved', approved_by=self.manager.id)
        self.assertEqual(sheet.state, 'approved')

    def test_an_accountant_cannot_choose_a_number_when_creating(self):
        with self.assertRaises(AccessError):
            self.env['account.payment'].with_user(self.accountant).create({
                'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1, 'tt99_voucher_number': 'MINE-1'})
        with self.assertRaises(AccessError):
            self.env['stock.picking'].with_user(self.accountant).create({
                'picking_type_id': self.env.ref('stock.picking_type_in').id,
                'location_id': self.env.ref('stock.stock_location_suppliers').id,
                'location_dest_id': self.env.ref('stock.stock_location_stock').id, 'tt99_slip_number': 'MINE-2'})

    def test_an_accountant_cannot_number_a_document_that_has_no_number(self):
        payment = self.env['account.payment'].create({'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1})
        self.env.cr.execute('UPDATE account_payment SET tt99_voucher_number = NULL WHERE id = %s', (payment.id,))
        payment.invalidate_recordset(['tt99_voucher_number'])
        with self.assertRaises(AccessError):
            payment.with_user(self.accountant).write({'tt99_voucher_number': 'MINE-3'})

    def test_the_sequence_still_numbers_what_an_accountant_creates(self):
        payment = self.env['account.payment'].with_user(self.accountant).create({
            'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 5})
        picking = self.env['stock.picking'].with_user(self.accountant).create({
            'picking_type_id': self.env.ref('stock.picking_type_in').id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.env.ref('stock.stock_location_stock').id})
        self.assertTrue(payment.tt99_voucher_number.startswith('01-TT-'))
        self.assertTrue(picking.tt99_slip_number.startswith('01-VT-'))

    # -- context defaults are values too --------------------------------------
    def test_a_context_default_does_not_approve_a_sheet_for_an_accountant(self):
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].with_user(self.accountant).with_context(
            default_state='approved', default_approved_by=self.manager.id).create({'name': 'INT-CTX', 'month': '01/2026'})
        self.assertEqual((sheet.state, sheet.approved_by.id), ('draft', False))

    def test_a_context_default_does_not_choose_a_number_for_an_accountant(self):
        payment = self.env['account.payment'].with_user(self.accountant).with_context(
            default_tt99_voucher_number='CTX-1').create(
            {'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1})
        self.assertTrue(payment.tt99_voucher_number.startswith('01-TT-'), payment.tt99_voucher_number)
        picking = self.env['stock.picking'].with_user(self.accountant).with_context(default_tt99_slip_number='CTX-2').create({
            'picking_type_id': self.env.ref('stock.picking_type_in').id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.env.ref('stock.stock_location_stock').id})
        self.assertTrue(picking.tt99_slip_number.startswith('01-VT-'), picking.tt99_slip_number)

    def test_a_manager_keeps_the_context_defaults(self):
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].with_user(self.manager).with_context(
            default_state='approved', default_approved_by=self.manager.id).create({'name': 'INT-CTX-M', 'month': '01/2026'})
        self.assertEqual(sheet.state, 'approved')
