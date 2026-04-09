from odoo import models, fields


class L10nVnTT99Form01AGTGTHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.form_01a_gtgt.handler'
    _inherit = ['l10n_vn.tax.report.handler']
    _description = '01A/GTGT VAT Report Handler for direct method'

    def _custom_options_initializer(self, report, options, previous_options):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })
