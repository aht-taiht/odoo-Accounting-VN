# -*- coding: utf-8 -*-
from datetime import date

from odoo.tests import TransactionCase


class TestPITBrackets(TransactionCase):
    """Test PIT bracket computation (5-bracket system 2026)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Bracket = cls.env['l10n_vn.pit.bracket']

    def test_01_brackets_exist(self):
        """Test that 5 brackets are loaded."""
        # The module also ships the 7-bracket table in force until 2025; count the 2026 table.
        brackets = self.Bracket.search([
            ('active', '=', True), ('effective_date', '=', '2026-01-01'),
        ], order='threshold_from')
        self.assertEqual(len(brackets), 5, "Should have 5 PIT brackets")

    def test_02_bracket_rates(self):
        """Test bracket rates: 5%, 10%, 20%, 30%, 35%."""
        brackets = self.Bracket.search([
            ('active', '=', True), ('effective_date', '=', '2026-01-01'),
        ], order='threshold_from')
        expected_rates = [5.0, 10.0, 20.0, 30.0, 35.0]
        for i, bracket in enumerate(brackets):
            self.assertAlmostEqual(bracket.rate, expected_rates[i], places=2)

    def test_03_last_bracket_flag(self):
        """Test that last bracket has is_last_bracket=True."""
        brackets = self.Bracket.search([
            ('active', '=', True), ('effective_date', '=', '2026-01-01'),
        ], order='threshold_from')
        self.assertTrue(brackets[-1].is_last_bracket)
        for bracket in brackets[:-1]:
            self.assertFalse(bracket.is_last_bracket)

    def test_04_progressive_pit_low_income(self):
        """Test PIT for low income (under 10M after deductions -> 0 tax)."""
        # Gross 25M, insurance 2.5M, 0 dependents
        # Taxable = 25M - 2.5M - 15.5M = 7M -> falls in bracket 1 (5%)
        tax = self.Bracket.compute_pit_from_gross(25_000_000, 2_500_000, 0, on_date=date(2026, 3, 31))
        # Taxable income: 7,000,000
        # Tax: 7,000,000 * 5% = 350,000
        self.assertAlmostEqual(tax, 350_000, delta=100)

    def test_05_progressive_pit_medium_income(self):
        """Test PIT for medium income (10-30M after deductions)."""
        # Gross 50M, insurance 5M, 0 dependents
        # Taxable = 50M - 5M - 15.5M = 29.5M
        # Bracket 1: 10M * 5% = 500,000
        # Bracket 2: 19.5M * 10% = 1,950,000
        # Total = 2,450,000
        tax = self.Bracket.compute_pit_from_gross(50_000_000, 5_000_000, 0, on_date=date(2026, 3, 31))
        self.assertAlmostEqual(tax, 2_450_000, delta=100)

    def test_06_progressive_pit_high_income(self):
        """Test PIT for high income (60-100M after deductions)."""
        # Gross 120M, insurance 12M, 0 dependents
        # Taxable = 120M - 12M - 15.5M = 92.5M
        # Bracket 1: 10M * 5% = 500,000
        # Bracket 2: 20M * 10% = 2,000,000
        # Bracket 3: 30M * 20% = 6,000,000
        # Bracket 4: 32.5M * 30% = 9,750,000
        # Total = 18,250,000
        tax = self.Bracket.compute_pit_from_gross(120_000_000, 12_000_000, 0, on_date=date(2026, 3, 31))
        self.assertAlmostEqual(tax, 18_250_000, delta=1000)

    def test_07_taxable_income_with_dependents(self):
        """Test taxable income calculation with dependents."""
        taxable = self.Bracket.compute_taxable_income(
            gross_income=40_000_000,
            insurance=4_000_000,
            dependents_count=2,
            on_date=date(2026, 3, 31),
        )
        # 40M - 4M - 15.5M - (2 * 6.2M) = 8.1M
        self.assertAlmostEqual(taxable, 8_100_000, delta=100)

    def test_08_taxable_income_cannot_be_negative(self):
        """Test that taxable income cannot be negative."""
        taxable = self.Bracket.compute_taxable_income(
            gross_income=10_000_000,
            insurance=1_000_000,
            dependents_count=5,
            on_date=date(2026, 3, 31),
        )
        # 10M - 1M - 15.5M - (5 * 6.2M) = -37.5M -> should be 0
        self.assertEqual(taxable, 0.0)

    def test_09_configurable_deductions(self):
        """Deductions are dated records (a single global value taxed 2025 salaries with 2026 amounts)."""
        self.env['l10n_vn_pit.deduction'].create({
            'effective_date': '2026-06-01', 'self_amount': 20_000_000, 'dependent_amount': 8_000_000})
        taxable = self.Bracket.compute_taxable_income(
            gross_income=50_000_000,
            insurance=5_000_000,
            dependents_count=1,
            on_date=date(2026, 7, 31),
        )
        # 50M - 5M - 20M - 8M = 17M
        self.assertAlmostEqual(taxable, 17_000_000, delta=100)


class TestEmployeePITConfig(TransactionCase):
    """Test per-employee PIT configuration."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Test Employee',
        })

    def test_10_default_progressive(self):
        """Test default PIT method is progressive."""
        self.assertEqual(self.employee.pit_calculation_method, 'progressive')

    def test_11_fixed_rate(self):
        """Test fixed rate PIT calculation."""
        self.employee.write({
            'pit_calculation_method': 'fixed',
            'pit_fixed_rate': 10.0,
            'pit_dependents_count': 1,
        })

        Bracket = self.env['l10n_vn.pit.bracket']
        # Taxable = 40M - 4M - 15.5M - 6.2M = 14.3M
        # PIT = 14.3M * 10% = 1,430,000
        tax = Bracket.compute_pit_for_employee(
            self.employee, 40_000_000, 4_000_000, on_date=date(2026, 3, 31)
        )
        self.assertAlmostEqual(tax, 1_430_000, delta=100)

    def test_12_exempt(self):
        """Test exempt PIT calculation."""
        self.employee.write({
            'pit_calculation_method': 'exempt',
            'pit_exempt_reason': 'Diplomatic immunity',
        })

        Bracket = self.env['l10n_vn.pit.bracket']
        tax = Bracket.compute_pit_for_employee(
            self.employee, 100_000_000, 10_000_000, on_date=date(2026, 3, 31)
        )
        self.assertEqual(tax, 0.0)
