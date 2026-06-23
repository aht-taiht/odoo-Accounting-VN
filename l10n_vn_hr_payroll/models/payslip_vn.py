from odoo import api, fields, models

class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    l10n_vn_pit_amount = fields.Float(
        string='PIT Amount',
        compute='_compute_l10n_vn_pit',
        store=True,
    )
    l10n_vn_social_insurance = fields.Float(
        string='Social Insurance (BHXH)',
        compute='_compute_insurance',
        store=True,
    )
    l10n_vn_health_insurance = fields.Float(
        string='Health Insurance (BHYT)',
        compute='_compute_insurance',
        store=True,
    )
    l10n_vn_unemployment_insurance = fields.Float(
        string='Unemployment Insurance (BHTN)',
        compute='_compute_insurance',
        store=True,
    )

    @api.depends('line_ids.code', 'line_ids.amount')
    def _compute_l10n_vn_pit(self):
        for slip in self:
            pit_line = slip.line_ids.filtered(lambda l: l.code == 'PIT')
            slip.l10n_vn_pit_amount = abs(pit_line.amount) if pit_line else 0.0

    @api.depends('line_ids.code', 'line_ids.amount')
    def _compute_insurance(self):
        for slip in self:
            bhxh_line = slip.line_ids.filtered(lambda l: l.code == 'BHXH')
            bhyt_line = slip.line_ids.filtered(lambda l: l.code == 'BHYT')
            bhtn_line = slip.line_ids.filtered(lambda l: l.code == 'BHTN')
            slip.l10n_vn_social_insurance = abs(bhxh_line.amount) if bhxh_line else 0.0
            slip.l10n_vn_health_insurance = abs(bhyt_line.amount) if bhyt_line else 0.0
            slip.l10n_vn_unemployment_insurance = abs(bhtn_line.amount) if bhtn_line else 0.0