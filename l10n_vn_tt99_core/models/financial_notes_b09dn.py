from odoo import models, fields


class L10nVnTT99FinancialNotesHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.financial_notes.handler'
    _inherit = 'account.report.handler'
    _description = 'B09-DN Financial Notes Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',  # All move types for BCTC
        })
