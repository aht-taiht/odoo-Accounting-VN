from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDocumentsTranslations(TransactionCase):
    """The documents are in English in the store and in Vietnamese, with accents, for Vietnamese users."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('vi_VN')
        cls.env['ir.module.module']._load_module_terms(['l10n_vn_tt99_documents'], ['vi_VN'])

    def test_report_names(self):
        names = {
            'action_report_receipt_voucher': 'In phiếu thu (01-TT)',
            'action_report_payment_voucher': 'In phiếu chi (02-TT)',
            'action_report_warehouse_slip_in': 'In phiếu nhập kho (01-VT)',
            'action_report_warehouse_slip_out': 'In phiếu xuất kho (02-VT)',
            'action_report_payroll_sheet': 'In bảng thanh toán tiền lương (01-LDTL)',
        }
        for xmlid, vietnamese in names.items():
            report = self.env.ref(f'l10n_vn_tt99_documents.{xmlid}')
            self.assertNotEqual(report.with_context(lang='en_US').name, vietnamese)
            self.assertEqual(report.with_context(lang='vi_VN').name, vietnamese, xmlid)

    def test_field_labels(self):
        sheet = self.env['l10n_vn_tt99.payroll_sheet'].with_context(lang='vi_VN')
        self.assertEqual(sheet._fields['month']._description_string(sheet.env), 'Tháng/năm')
        self.assertEqual(sheet._fields['department_id']._description_string(sheet.env), 'Phòng ban')

    def test_the_printed_voucher_is_in_vietnamese(self):
        payment = self.env['account.payment'].create({
            'partner_type': 'customer', 'partner_id': self.env['res.partner'].create({'name': 'Khách'}).id, 'amount': 5})
        html, _fmt = self.env['ir.actions.report'].with_context(lang='vi_VN')._render_qweb_html(
            'l10n_vn_tt99_documents.action_report_receipt_voucher', payment.ids)
        html = html.decode() if isinstance(html, bytes) else html
        self.assertIn('PHIẾU THU', html)
        self.assertIn('Kế toán trưởng', html)
