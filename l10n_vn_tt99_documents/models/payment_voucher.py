from odoo import api, models, fields, _
from odoo.exceptions import UserError


class AccountPaymentTT99(models.Model):
    _inherit = 'account.payment'

    tt99_voucher_number = fields.Char('So chung tu TT99', index=True, copy=False)
    tt99_voucher_date = fields.Date('Ngay chung tu')
    tt99_voucher_reason = fields.Text('Noi dung', default='Thanh toan')
    tt99_voucher_prepared_by = fields.Many2one('res.users', string='Nguoi lap', default=lambda self: self.env.user)
    tt99_voucher_approver = fields.Many2one('res.users', string='Nguoi duyet')
    tt99_voucher_attached = fields.Char('Kem theo')

    def _get_sequence_code(self):
        """Return the sequence code based on payment type."""
        self.ensure_one()
        return 'l10n_vn_tt99.receipt_voucher' if self.payment_type == 'inbound' else 'l10n_vn_tt99.payment_voucher'

    def _get_next_sequence_number(self):
        """Get next sequence number with proper error handling."""
        self.ensure_one()
        sequence_code = self._get_sequence_code()
        try:
            sequence = self.env['ir.sequence'].search([
                ('code', '=', sequence_code),
                ('company_id', 'in', [self.company_id.id, False]),
            ], limit=1)
            if not sequence:
                # Create a default sequence if it doesn't exist
                sequence = self._create_default_sequence(sequence_code)
            return sequence.next_by_id()
        except Exception as e:
            raise UserError(_(
                'Khong the tao so chung tu: Khong tim thay day chuyen %(code)s. '
                'Vui long kiem tra cau hinh he thong.',
                code=sequence_code,
            )) from e

    def _create_default_sequence(self, sequence_code):
        """Create a default sequence for the given code."""
        sequence_data = {
            'name': _('Sequence %(code)s', code=sequence_code),
            'code': sequence_code,
            'implementation': 'no_gap',
            'prefix': '',
            'padding': 6,
            'company_id': self.company_id.id,
        }
        return self.env['ir.sequence'].create(sequence_data)

    @api.model_create_multi
    def create(self, vals_list):
        """Auto-assign voucher number from sequence if not provided."""
        default_type = self.default_get(['payment_type']).get('payment_type')
        for vals in vals_list:
            if not vals.get('tt99_voucher_number'):
                # Phiếu thu (01-TT) for money in, phiếu chi (02-TT) for money out; an unset type is the field default.
                payment_type = vals.get('payment_type') or default_type
                sequence_code = 'l10n_vn_tt99.receipt_voucher' if payment_type == 'inbound' else 'l10n_vn_tt99.payment_voucher'
                number = self.env['ir.sequence'].next_by_code(sequence_code)
                if not number:
                    raise UserError(_("Thiếu dãy số chứng từ %(code)s.", code=sequence_code))
                vals['tt99_voucher_number'] = number
            if not vals.get('tt99_voucher_date'):
                vals['tt99_voucher_date'] = fields.Date.context_today(self)
        return super().create(vals_list)
