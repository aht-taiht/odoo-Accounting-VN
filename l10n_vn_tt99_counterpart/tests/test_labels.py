import importlib.util
import os

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestCounterpartLabels(AccountTestInvoicingCommon):
    """Tên nhóm mặc định có dấu (cả trên DB đã cài), và cặp đối ứng hiện số hiệu TK Nợ/Có."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country('vn')
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company

    def _migrate(self, version):
        path = os.path.join(os.path.dirname(__file__), '..', 'migrations', version, 'post-migrate.py')
        spec = importlib.util.spec_from_file_location(f'vn_counterpart_{version}', path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, '19.0.1.0.2')

    def test_migration_adds_diacritics_to_default_group_names(self):
        cash = self.env.ref('l10n_vn_tt99_counterpart.tag_cash')
        bank = self.env.ref('l10n_vn_tt99_counterpart.tag_bank')
        cash.name = 'Tien mat'
        bank.name = 'Ngân hàng của chúng tôi'  # đổi tay: giữ nguyên
        self._migrate('19.0.1.0.3')
        self.assertEqual(cash.name, 'Tiền mặt')
        self.assertEqual(bank.name, 'Ngân hàng của chúng tôi')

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
