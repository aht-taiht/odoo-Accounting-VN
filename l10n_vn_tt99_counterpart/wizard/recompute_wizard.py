# -*- coding: utf-8 -*-
from odoo import _, fields, models


class CounterpartRecomputeWizard(models.TransientModel):
    """Tinh lai tai khoan doi ung cho but toan posted theo khoang ngay / cong ty."""

    _name = 'l10n_vn_tt99.counterpart.recompute.wizard'
    _description = 'Tinh lai tai khoan doi ung'

    date_from = fields.Date(string='Tu ngay')
    date_to = fields.Date(string='Den ngay')
    company_id = fields.Many2one(
        'res.company', string='Cong ty', required=True,
        default=lambda self: self.env.company)

    def action_recompute(self):
        self.ensure_one()
        domain = [
            ('state', '=', 'posted'),
            ('company_id', '=', self.company_id.id),
        ]
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        count = self.env['account.move']._recompute_counterpart_pairs(domain)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'message': _('Da tinh lai doi ung cho %s but toan.', count),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
