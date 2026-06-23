# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class TT99MigrationWizard(models.TransientModel):
    _name = 'l10n_vn_tt99.migration.wizard'
    _description = 'Migration Wizard for TT99 Balance Transfer'

    transfer_3388_to_332 = fields.Boolean('Chuyen 3388 -> 332 (Co tuc)', default=True)
    transfer_2413_to_2414 = fields.Boolean('Chuyen 2413 -> 2414 (Nang cap TSCD)', default=True)
    transfer_441_to_4118 = fields.Boolean('Chuyen 441 -> 4118 (Von khac)', default=True)
    transfer_466_to_4118 = fields.Boolean('Chuyen 466 -> 4118 (Von khac)', default=True)
    notes = fields.Text('Ghi chu', readonly=True)
    message = fields.Text('Thong bao', readonly=True)

    def action_preview(self):
        """Preview affected accounts before transfer."""
        env = self.env
        msg = "=== PREVIEW CHUYEN DOI SO DU TT99 ===\n\n"
        for code in ['3388', '2413', '441', '466']:
            # Use exact match (=) to avoid matching sub-accounts
            acc = env['account.account'].search([('code', '=', code)], limit=1)
            if acc:
                msg += "- TK %s: %s -> So du: %s\n" % (code, acc.name, acc.balance)
        self.message = msg
        return {
            'type': 'ir.actions.act_window',
            'name': 'TT99 Migration',
            'view_mode': 'form',
            'target': 'new',
            'res_model': 'l10n_vn_tt99.migration.wizard',
            'res_id': self.id,
        }

    def action_execute(self):
        """Execute balance transfer."""
        env = self.env
        msg = "=== DA THUC HIEN CHUYEN DOI ===\n\n"
        transfers = [
            (self.transfer_3388_to_332, '3388', '332'),
            (self.transfer_2413_to_2414, '2413', '2414'),
            (self.transfer_441_to_4118, '441', '4118'),
            (self.transfer_466_to_4118, '466', '4118'),
        ]
        for transfer, code, target in transfers:
            if transfer:
                # Use exact match (=) instead of =like to avoid matching sub-accounts
                old_acc = env['account.account'].search([('code', '=', code)], limit=1)
                new_acc = env['account.account'].search([('code', '=', str(target))], limit=1)
                if old_acc and new_acc:
                    bal = old_acc.balance
                    if bal:
                        journal = env['account.journal'].search([('type', '=', 'general')], limit=1)
                        move = env['account.move'].create({
                            'journal_id': journal.id,
                            'date': fields.Date.today(),
                            'ref': 'Chuyen %s -> %s (TT99)' % (code, target),
                            'line_ids': [
                                (0, 0, {
                                    'account_id': old_acc.id,
                                    'debit': bal if bal > 0 else 0,
                                    'credit': abs(bal) if bal < 0 else 0,
                                    'name': 'Chuyen %s -> %s' % (code, target),
                                }),
                                (0, 0, {
                                    'account_id': new_acc.id,
                                    'credit': bal if bal > 0 else 0,
                                    'debit': abs(bal) if bal < 0 else 0,
                                    'name': 'Chuyen %s -> %s' % (code, target),
                                }),
                            ],
                        })
                        move.action_post()
                        old_acc.active = False
                        msg += "- Da chuyen TK %s sang %s: %s\n" % (code, target, bal)
        self.message = msg + "\n=== HOAN TAT ==="
        self.notes = "Migration completed successfully"
        return {
            'type': 'ir.actions.act_window',
            'name': 'TT99 Migration',
            'view_mode': 'form',
            'target': 'new',
            'res_model': 'l10n_vn_tt99.migration.wizard',
            'res_id': self.id,
        }
