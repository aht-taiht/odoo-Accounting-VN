# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    self_deduction = fields.Float(
        string='Self Deduction (VND/month)',
        config_parameter='l10n_vn_pit.self_deduction',
        default=15_500_000,
    )
    dependent_deduction = fields.Float(
        string='Dependent Deduction (VND/month)',
        config_parameter='l10n_vn_pit.dependent_deduction',
        default=6_200_000,
    )
