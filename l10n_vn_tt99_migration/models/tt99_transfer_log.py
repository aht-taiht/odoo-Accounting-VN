from odoo import fields, models


class TT99TransferLog(models.Model):
    """One TT99 balance transfer (TT 99/2025/TT-BTC Đ29-30) per company and account pair.

    The unique constraint is what stops a second transfer of the same balance.
    """
    _name = 'l10n_vn_tt99.transfer.log'
    _description = 'TT99 balance transfer'
    _order = 'id desc'

    company_id = fields.Many2one('res.company', required=True, readonly=True)
    source_account_id = fields.Many2one('account.account', required=True, readonly=True)
    target_account_id = fields.Many2one('account.account', required=True, readonly=True)
    amount = fields.Monetary(readonly=True, currency_field='currency_id')
    currency_id = fields.Many2one(related='company_id.currency_id')
    move_id = fields.Many2one('account.move', readonly=True, ondelete='set null')

    _unique_pair = models.Constraint(
        'unique(company_id, source_account_id, target_account_id)',
        'This account pair has already been transferred for this company.',
    )
