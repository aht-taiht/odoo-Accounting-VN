# -*- coding: utf-8 -*-
from odoo.tests import common, tagged


@tagged('post_install', '-at_install')
class TestVatDeclaration(common.TransactionCase):
    """Test VAT Declaration model."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={'mail_create_nolog': True})
        cls.company = cls.env['res.company'].create({
            'name': 'Test Tax Company',
            'country_id': cls.env.ref('base.vn').id,
        })

    def test_vat_declaration_creation(self):
        """Test VAT declaration creation."""
        declaration = self.env['l10n_vn_tax_compliance.vat_declaration'].create({
            'name': 'KT3/2025/001',
            'period': '01/2025',
            'company_id': self.company.id,
        })
        self.assertTrue(declaration.exists())
        self.assertEqual(declaration.state, 'draft')

    def test_vat_declaration_line_vat_calculation(self):
        """Test VAT line amount calculation."""
        declaration = self.env['l10n_vn_tax_compliance.vat_declaration'].create({
            'name': 'KT3/2025/002',
            'period': '01/2025',
            'company_id': self.company.id,
        })
        line = self.env['l10n_vn_tax_compliance.vat_declaration_line'].create({
            'declaration_id': declaration.id,
            'product_name': 'Test Service',
            'quantity': 1,
            'unit_price': 1100000,
            'total_amount': 1100000,
            'vat_rate': '10',
        })
        # VAT = 1100000 * 10 / 100 = 110000
        self.assertEqual(line.vat_amount, 110000)

    def test_vat_declaration_xml_export(self):
        """Test GDT XML export action."""
        declaration = self.env['l10n_vn_tax_compliance.vat_declaration'].create({
            'name': 'KT3/2025/003',
            'period': '01/2025',
            'company_id': self.company.id,
        })
        declaration.action_export_gdt_xml()
        self.assertEqual(declaration.state, 'exported')
        self.assertTrue(declaration.xml_file)
        self.assertIn('01_GTGT_', declaration.xml_filename)


@tagged('post_install', '-at_install')
class TestLicenseFee(common.TransactionCase):
    """Test License Fee model."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={'mail_create_nolog': True})
        cls.company = cls.env['res.company'].create({
            'name': 'Test License Company',
            'country_id': cls.env.ref('base.vn').id,
        })

    def test_license_fee_creation(self):
        """Test license fee creation."""
        fee = self.env['l10n_vn_tax_compliance.license_fee'].create({
            'name': 'License Fee 2025',
            'year': 2025,
            'amount': 3000000,
            'company_id': self.company.id,
        })
        self.assertTrue(fee.exists())
        self.assertEqual(fee.state, 'draft')

    def test_license_fee_mark_paid(self):
        """Test mark as paid action."""
        fee = self.env['l10n_vn_tax_compliance.license_fee'].create({
            'name': 'License Fee 2025',
            'year': 2025,
            'amount': 3000000,
            'company_id': self.company.id,
        })
        fee.action_mark_paid()
        self.assertEqual(fee.state, 'paid')
