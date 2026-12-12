from odoo import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestTT99GroupAccess(AccountTestInvoicingCommon):
    """group_tt99_user must not widen what a user restricted by another group rule can see.

    Group rules on one model are OR-ed: a broad rule on group_tt99_user would let, for example, a
    salesman limited to his own invoice lines read every move line of the company.
    """

    def test_tt99_group_does_not_widen_restricted_move_lines(self):
        aml_model = self.env.ref('account.model_account_move_line')
        restricted = self.env['res.groups'].create({'name': 'Own invoice lines only'})
        self.env['ir.model.access'].create({
            'name': 'own lines read', 'model_id': aml_model.id, 'group_id': restricted.id, 'perm_read': True,
        })
        self.env['ir.rule'].create({
            'name': 'own invoice lines', 'model_id': aml_model.id,
            'domain_force': "[('move_id.invoice_user_id', '=', user.id)]",
            'groups': [Command.link(restricted.id)],
        })
        user_a = new_test_user(self.env, login='tt99_a', groups='base.group_user,l10n_vn_tt99_core.group_tt99_user')
        user_a.group_ids |= restricted
        user_b = new_test_user(self.env, login='tt99_b', groups='base.group_user')
        invoice_b = self._create_invoice_one_line(price_unit=100.0, invoice_user_id=user_b.id, post=True)

        lines = self.env['account.move.line'].with_user(user_a).search([('move_id', '=', invoice_b.id)])
        self.assertFalse(lines)
