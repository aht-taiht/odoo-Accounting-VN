from odoo import models


class L10nVnTT99SalesBookHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s07_sales_book.handler'
    _inherit = 'account.report.handler'
    _description = 'S07-Sales Book Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'out_invoice',
        })
