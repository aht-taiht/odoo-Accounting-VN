from odoo import models


class L10nVnTT99ReceivableHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s10_receivable.handler'
    _inherit = 'account.report.handler'
    _description = 'S10-Receivable Ledger Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })
