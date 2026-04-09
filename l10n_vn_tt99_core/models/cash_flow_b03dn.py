from odoo import models, fields


class L10nVnTT99CashFlowHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.cash_flow.handler'
    _inherit = 'account.cash.flow.report.handler'
    _description = 'B03-DN Cash Flow Statement Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',  # All move types for BCTC
        })
