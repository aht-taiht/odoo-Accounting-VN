from odoo import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestCounterpartInvoicingUser(AccountTestInvoicingCommon):
    """Người chỉ có quyền Invoicing (xuất hoá đơn) vẫn ghi sổ được: cặp đối ứng được tạo ngầm, không đòi quyền đọc
    nhóm tài khoản hay quy tắc đối ứng."""

    @classmethod
    def setUpClass(cls, chart_template_ref='vn'):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.billing = new_test_user(
            cls.env, login='tt99_billing_user', groups='account.group_account_invoice',
            company_id=cls.env.company.id, company_ids=[Command.set(cls.env.company.ids)])

    def _pairs(self, move):
        return self.env['l10n_vn_tt99.counterpart.pair'].sudo().search([('move_id', '=', move.id)])

    def test_invoicing_user_posts_resets_and_cancels_an_invoice(self):
        invoice = self.env['account.move'].with_user(self.billing).create({
            'move_type': 'out_invoice', 'partner_id': self.partner_a.id, 'invoice_date': '2026-03-10',
            'invoice_line_ids': [Command.create({
                'name': 'Service', 'quantity': 1, 'price_unit': 100.0, 'tax_ids': [Command.clear()]})],
        })
        invoice.action_post()
        self.assertEqual(invoice.state, 'posted')
        self.assertTrue(self._pairs(invoice))
        invoice.button_draft()
        self.assertFalse(self._pairs(invoice))
        invoice.button_cancel()
        self.assertEqual(invoice.state, 'cancel')
