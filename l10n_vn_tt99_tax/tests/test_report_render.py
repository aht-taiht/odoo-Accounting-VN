from odoo.tests import tagged

from odoo.addons.account_reports.tests.common import TestAccountReportsCommon

TAX_REPORTS = (
    'l10n_vn_tt99_tax.vat_invoice_sales_report',
    'l10n_vn_tt99_tax.cit_final_report',
    'l10n_vn_tt99_tax.cit_temporary_report',
    'l10n_vn_tt99_tax.pit_report',
)


@tagged('post_install', '-at_install')
class TestTaxReportsRender(TestAccountReportsCommon):
    """The four tax reports open, and the VAT listing shows signed VND amounts per invoice."""

    @classmethod
    @TestAccountReportsCommon.setup_country('vn')
    def setUpClass(cls):
        super().setUpClass()
        cls.listing = cls.env.ref('l10n_vn_tt99_tax.vat_invoice_sales_report')
        cls.vat10 = cls._vat10(cls.env.company)

    @classmethod
    def _vat10(cls, company):
        return cls.env['account.tax'].with_company(company).create({
            'name': f'VAT 10% {company.name}', 'amount': 10.0, 'amount_type': 'percent',
            'type_tax_use': 'sale', 'company_id': company.id,
        })

    def _sale(self, amount, move_type='out_invoice', **kwargs):
        kwargs.setdefault('tax_ids', self.vat10.ids)
        return self._create_invoice_one_line(
            price_unit=amount, move_type=move_type, invoice_date='2026-03-10', post=True, **kwargs)

    def _listing_row(self, report=None, rate='10'):
        """Columns of the sales line for `rate`, keyed by expression label; None when there is no such line."""
        report = report or self.listing
        options = self._generate_options(report, '2026-03-01', '2026-03-31')
        for line in report._get_lines(options):
            if line['name'].startswith(f'Hóa đơn bán ra {rate}'):
                return {col['expression_label']: col.get('no_format') for col in line['columns']}
        return None

    def test_each_tax_report_renders(self):
        self._sale(1_000_000)
        for xmlid in TAX_REPORTS:
            report = self.env.ref(xmlid)
            lines = report._get_lines(self._generate_options(report, '2026-01-01', '2026-03-31'))
            self.assertTrue(lines, xmlid)

    def test_listing_nets_credit_notes(self):
        self._sale(100_000_000)
        self._sale(20_000_000, move_type='out_refund')
        row = self._listing_row()
        self.assertEqual((row['base_amount'], row['tax_amount']), (80_000_000, 8_000_000))

    def test_listing_counts_invoices_not_lines(self):
        self._create_invoice(invoice_date='2026-03-10', post=True, invoice_line_ids=[
            self._prepare_invoice_line(price_unit=100.0, tax_ids=self.vat10.ids) for _i in range(3)])
        self.assertEqual(self._listing_row()['count'], 1)

    def test_listing_converts_foreign_currency(self):
        usd = self.setup_other_currency('USD', rates=[('2026-01-01', 1 / 25_000)])
        self._sale(1_000, currency_id=usd.id)
        self.assertEqual(self._listing_row()['base_amount'], 25_000_000)

    def test_listing_uses_selected_company(self):
        company_1, company_2 = self.env.company, self.company_data_2['company']
        self._sale(1_000_000, tax_ids=self._vat10(company_2).ids, company_id=company_2.id)
        only = lambda company: self.listing.with_context(allowed_company_ids=company.ids)  # noqa: E731
        self.assertIsNone(self._listing_row(only(company_1)))
        self.assertEqual(self._listing_row(only(company_2))['base_amount'], 1_000_000)
        # Both companies selected: the listing covers both, not only the active one (env.company).
        self._sale(2_000_000)
        both = self.listing.with_context(allowed_company_ids=(company_1 | company_2).ids)
        self.assertEqual(self._listing_row(both)['base_amount'], 3_000_000)

    def _pit_bracket_rows(self, date_from, date_to):
        report = self.env.ref('l10n_vn_tt99_tax.pit_report')
        lines = report._get_lines(self._generate_options(report, date_from, date_to))
        return [line['name'] for line in lines if '% - ' in line['name']]

    def test_pit_report_lists_the_period_brackets(self):
        # Shared tables: 5 brackets from 01/01/2026, 7 brackets before.
        self.assertEqual(len(self._pit_bracket_rows('2026-01-01', '2026-03-31')), 5)
        self.assertEqual(len(self._pit_bracket_rows('2025-01-01', '2025-03-31')), 7)

    def test_tax_reports_have_no_comparison_columns(self):
        # Their lines hold one period's figures; comparison columns would repeat them under other dates.
        for xmlid in TAX_REPORTS:
            report = self.env.ref(xmlid)
            options = self._generate_options(report, '2026-01-01', '2026-03-31', default_options={
                'comparison': {'filter': 'previous_period', 'number_period': 1}})
            self.assertEqual(len(options['column_groups']), 1, xmlid)

    def test_single_company_reports_ignore_other_selected_companies(self):
        # CIT and PIT are declared per legal entity: their figures cover one company, so must their options.
        both = (self.env.company | self.company_data_2['company']).ids
        for xmlid in ('l10n_vn_tt99_tax.cit_final_report', 'l10n_vn_tt99_tax.cit_temporary_report',
                      'l10n_vn_tt99_tax.pit_report'):
            report = self.env.ref(xmlid).with_context(allowed_company_ids=both)
            options = self._generate_options(report, '2026-01-01', '2026-03-31')
            self.assertEqual(len(report.get_report_company_ids(options)), 1, xmlid)
