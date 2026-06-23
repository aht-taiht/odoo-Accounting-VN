from odoo import api, models, fields, _
from odoo.exceptions import UserError


class StockPickingTT99(models.Model):
    _inherit = 'stock.picking'

    tt99_slip_type = fields.Selection([
        ('in', _('Phieu nhap kho')),
        ('out', _('Phieu xuat kho')),
    ], string=_('Loai phieu'), default='in')
    tt99_slip_number = fields.Char(_('So phieu'), index=True, copy=False)
    tt99_slip_date = fields.Date(_('Ngay phieu'))
    tt99_slip_reason = fields.Text(_('Noi dung'))
    tt99_slip_prepared_by = fields.Many2one('res.users', string=_('Nguoi lap'), default=lambda self: self.env.user)
    tt99_slip_approver = fields.Many2one('res.users', string=_('Nguoi duyet'))

    def _get_sequence_code(self):
        """Return the sequence code based on slip type."""
        self.ensure_one()
        return 'l10n_vn_tt99.warehouse_in' if self.tt99_slip_type == 'in' else 'l10n_vn_tt99.warehouse_out'

    @api.model_create_multi
    def create(self, vals_list):
        """Auto-assign slip number from sequence if not provided."""
        for vals in vals_list:
            if not vals.get('tt99_slip_number'):
                sequence_code = 'l10n_vn_tt99.warehouse_in' if vals.get('tt99_slip_type') == 'in' else 'l10n_vn_tt99.warehouse_out'
                try:
                    vals['tt99_slip_number'] = self.env['ir.sequence'].next_by_code(sequence_code)
                except Exception:
                    # Fallback if sequence not found
                    slip_type_label = 'Nhap' if vals.get('tt99_slip_type') == 'in' else 'Xuat'
                    vals['tt99_slip_number'] = f'PK-{slip_type_label}-{fields.Date.today().strftime("%Y%m%d%H%M%S")}'
            if not vals.get('tt99_slip_date'):
                vals['tt99_slip_date'] = fields.Date.today()
        return super().create(vals_list)
