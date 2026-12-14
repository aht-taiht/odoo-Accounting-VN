import importlib.util
import os

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestCounterpartLabels(AccountTestInvoicingCommon):
    """Tên nhóm mặc định có dấu (cả trên DB đã cài), và cặp đối ứng hiện số hiệu TK Nợ/Có."""

    @classmethod
    def setUpClass(cls, chart_template_ref='vn'):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.company = cls.env.company

    def test_pair_shows_account_codes(self):
        data = self.company_data
        move = self.env['account.move'].create({
            'journal_id': data['default_journal_misc'].id, 'date': '2026-03-10',
            'line_ids': [
                Command.create({'account_id': data['default_account_receivable'].id, 'debit': 100, 'name': 'x'}),
                Command.create({'account_id': data['default_account_revenue'].id, 'credit': 100, 'name': 'x'}),
            ],
        })
        move.action_post()
        pair = self.env['l10n_vn_tt99.counterpart.pair'].search([('move_id', '=', move.id)])
        self.assertEqual((pair.debit_account_code, pair.credit_account_code),
                         (data['default_account_receivable'].code, data['default_account_revenue'].code))
