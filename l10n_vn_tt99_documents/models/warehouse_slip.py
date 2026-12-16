from odoo import api, fields, models

from .numbering import forbid_renumbering, forbid_supplied_number, next_document_number, without_forged_defaults


class StockPickingTT99(models.Model):
    _inherit = 'stock.picking'

    tt99_slip_type = fields.Selection([
        ('in', 'Warehouse receipt'),
        ('out', 'Warehouse issue'),
    ], string='Slip type', default='in')
    tt99_slip_number = fields.Char('Slip number', index=True, copy=False)
    tt99_slip_date = fields.Date('Slip date')
    tt99_slip_reason = fields.Text('Reason')
    tt99_slip_prepared_by = fields.Many2one('res.users', string='Prepared by', default=lambda self: self.env.user)
    tt99_slip_approver = fields.Many2one('res.users', string='Approver')

    _tt99_slip_number_uniq = models.Constraint(
        'unique(company_id, tt99_slip_number)', 'The slip number must be unique in each company.')

    @api.model
    def _l10n_vn_slip_type(self, vals):
        """Slip type for new picking values: given, else from the operation type, else the field default."""
        if vals.get('tt99_slip_type'):
            return vals['tt99_slip_type']
        type_id = vals.get('picking_type_id') or self.env.context.get('default_picking_type_id')
        code = self.env['stock.picking.type'].browse(type_id).code
        if code == 'incoming':
            return 'in'
        if code == 'outgoing':
            return 'out'
        return self.default_get(['tt99_slip_type']).get('tt99_slip_type') or 'in'

    @api.model_create_multi
    def create(self, vals_list):
        """Number the slip from the series of its own type (receipt 01-VT, issue 02-VT)."""
        self = without_forged_defaults(self, 'tt99_slip_number')
        forbid_supplied_number(self.env, vals_list, 'tt99_slip_number')
        for vals in vals_list:
            vals['tt99_slip_type'] = self._l10n_vn_slip_type(vals)
            if not vals.get('tt99_slip_date'):
                vals['tt99_slip_date'] = fields.Date.context_today(self)
        pickings = super().create(vals_list)
        # Numbered once created, so the sequence is the picking's own company's.
        for picking in pickings.filtered(lambda p: not p.tt99_slip_number):
            code = 'l10n_vn_tt99.warehouse_in' if picking.tt99_slip_type == 'in' else 'l10n_vn_tt99.warehouse_out'
            # the sequence numbers the slip, whoever creates it: not a change made by the user
            picking.sudo().tt99_slip_number = next_document_number(self.env, code, picking.company_id)
        return pickings

    def write(self, vals):
        forbid_renumbering(self, vals, 'tt99_slip_number')
        return super().write(vals)
