from odoo import api, models, fields, _
from odoo.exceptions import UserError


class StockPickingTT99(models.Model):
    _inherit = 'stock.picking'

    tt99_slip_type = fields.Selection([
        ('in', 'Phieu nhap kho'),
        ('out', 'Phieu xuat kho'),
    ], string='Loai phieu', default='in')
    tt99_slip_number = fields.Char('So phieu', index=True, copy=False)
    tt99_slip_date = fields.Date('Ngay phieu')
    tt99_slip_reason = fields.Text('Noi dung')
    tt99_slip_prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    tt99_slip_approver = fields.Many2one('res.users', string='Nguoi duyet')

    def _get_sequence_code(self):
        """Return the sequence code based on slip type."""
        self.ensure_one()
        return 'l10n_vn_tt99.warehouse_in' if self.tt99_slip_type == 'in' else 'l10n_vn_tt99.warehouse_out'

    @api.model
    def _l10n_vn_slip_type(self, vals):
        """Slip type for new picking values: given, else from the operation type, else the field default."""
        if vals.get('tt99_slip_type'):
            return vals['tt99_slip_type']
        code = self.env['stock.picking.type'].browse(vals.get('picking_type_id')).code
        if code == 'incoming':
            return 'in'
        if code == 'outgoing':
            return 'out'
        return self.default_get(['tt99_slip_type']).get('tt99_slip_type') or 'in'

    @api.model_create_multi
    def create(self, vals_list):
        """Number the slip from the sequence of its own type (phiếu nhập 01-VT, phiếu xuất 02-VT)."""
        for vals in vals_list:
            vals['tt99_slip_type'] = self._l10n_vn_slip_type(vals)
            if not vals.get('tt99_slip_number'):
                sequence_code = 'l10n_vn_tt99.warehouse_in' if vals['tt99_slip_type'] == 'in' else 'l10n_vn_tt99.warehouse_out'
                number = self.env['ir.sequence'].next_by_code(sequence_code)
                if not number:
                    raise UserError(_("Thiếu dãy số chứng từ %(code)s.", code=sequence_code))
                vals['tt99_slip_number'] = number
            if not vals.get('tt99_slip_date'):
                vals['tt99_slip_date'] = fields.Date.context_today(self)
        return super().create(vals_list)
