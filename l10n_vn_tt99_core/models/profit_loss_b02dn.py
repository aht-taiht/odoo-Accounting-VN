from odoo import models, fields


class L10nVnTT99ProfitLossHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.profit_loss.handler'
    _inherit = 'account.report.handler'
    _description = 'B02-DN Profit and Loss Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',  # All move types for BCTC
        })
