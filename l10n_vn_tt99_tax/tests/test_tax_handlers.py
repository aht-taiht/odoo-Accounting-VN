# -*- coding: utf-8 -*-
from datetime import date

from odoo.tests import common, tagged


@tagged('post_install', '-at_install')
class TestL10nVnTT99TaxHandlers(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={'mail_create_nolog': True})
        cls.company = cls.env['res.company'].create({
            'name': 'Test TT99 Tax Company',
            'country_id': cls.env.ref('base.vn').id,
            'vat': '0123456789',
        })
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(user=cls.env.user)

        cls.account_revenue = cls.env['account.account'].create({
            'name': 'Revenue Test',
            'code': '5111',
            'account_type': 'income',
            'company_ids': [cls.company.id],
        })
        cls.account_vat = cls.env['account.tax.group'].create({
            'name': 'VAT 10%',
            'company_id': cls.company.id,
        })
        cls.vat_tax = cls.env['account.tax'].create({
            'name': 'VAT 10%',
            'amount_type': 'percent',
            'amount': 10.0,
            'tax_group_id': cls.account_vat.id,
            'company_id': cls.company.id,
        })

    def test_cit_temporary_handler_model(self):
        """Test CIT temporary handler model exists and has required methods."""
        handler = self.env['l10n_vn_tt99.cit_temporary.handler']
        self.assertIn(handler._name, self.env.registry)  # an empty recordset is falsy
        self.assertIn('_dynamic_lines_generator', dir(handler))
        self.assertIn('_custom_options_initializer', dir(handler))

    def test_cit_final_handler_model(self):
        """Test CIT final handler model exists and has required methods."""
        handler = self.env['l10n_vn_tt99.cit_final.handler']
        self.assertIn(handler._name, self.env.registry)  # an empty recordset is falsy
        self.assertIn('_dynamic_lines_generator', dir(handler))
        self.assertIn('_custom_options_initializer', dir(handler))

    def test_pit_report_handler_model(self):
        """Test PIT report handler model exists and has required methods."""
        handler = self.env['l10n_vn_tt99.pit_report.handler']
        self.assertIn(handler._name, self.env.registry)  # an empty recordset is falsy
        self.assertIn('_dynamic_lines_generator', dir(handler))
        self.assertIn('_custom_options_initializer', dir(handler))

    def test_vat_invoice_listing_handler_model(self):
        """Test VAT invoice listing handler model exists and has required methods."""
        handler = self.env['l10n_vn_tt99.vat_invoice_listing.handler']
        self.assertIn(handler._name, self.env.registry)  # an empty recordset is falsy
        self.assertIn('_dynamic_lines_generator', dir(handler))
        self.assertIn('_custom_options_initializer', dir(handler))

    def test_cit_temporary_dynamic_lines(self):
        """Test CIT temporary handler returns list of line tuples."""
        handler = self.env['l10n_vn_tt99.cit_temporary.handler']
        # Odoo 19 hands the generator a real report and the options it built.
        report = self.env.ref('l10n_vn_tt99_tax.cit_temporary_report').with_company(self.company)
        options = report.get_options({'date': {'date_from': '2025-01-01', 'date_to': '2025-03-31', 'filter': 'custom', 'mode': 'range'}})
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_cit_final_dynamic_lines(self):
        """Test CIT final handler returns list of line tuples."""
        handler = self.env['l10n_vn_tt99.cit_final.handler']
        # Odoo 19 hands the generator a real report and the options it built.
        report = self.env.ref('l10n_vn_tt99_tax.cit_final_report').with_company(self.company)
        options = report.get_options({'date': {'date_from': '2025-01-01', 'date_to': '2025-12-31', 'filter': 'custom', 'mode': 'range'}})
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_pit_report_dynamic_lines(self):
        """Test PIT report handler returns list of line tuples."""
        handler = self.env['l10n_vn_tt99.pit_report.handler']
        # Odoo 19 hands the generator a real report and the options it built.
        report = self.env.ref('l10n_vn_tt99_tax.pit_report').with_company(self.company)
        options = report.get_options({'date': {'date_from': '2025-01-01', 'date_to': '2025-12-31', 'filter': 'custom', 'mode': 'range'}})
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)

    def test_pit_brackets_dynamic_lookup(self):
        """Test PIT brackets are dynamically loaded from l10n_vn.pit.bracket model."""
        # Create 5 PIT brackets per 2026 tax law
        bracket_data = [
            (0, 10_000_000, 5, False, 'Bậc 1 — Đến 10 triệu'),
            (10_000_000, 30_000_000, 10, False, 'Bậc 2 — Trên 10 đến 30 triệu'),
            (30_000_000, 60_000_000, 20, False, 'Bậc 3 — Trên 30 đến 60 triệu'),
            (60_000_000, 100_000_000, 30, False, 'Bậc 4 — Trên 60 đến 100 triệu'),
            (100_000_000, None, 35, True, 'Bậc 5 — Trên 100 triệu'),
        ]
        for threshold_from, threshold_to, rate, is_last, name in bracket_data:
            self.env['l10n_vn.pit.bracket'].create({
                'name': name,
                'threshold_from': threshold_from,
                'threshold_to': threshold_to,
                'rate': rate,
                'is_last_bracket': is_last,
                'effective_date': '2026-01-01',
                'company_id': self.company.id,
                'active': True,
            })

        # Test the handler method
        handler = self.env['l10n_vn_tt99.pit_report.handler']
        brackets = handler._get_pit_brackets(self.company, date(2026, 3, 31))

        # Verify 5 brackets
        self.assertEqual(len(brackets), 5)

        # Verify bracket structure: (rate_code, label, floor, ceiling)
        self.assertEqual(brackets[0][0], '5')   # rate code
        self.assertEqual(brackets[0][2], 0)      # floor
        self.assertEqual(brackets[0][3], 10_000_000)  # ceiling

        self.assertEqual(brackets[1][0], '10')
        self.assertEqual(brackets[1][2], 10_000_000)
        self.assertEqual(brackets[1][3], 30_000_000)

        self.assertEqual(brackets[2][0], '20')
        self.assertEqual(brackets[2][2], 30_000_000)
        self.assertEqual(brackets[2][3], 60_000_000)

        self.assertEqual(brackets[3][0], '30')
        self.assertEqual(brackets[3][2], 60_000_000)
        self.assertEqual(brackets[3][3], 100_000_000)

        # Last bracket has None ceiling
        self.assertEqual(brackets[4][0], '35')
        self.assertEqual(brackets[4][2], 100_000_000)
        self.assertIsNone(brackets[4][3])

    def test_pit_brackets_fall_back_to_shared_table(self):
        """A company without its own brackets uses the shared table in force on the date."""
        handler = self.env['l10n_vn_tt99.pit_report.handler']
        other = self.env['res.company'].create({'name': 'No own brackets'})
        brackets = handler._get_pit_brackets(other, date(2026, 3, 31))
        self.assertEqual([b[0] for b in brackets], ['5', '10', '20', '30', '35'])

    def test_vat_invoice_listing_dynamic_lines(self):
        """Test VAT invoice listing handler returns list of line tuples."""
        handler = self.env['l10n_vn_tt99.vat_invoice_listing.handler']
        # Odoo 19 hands the generator a real report and the options it built.
        report = self.env.ref('l10n_vn_tt99_tax.vat_invoice_sales_report').with_company(self.company)
        options = report.get_options({'date': {'date_from': '2025-01-01', 'date_to': '2025-03-31', 'filter': 'custom', 'mode': 'range'}})
        lines = handler._dynamic_lines_generator(report, options, {})
        self.assertIsInstance(lines, list)
