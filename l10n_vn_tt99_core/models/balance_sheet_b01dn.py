from odoo import models, fields


class L10nVnTT99BalanceSheetHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.balance_sheet.handler'
    _inherit = 'account.report.handler'
    _description = 'B01-DN Balance Sheet Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',  # All move types for BCTC
        })
