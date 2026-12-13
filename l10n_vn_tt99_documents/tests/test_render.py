from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestVoucherRender(TransactionCase):
    """Chứng từ in được trên Odoo 19 và mang số của đúng chuỗi (thu/chi, nhập/xuất)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.product'].create({'name': 'Vật tư TT99', 'is_storable': True})
        cls.partner = cls.env['res.partner'].create({'name': 'Khách TT99'})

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
        # payment_type left to its default (inbound)
        return self.env['account.payment'].create({
            'partner_type': 'customer', 'partner_id': self.partner.id, 'amount': 1_250_000})

    def test_receipt_voucher_renders(self):
        payment = self._receipt()
        html = self._html('l10n_vn_tt99_documents.action_report_receipt_voucher', payment)
        self.assertIn(payment.currency_id.amount_to_text(payment.amount), html, 'số tiền bằng chữ')

    def test_payment_voucher_renders_amount_in_words(self):
        payment = self.env['account.payment'].create({
            'payment_type': 'outbound', 'partner_type': 'supplier', 'partner_id': self.partner.id, 'amount': 2_500_000})
        html = self._html('l10n_vn_tt99_documents.action_report_payment_voucher', payment)
        self.assertIn(payment.currency_id.amount_to_text(payment.amount), html, 'số tiền bằng chữ')

    def test_warehouse_slip_in_renders(self):
        html = self._html('l10n_vn_tt99_documents.action_report_warehouse_slip_in', self._incoming())
        self.assertIn('3.00', html)

    def test_warehouse_slip_out_renders(self):
        html = self._html('l10n_vn_tt99_documents.action_report_warehouse_slip_out', self._outgoing())
        self.assertIn('3.00', html)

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

    def test_migration_renames_duplicate_names(self):
        """Names duplicated while the unique constraint was not enforced get a suffix, so it can be added."""
        import importlib.util, os
        cr = self.env.cr
        cr.execute("ALTER TABLE l10n_vn_tt99_payroll_sheet DROP CONSTRAINT IF EXISTS l10n_vn_tt99_payroll_sheet_name_uniq")
        first = self.env['l10n_vn_tt99.payroll_sheet'].create({'name': 'DUP/001', 'month': '01/2025'})
        second = self.env['l10n_vn_tt99.payroll_sheet'].create({'name': 'DUP/002', 'month': '02/2025'})
        self.env.flush_all()
        cr.execute("UPDATE l10n_vn_tt99_payroll_sheet SET name = 'DUP/001' WHERE id = %s", (second.id,))
        path = os.path.join(os.path.dirname(__file__), '..', 'migrations', '19.0.1.0.3', 'pre-migrate.py')
        spec = importlib.util.spec_from_file_location('vn_docs_dedupe', path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(cr, '19.0.1.0.2')
        (first | second).invalidate_recordset(['name'])
        self.assertEqual(first.name, 'DUP/001')
        self.assertEqual(second.name, f'DUP/001 ({second.id})')

    def test_inbound_payment_gets_receipt_voucher_number(self):
        payment = self._receipt()
        self.assertEqual(payment.payment_type, 'inbound')
        self.assertTrue(payment.tt99_voucher_number.startswith('01-TT-'), payment.tt99_voucher_number)


from odoo.addons.account.tests.common import AccountTestInvoicingCommon  # noqa: E402


@tagged('post_install', '-at_install')
class TestVoucherSecondCompany(AccountTestInvoicingCommon):
    """Numbering works in every company, not only the one the module was installed in."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_2_data = cls.setup_other_company()
        cls.company_2 = cls.company_2_data['company']
        cls.product = cls.env['product.product'].create({'name': 'Vật tư công ty 2', 'is_storable': True})

    def test_picking_in_second_company_is_numbered(self):
        Picking = self.env['stock.picking'].with_company(self.company_2)
        ptype = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming'), ('company_id', '=', self.company_2.id)], limit=1)
        self.assertTrue(ptype, 'stock creates a warehouse for the new company')
        picking = Picking.create({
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
