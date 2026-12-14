from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestTT99MigrationMultiCompany(AccountTestInvoicingCommon):
    """Nhật ký chuyển số dư của công ty khác không lộ, và không mở được wizard chuyển cho công ty đó."""

    @classmethod
    def setUpClass(cls, chart_template_ref='vn'):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.company_a = cls.env.company
        cls.data_b = cls.setup_company_data('TT99 Migration Company B', chart_template='vn')
        cls.company_b = cls.data_b['company']
        cls.user_a = new_test_user(
            cls.env, login='tt99_migration_user_a', groups='account.group_account_manager',
            company_id=cls.company_a.id, company_ids=[Command.set(cls.company_a.ids)])

    def _as_user_a(self, model):
        return self.env[model].with_user(self.user_a).with_context(allowed_company_ids=self.company_a.ids)

    def test_transfer_log_of_another_company_is_hidden(self):
        log_b = self.env['l10n_vn_tt99.transfer.log'].create({
            'company_id': self.company_b.id,
            'source_account_id': self.data_b['default_account_receivable'].id,
            'target_account_id': self.data_b['default_account_revenue'].id,
            'amount': 100,
        })
        self.assertFalse(self._as_user_a('l10n_vn_tt99.transfer.log').search([('id', '=', log_b.id)]))

    def test_wizard_for_another_company_is_refused(self):
        with self.assertRaises(AccessError):
            self._as_user_a('l10n_vn_tt99.migration.wizard').create({'company_id': self.company_b.id})
