from odoo import api, SUPERUSER_ID, fields, models
from . import wizard


def migrate(cr, version):
    """Empty migrate function - we use hooks instead"""
    pass


def post_init_hook(cr, registry):
    """Post-install hook to transfer balances for TT99 compliance."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    _transfer_dividend_balances(cr, registry)
    _transfer_tscd_repair(cr, registry)
    _transfer_vxdcb_to_balances(cr, registry)


def _transfer_dividend_balances(cr, registry):
    """Transfer 3388 -> 332 (Co tuc)"""
    env = api.Environment(cr, SUPERUSER_ID, {})
    old_acc = env['account.account'].search([('code', '=like', '3388%')])
    if old_acc:
        old_acc.write({
            'code': '3388',
            'name': old_acc.name + ' (Da chuyen sang 332)',
            'active': False,
        })
    new_acc = env['account.account'].search([('code', '=', '332')])
    if new_acc and old_acc:
        bal = new_acc.balance
        if bal:
            move = env['account.move'].create({
                'journal_id': env['account.journal'].search([('type', '=', 'general')], limit=1).id,
                'date': env.context.get('date', fields.Date.today()),
                'ref': 'Chuyen so du 3388 -> 332 (TT99)',
                'line_ids': [
                    (0, 0, {
                        'account_id': old_acc.id,
                        'debit': bal if bal > 0 else 0,
                        'credit': abs(bal) if bal < 0 else 0,
                        'name': 'Chuyen so du 3388 -> 332',
                    }),
                    (0, 0, {
                        'account_id': new_acc.id,
                        'credit': bal if bal > 0 else 0,
                        'debit': abs(bal) if bal < 0 else 0,
                        'name': 'Chuyen so du 3388 -> 332',
                    }),
                ],
            })
            move.action_post()


def _transfer_tscd_repair(cr, registry):
    """Transfer 2413 -> 2414 (Nang cap TSCD)"""
    env = api.Environment(cr, SUPERUSER_ID, {})
    old_acc = env['account.account'].search([('code', '=like', '2413%')])
    if old_acc:
        old_acc.write({
            'code': '2413',
            'name': old_acc.name + ' (Da chuyen sang 2414)',
            'active': False,
        })
    new_acc = env['account.account'].search([('code', '=', '2414')])
    if new_acc and old_acc:
        bal = new_acc.balance
        if bal:
            move = env['account.move'].create({
                'journal_id': env['account.journal'].search([('type', '=', 'general')], limit=1).id,
                'date': env.context.get('date', fields.Date.today()),
                'ref': 'Chuyen so du 2413 -> 2414 (TT99)',
                'line_ids': [
                    (0, 0, {
                        'account_id': old_acc.id,
                        'debit': bal if bal > 0 else 0,
                        'credit': abs(bal) if bal < 0 else 0,
                        'name': 'Chuyen so du 2413 -> 2414',
                    }),
                    (0, 0, {
                        'account_id': new_acc.id,
                        'credit': bal if bal > 0 else 0,
                        'debit': abs(bal) if bal < 0 else 0,
                        'name': 'Chuyen so du 2413 -> 2414',
                    }),
                ],
            })
            move.action_post()


def _transfer_vxdcb_to_balances(cr, registry):
    """Transfer 441, 466 -> 4118 (Von khac)"""
    env = api.Environment(cr, SUPERUSER_ID, {})
    for code in ['441', '466']:
        old_acc = env['account.account'].search([('code', '=', code)])
        if old_acc:
            bal = old_acc.balance
            new_acc = env['account.account'].search([('code', '=', '4118')])
            if new_acc and bal:
                move = env['account.move'].create({
                    'journal_id': env['account.journal'].search([('type', '=', 'general')], limit=1).id,
                    'date': env.context.get('date', fields.Date.today()),
                    'ref': 'Chuyen ' + code + ' -> 4118 (TT99)',
                    'line_ids': [
                        (0, 0, {
                            'account_id': old_acc.id,
                            'debit': bal if bal > 0 else 0,
                            'credit': abs(bal) if bal < 0 else 0,
                            'name': 'Chuyen ' + code + ' -> 4118',
                        }),
                        (0, 0, {
                            'account_id': new_acc.id,
                            'credit': bal if bal > 0 else 0,
                            'debit': abs(bal) if bal < 0 else 0,
                            'name': 'Chuyen ' + code + ' -> 4118',
                        }),
                    ],
                })
                move.action_post()
            old_acc.active = False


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
            acc = env['account.account'].search([('code', '=like', code + '%')])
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
                old_acc = env['account.account'].search([('code', '=like', code + '%')])
                new_acc = env['account.account'].search([('code', '=', str(target))])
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
