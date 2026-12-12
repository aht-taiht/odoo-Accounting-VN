# -*- coding: utf-8 -*-
from odoo.tests import common, tagged
from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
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

    def test_payroll_sheet_model(self):
        """Test payroll sheet model exists."""
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({
            'name': 'P/2025/01',
            'month': '01/2025',
        })
        self.assertTrue(sheet)
        self.assertEqual(sheet.state, 'draft')

    def test_payroll_sheet_line_model(self):
        """Test payroll sheet line model exists and computes total."""
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({
            'name': 'P/2025/01',
            'month': '01/2025',
        })
        employee = self.env['hr.employee'].create({
            'name': 'Test Employee',
            'company_id': self.company.id,
        })
        line = self.env['l10n_vn_tt99.payroll_sheet_line'].create({
            'sheet_id': sheet.id,
            'employee_id': employee.id,
            'salary_base': 10000000,
            'allowance': 2000000,
            'deduction': 500000,
            'bonus': 1000000,
        })
        self.assertEqual(line.total, 12500000)

    def test_payroll_sheet_total_computation(self):
        """Test payroll sheet total_amount is computed from lines."""
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({
            'name': 'P/2025/02',
            'month': '02/2025',
        })
        employee = self.env['hr.employee'].create({
            'name': 'Test Employee 2',
            'company_id': self.company.id,
        })
        self.env['l10n_vn_tt99.payroll_sheet_line'].create({
            'sheet_id': sheet.id,
            'employee_id': employee.id,
            'salary_base': 15000000,
            'allowance': 3000000,
            'deduction': 1000000,
            'bonus': 0,
        })
        sheet._compute_total()
        self.assertEqual(sheet.total_amount, 17000000)

    def test_fixed_asset_handover_model(self):
        """Test fixed asset handover model exists."""
        handover = self.env['l10n_vn_tt99.fixed_asset_handover'].create({
            'name': 'BA/2025/001',
            'date': '2025-01-15',
        })
        self.assertTrue(handover)
        self.assertEqual(handover.name, 'BA/2025/001')
        self.assertEqual(str(handover.date), '2025-01-15')

    def test_fixed_asset_liquidation_model(self):
        """Test fixed asset liquidation model exists and state transitions."""
        liquidation = self.env['l10n_vn_tt99.fixed_asset_liquidation'].create({
            'name': 'TL/2025/001',
            'date': '2025-01-15',
            'reason': 'Het han su dung',
        })
        self.assertEqual(liquidation.state, 'draft')
        liquidation.action_confirm()
        self.assertEqual(liquidation.state, 'confirmed')
        liquidation.action_post()
        self.assertEqual(liquidation.state, 'posted')

    def test_fixed_asset_liquidation_name_uniqueness(self):
        """Test liquidation name must be unique."""
        self.env['l10n_vn_tt99.fixed_asset_liquidation'].create({
            'name': 'TL/UNIQUE/001',
            'date': '2025-01-15',
            'reason': 'Test',
        })
        # A SQL unique constraint raises IntegrityError (Odoo turns it into a user message only over RPC).
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            self.env['l10n_vn_tt99.fixed_asset_liquidation'].create({
                'name': 'TL/UNIQUE/001',
                'date': '2025-01-20',
                'reason': 'Duplicate',
            })
            self.env.flush_all()

    def test_payment_voucher_extension(self):
        """Test account.payment has TT99 voucher fields."""
        payment = self.env['account.payment'].create({
            'payment_type': 'outbound',
            'partner_type': 'supplier',
            'amount': 5000000,
        })
        self.assertIn('tt99_voucher_number', payment._fields)
        self.assertIn('tt99_voucher_date', payment._fields)
        self.assertIn('tt99_voucher_reason', payment._fields)
        self.assertIn('tt99_voucher_prepared_by', payment._fields)

    def test_stock_picking_extension(self):
        """Test stock.picking has TT99 slip fields."""
        picking = self.env['stock.picking'].create({
            'picking_type_id': self.env.ref('stock.picking_type_in').id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.env.ref('stock.stock_location_stock').id,
        })
        self.assertIn('tt99_slip_type', picking._fields)
        self.assertIn('tt99_slip_number', picking._fields)
        self.assertIn('tt99_slip_date', picking._fields)
        self.assertIn('tt99_slip_reason', picking._fields)

    def test_payroll_sheet_unique_name(self):
        """Test payroll sheet name must be unique."""
        self.env['l10n_vn_tt99.payroll_sheet'].create({
            'name': 'UNIQUE/SHEET/001',
            'month': '03/2025',
        })
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            self.env['l10n_vn_tt99.payroll_sheet'].create({
                'name': 'UNIQUE/SHEET/001',
                'month': '04/2025',
            })
            self.env.flush_all()

    def test_payroll_sheet_line_employee_unique_per_sheet(self):
        """Test employee can only appear once per payroll sheet."""
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({
            'name': 'P/2025/05',
            'month': '05/2025',
        })
        employee = self.env['hr.employee'].create({
            'name': 'Unique Test Employee',
            'company_id': self.company.id,
        })
        self.env['l10n_vn_tt99.payroll_sheet_line'].create({
            'sheet_id': sheet.id,
            'employee_id': employee.id,
            'salary_base': 10000000,
        })
        with self.assertRaises(ValidationError):
            self.env['l10n_vn_tt99.payroll_sheet_line'].create({
                'sheet_id': sheet.id,
                'employee_id': employee.id,
                'salary_base': 12000000,
            })
