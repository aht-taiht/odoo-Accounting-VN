from odoo import Command
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestVoucherRender(TransactionCase):
    """The documents print and carry the number of their own series (receipt / payment, in / out)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.product'].create({'name': 'TT99 material', 'is_storable': True})
        cls.partner = cls.env['res.partner'].create({'name': 'TT99 customer'})

    def _html(self, report_xmlid, records):
        html, _fmt = self.env['ir.actions.report']._render_qweb_html(report_xmlid, records.ids)
        return html.decode() if isinstance(html, bytes) else html

    def _picking(self, picking_type_xmlid, source_xmlid, dest_xmlid, qty=3.0):
        source, dest = self.env.ref(source_xmlid), self.env.ref(dest_xmlid)
        return self.env['stock.picking'].create({
            'picking_type_id': self.env.ref(picking_type_xmlid).id,
            'location_id': source.id, 'location_dest_id': dest.id,
            'move_ids': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': qty, 'quantity': qty,
                'location_id': source.id, 'location_dest_id': dest.id,
            })],
        })

    def _incoming(self):
        return self._picking('stock.picking_type_in', 'stock.stock_location_suppliers', 'stock.stock_location_stock')

    def _outgoing(self):
        return self._picking('stock.picking_type_out', 'stock.stock_location_stock', 'stock.stock_location_customers')

    def _receipt(self):
        return self.env['account.payment'].create({
            'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1_250_000})

    def test_receipt_voucher_renders(self):
        payment = self._receipt()
        html = self._html('l10n_vn_tt99_documents.action_report_receipt_voucher', payment)
        self.assertIn(payment.currency_id.amount_to_text(payment.amount), html)
        self.assertIn('RECEIPT VOUCHER', html)

    def test_receipt_voucher_carries_the_content_of_form_01_tt(self):
        """Appendix I of TT99, form 01-TT: name and address of the unit, book and number, name and address of the payer,
        reason, amount in figures and in words, attached documents; signed by the director, the chief accountant, the
        payer, the preparer and the cashier."""
        self.partner.write({'street': '12 Le Loi', 'city': 'Hue'})
        payment = self._receipt()
        html = self._html('l10n_vn_tt99_documents.action_report_receipt_voucher', payment)
        for text in (payment.company_id.name, 'TT99 customer', '12 Le Loi', 'Book No.', '99/2025/TT-BTC',
                     'Director', 'Chief accountant', 'Payer', 'Prepared by', 'Cashier'):
            self.assertIn(text, html)

    def test_payment_voucher_carries_the_content_of_form_02_tt(self):
        self.partner.write({'street': '7 Tran Phu', 'city': 'Da Nang'})
        payment = self.env['account.payment'].create({
            'payment_type': 'outbound', 'partner_type': 'supplier', 'partner_id': self.partner.id, 'amount': 900_000})
        html = self._html('l10n_vn_tt99_documents.action_report_payment_voucher', payment)
        for text in (payment.company_id.name, 'TT99 customer', '7 Tran Phu', 'Book No.', '99/2025/TT-BTC',
                     'Director', 'Chief accountant', 'Cashier', 'Prepared by', 'Recipient'):
            self.assertIn(text, html)

    def test_payment_voucher_renders_amount_in_words(self):
        payment = self.env['account.payment'].create({
            'payment_type': 'outbound', 'partner_type': 'supplier', 'partner_id': self.partner.id, 'amount': 2_500_000})
        html = self._html('l10n_vn_tt99_documents.action_report_payment_voucher', payment)
        self.assertIn(payment.currency_id.amount_to_text(payment.amount), html)
        self.assertIn('PAYMENT VOUCHER', html)

    def test_warehouse_slip_in_renders(self):
        html = self._html('l10n_vn_tt99_documents.action_report_warehouse_slip_in', self._incoming())
        self.assertIn('3.00', html)
        self.assertIn('WAREHOUSE RECEIPT', html)

    def test_warehouse_slip_out_renders(self):
        html = self._html('l10n_vn_tt99_documents.action_report_warehouse_slip_out', self._outgoing())
        self.assertIn('3.00', html)
        self.assertIn('WAREHOUSE ISSUE', html)

    def test_slip_rows_have_as_many_cells_as_the_header(self):
        """The table of the slip: one cell per column title."""
        html = self._html('l10n_vn_tt99_documents.action_report_warehouse_slip_in', self._incoming())
        self.assertEqual(html.count('<th>'), 5)
        row = html[html.index('TT99 material') - 400:]
        row = row[row.rindex('<tr', 0, row.index('TT99 material')):row.index('</tr>', row.index('TT99 material'))]
        self.assertEqual(row.count('<td'), 5)

    def test_payroll_sheet_renders(self):
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({'name': 'BL-RENDER', 'month': '01/2026'})
        html = self._html('l10n_vn_tt99_documents.action_report_payroll_sheet', sheet)
        self.assertIn('PAYROLL SHEET', html)
        self.assertIn('01/2026', html)

    def test_payroll_sheet_form_number_is_written_with_its_letters(self):
        """Appendix I of TT99: the payroll sheet is form 01-LĐTL (the document numbers keep the ASCII prefix 01-LDTL)."""
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({'month': '03/2026'})
        html = self._html('l10n_vn_tt99_documents.action_report_payroll_sheet', sheet)
        self.assertIn('Form No.: 01-LĐTL', html)
        self.assertEqual(self.env.ref('l10n_vn_tt99_documents.action_report_payroll_sheet').name,
                         'Print Payroll Sheet (01-LĐTL)')

    def test_payroll_sheet_print_shows_its_number(self):
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({'month': '02/2026'})
        self.assertTrue(sheet.name)
        html = self._html('l10n_vn_tt99_documents.action_report_payroll_sheet', sheet)
        self.assertIn(sheet.name, html)

    @staticmethod
    def _first_cell_of_row(html, text):
        """The first cell of the table row that contains ``text``."""
        start = html.rindex('<tr', 0, html.index(text))
        cell = html.index('<td', start)
        return html[html.index('>', cell) + 1:html.index('</td>', cell)].strip()

    def test_payroll_sheet_rows_are_numbered(self):
        employee = self.env['hr.employee'].create({'name': 'Numbered Employee'})
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({
            'month': '03/2026', 'line_ids': [(0, 0, {'employee_id': employee.id, 'salary_base': 10})]})
        html = self._html('l10n_vn_tt99_documents.action_report_payroll_sheet', sheet)
        self.assertEqual(self._first_cell_of_row(html, 'Numbered Employee'), '1')

    def test_payroll_amounts_print_in_whole_dong(self):
        """The amounts of the payroll sheet are dong: 15,000,000, not the 15,000,000.0 of a bare float."""
        employee = self.env['hr.employee'].create({'name': 'Dong Employee'})
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].create({
            'month': '04/2026', 'line_ids': [(0, 0, {'employee_id': employee.id, 'salary_base': 15_000_000})]})
        html = self._html('l10n_vn_tt99_documents.action_report_payroll_sheet', sheet)
        self.assertIn('15,000,000', html)
        self.assertNotIn('15,000,000.0', html)
        self.assertNotIn('>0.0<', html)

    def test_slip_rows_are_numbered(self):
        html = self._html('l10n_vn_tt99_documents.action_report_warehouse_slip_in', self._incoming())
        self.assertEqual(self._first_cell_of_row(html, 'TT99 material'), '1')

    def test_incoming_picking_gets_receipt_number(self):
        picking = self._incoming()
        self.assertEqual(picking.tt99_slip_type, 'in')
        self.assertTrue(picking.tt99_slip_number.startswith('01-VT-'), picking.tt99_slip_number)

    def test_outgoing_picking_gets_issue_number(self):
        picking = self._outgoing()
        self.assertEqual(picking.tt99_slip_type, 'out')
        self.assertTrue(picking.tt99_slip_number.startswith('02-VT-'), picking.tt99_slip_number)

    def test_picking_type_from_context_sets_slip_type(self):
        # Odoo's forms pass the operation type as default_picking_type_id, not in vals.
        out_type = self.env.ref('stock.picking_type_out')
        picking = self.env['stock.picking'].with_context(default_picking_type_id=out_type.id).create({
            'location_id': self.env.ref('stock.stock_location_stock').id,
            'location_dest_id': self.env.ref('stock.stock_location_customers').id,
        })
        self.assertEqual(picking.tt99_slip_type, 'out')
        self.assertTrue(picking.tt99_slip_number.startswith('02-VT-'), picking.tt99_slip_number)

    def test_inbound_payment_gets_receipt_voucher_number(self):
        payment = self._receipt()
        self.assertEqual(payment.payment_type, 'inbound')
        self.assertTrue(payment.tt99_voucher_number.startswith('01-TT-'), payment.tt99_voucher_number)

    def test_outbound_payment_gets_payment_voucher_number(self):
        payment = self.env['account.payment'].create({
            'payment_type': 'outbound', 'partner_type': 'supplier', 'partner_id': self.partner.id, 'amount': 10})
        self.assertTrue(payment.tt99_voucher_number.startswith('02-TT-'), payment.tt99_voucher_number)


@tagged('post_install', '-at_install')
class TestVoucherSecondCompany(AccountTestInvoicingCommon):
    """Numbering works in every company, not only the one the module was installed in."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_2_data = cls.setup_other_company()
        cls.company_2 = cls.company_2_data['company']

    def test_picking_in_second_company_is_numbered(self):
        ptype = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming'), ('company_id', '=', self.company_2.id)], limit=1)
        self.assertTrue(ptype, 'stock creates a warehouse for the new company')
        picking = self.env['stock.picking'].with_company(self.company_2).create({
            'picking_type_id': ptype.id,
            'location_id': ptype.default_location_src_id.id or self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': ptype.default_location_dest_id.id,
        })
        self.assertTrue(picking.tt99_slip_number and picking.tt99_slip_number.startswith('01-VT-'),
                        picking.tt99_slip_number)

    def test_payment_in_second_company_is_numbered(self):
        payment = self.env['account.payment'].with_company(self.company_2).create({
            'partner_type': 'customer', 'partner_id': self.partner_a.id, 'amount': 1_000_000,
            'journal_id': self.company_2_data['default_journal_bank'].id,
        })
        self.assertTrue(payment.tt99_voucher_number and payment.tt99_voucher_number.startswith('01-TT-'),
                        payment.tt99_voucher_number)
