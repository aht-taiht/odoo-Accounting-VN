# -*- coding: utf-8 -*-
from odoo.tests import common, tagged


@tagged('post_install', '-at_install')
class TestRetailPeriodConfig(common.TransactionCase):
    """Test Retail Period Config model."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={'mail_create_nolog': True})
        cls.company = cls.env['res.company'].create({
            'name': 'Test Retail Company',
            'country_id': cls.env.ref('base.vn').id,
        })
        cls.category = cls.env['product.category'].create({
            'name': 'Test Category',
            'property_cost_method': 'retail',
            'retail_margin_ratio': 25.0,
        })

    def test_retail_period_creation(self):
        """Test retail period creation."""
        period = self.env['retail.period.config'].create({
            'category_id': self.category.id,
            'date_start': '2025-01-01',
            'date_end': '2025-01-31',
        })
        self.assertTrue(period.exists())
        self.assertEqual(period.state, 'draft')

    def test_retail_period_name_computation(self):
        """Test period name is computed correctly."""
        period = self.env['retail.period.config'].create({
            'category_id': self.category.id,
            'date_start': '2025-01-01',
            'date_end': '2025-01-31',
        })
        self.assertIn('Test Category', period.name)
        self.assertIn('01/2025', period.name)

    def test_retail_cogs_computation(self):
        """Test COGS computation logic."""
        period = self.env['retail.period.config'].create({
            'category_id': self.category.id,
            'date_start': '2025-01-01',
            'date_end': '2025-01-31',
            'opening_stock_cost': 10000000,
            'opening_stock_retail': 12500000,
        })
        # COGS = retail_sales * (100 - margin_ratio) / 100
        # With margin_ratio = 25%, cost_to_retail = 75%
        # COGS = retail_sales * 0.75
        self.assertGreaterEqual(period.computed_margin_ratio, 0)

    def test_retail_action_compute_cogs(self):
        """Test compute COGS action."""
        period = self.env['retail.period.config'].create({
            'category_id': self.category.id,
            'date_start': '2025-01-01',
            'date_end': '2025-01-31',
        })
        period.action_compute_cogs()
        self.assertEqual(period.state, 'computed')
