# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase


class TestB01DNBalanceSheet(TransactionCase):
    """Test B01-DN Balance Sheet handler TT99."""

    def setUp(self):
        super().setUp()
        self.Handler = self.env['l10n_vn_tt99.balance_sheet.handler']
        self.report = self.env['account.report'].browse(
            self.ref('l10n_vn_tt99_reports.balance_sheet_b01dn')
        )

    def test_01_report_exists(self):
        """Test that B01-DN report is registered."""
        self.assertTrue(self.report.exists(), "B01-DN report should exist")

    def test_02_handler_model_exists(self):
        """Test that balance sheet handler model is available."""
        self.assertTrue(
            self.env.registry.get('l10n_vn_tt99.balance_sheet.handler'),
            "Balance sheet handler should be registered"
        )

    def test_03_default_filter_is_year(self):
        """Test that default opening date filter is 'year' for TT99."""
        # The XML sets default_opening_date_filter to 'this_year'
        # This tests the report configuration
        report_xml = self.report
        self.assertEqual(
            report_xml.default_opening_date_filter,
            'this_year',
            "Default filter should be 'this_year' for TT99 annual reports (Odoo 19 has no 'year')"
        )

    def test_04_balance_sheet_has_4_columns(self):
        """Test that balance sheet has 4 columns: code, notes, current, previous."""
        self.assertEqual(len(self.report.column_ids), 4, "B01-DN should have 4 columns")

    def test_05_country_is_vietnam(self):
        """Test that country is set to Vietnam."""
        self.assertEqual(self.report.country_id.code, 'VN', "Country should be Vietnam")
