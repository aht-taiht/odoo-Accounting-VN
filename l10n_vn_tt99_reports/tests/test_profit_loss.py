# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase


class TestB02DNProfitLoss(TransactionCase):
    """Test B02-DN Profit and Loss handler TT99."""

    def setUp(self):
        super().setUp()
        self.Handler = self.env['l10n_vn_tt99.profit_loss.handler']
        self.report = self.env['account.report'].browse(
            self.ref('l10n_vn_tt99_reports.profit_loss_b02dn')
        )

    def test_01_report_exists(self):
        """Test that B02-DN report is registered."""
        self.assertTrue(self.report.exists(), "B02-DN report should exist")

    def test_02_handler_model_exists(self):
        """Test that profit loss handler model is available."""
        self.assertTrue(
            self.env.registry.get('l10n_vn_tt99.profit_loss.handler'),
            "Profit loss handler should be registered"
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


class TestProfitLossLines(TransactionCase):
    """Test that B02-DN includes TT99-specific line items."""

    def setUp(self):
        super().setUp()
        self.Handler = self.env['l10n_vn_tt99.profit_loss.handler']

    def test_05_handler_has_dynamic_lines_generator(self):
        """Test that handler has _dynamic_lines_generator method."""
        self.assertTrue(
            hasattr(self.Handler, '_dynamic_lines_generator'),
            "Handler should have _dynamic_lines_generator method"
        )

    def test_06_handler_has_account_balance_method(self):
        """Test that handler has _get_account_balances method."""
        self.assertTrue(
            hasattr(self.Handler, '_get_account_balances'),
            "Handler should have _get_account_balances method"
        )
