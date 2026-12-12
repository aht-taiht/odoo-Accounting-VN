# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase


class TestB03DNCashFlow(TransactionCase):
    """Test B03-DN Cash Flow handler TT99."""

    def setUp(self):
        super().setUp()
        self.Handler = self.env['l10n_vn_tt99.cash_flow.handler']
        self.report = self.env['account.report'].browse(
            self.ref('l10n_vn_tt99_reports.cash_flow_b03dn')
        )

    def test_01_report_exists(self):
        """Test that B03-DN report is registered."""
        self.assertTrue(self.report.exists(), "B03-DN report should exist")

    def test_02_handler_model_exists(self):
        """Test that cash flow handler model is available."""
        self.assertTrue(
            self.env.registry.get('l10n_vn_tt99.cash_flow.handler'),
            "Cash flow handler should be registered"
        )

    def test_03_default_filter_is_year(self):
        """Test that default opening date filter is 'year' for TT99."""
        self.assertEqual(
            self.report.default_opening_date_filter,
            'this_year',
            "Default filter should be 'this_year' for TT99 annual reports (Odoo 19 has no 'year')"
        )

    def test_04_country_is_vietnam(self):
        """Test that country is set to Vietnam."""
        self.assertEqual(self.report.country_id.code, 'VN', "Country should be Vietnam")

    def test_05_cash_flow_has_two_value_columns(self):
        """Test that cash flow has 2 value columns: current year, previous year."""
        self.assertEqual(len(self.report.column_ids), 2, "B03-DN should have 2 columns")


class TestB09DNFinancialNotes(TransactionCase):
    """Test B09-DN Financial Notes handler TT99."""

    def setUp(self):
        super().setUp()
        self.Handler = self.env['l10n_vn_tt99.financial_notes.handler']
        self.report = self.env['account.report'].browse(
            self.ref('l10n_vn_tt99_reports.financial_notes_b09dn')
        )

    def test_10_report_exists(self):
        """Test that B09-DN report is registered."""
        self.assertTrue(self.report.exists(), "B09-DN report should exist")

    def test_11_handler_model_exists(self):
        """Test that financial notes handler model is available."""
        self.assertTrue(
            self.env.registry.get('l10n_vn_tt99.financial_notes.handler'),
            "Financial notes handler should be registered"
        )

    def test_12_default_filter_is_year(self):
        """Test that default opening date filter is 'year' for TT99."""
        self.assertEqual(
            self.report.default_opening_date_filter,
            'this_year',
            "Default filter should be 'this_year' for TT99 annual reports (Odoo 19 has no 'year')"
        )

    def test_13_country_is_vietnam(self):
        """Test that country is set to Vietnam."""
        self.assertEqual(self.report.country_id.code, 'VN', "Country should be Vietnam")
