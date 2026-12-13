# -*- coding: utf-8 -*-
from odoo import models, _


class L10nVnTT99GeneralJournalHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s03a_general_journal.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S03a-General Journal Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        domain = [('company_id', '=', self.env.company.id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        move_lines = self.env['account.move.line'].search(domain, order='date, move_id, id')
        
        for aml in move_lines:
            idx += 1
            lines.append((idx, {
                'id': f'aml~account.move.line~{aml.id}',
                'name': aml.name or aml.move_id.name or '',
                'level': 1,
                'columns': [
                    {'name': str(aml.date)},
                    {'name': aml.move_id.name or ''},
                    {'name': aml.counterpart_codes or ''},
                    {'name': aml.debit, 'class': 'number'},
                    {'name': aml.credit, 'class': 'number'},
                ],
                'caret_options': {},
            }))
        
        return lines


class L10nVnTT99CashBookHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s02c_cash_book.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S02c-Cash Book Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'other'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        cash_accounts = self.env['account.account'].search([
            ('company_ids', 'in', [self.env.company.id]),
            ('code', '=like', '111%'),
        ])
        
        if not cash_accounts:
            return []
        
        domain = [
            ('company_id', '=', self.env.company.id),
            ('account_id', 'in', cash_accounts.ids),
            ('parent_state', '=', 'posted'),  # sổ chỉ ghi chứng từ đã ghi sổ
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        balance = 0.0
        
        opening_domain = [
            ('company_id', '=', self.env.company.id),
            ('account_id', 'in', cash_accounts.ids),
            ('parent_state', '=', 'posted'),  # Only posted moves for opening balance
        ]
        if date_from:
            opening_domain += [('date', '<', date_from)]
        opening_lines = self.env['account.move.line'].search(opening_domain)
        balance = sum(opening_lines.mapped('debit')) - sum(opening_lines.mapped('credit'))
        
        idx += 1
        lines.append((idx, {
            'id': 'opening~~opening_balance',
            'level': 0,
            'name': _('Opening Balance'),
            'columns': [
                {'name': ''},
                {'name': ''},
                {'name': 0},
                {'name': 0},
                {'name': balance},
            ],
        }))
        
        move_lines = self.env['account.move.line'].search(domain, order='date, move_id, id')
        
        for aml in move_lines:
            balance += aml.debit - aml.credit
            idx += 1
            lines.append((idx, {
                'id': f'aml~account.move.line~{aml.id}',
                'name': aml.name or aml.move_id.name or '',
                'level': 1,
                'columns': [
                    {'name': aml.date},
                    {'name': aml.move_id.name or ''},
                    {'name': aml.debit},
                    {'name': aml.credit},
                    {'name': balance},
                ],
            }))
        
        return lines


class L10nVnTT99SalesBookHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s07_sales_book.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S07-Sales Book Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'out_invoice'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        domain = [
            ('company_id', '=', self.env.company.id),
            ('move_type', 'in', ['out_invoice', 'out_refund']),
            ('state', '=', 'posted'),
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        moves = self.env['account.move'].search(domain, order='date, name')
        
        for move in moves:
            idx += 1
            lines.append((idx, {
                'id': f'move~account.move~{move.id}',
                'name': move.name or '',
                'level': 1,
                'columns': [
                    {'name': move.date},
                    {'name': move.name or ''},
                    {'name': move.partner_id.name or ''},
                    {'name': move.amount_total},
                    {'name': move.amount_tax},
                    {'name': move.amount_untaxed},
                ],
            }))
        
        return lines


class L10nVnTT99PurchaseBookHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s08_purchase_book.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S08-Purchase Book Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'in_invoice'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        domain = [
            ('company_id', '=', self.env.company.id),
            ('move_type', 'in', ['in_invoice', 'in_refund']),
            ('state', '=', 'posted'),
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        moves = self.env['account.move'].search(domain, order='date, name')
        
        for move in moves:
            idx += 1
            lines.append((idx, {
                'id': f'move~account.move~{move.id}',
                'name': move.name or '',
                'level': 1,
                'columns': [
                    {'name': move.date},
                    {'name': move.name or ''},
                    {'name': move.partner_id.name or ''},
                    {'name': move.amount_total},
                    {'name': move.amount_tax},
                    {'name': move.amount_untaxed},
                ],
            }))
        
        return lines


class L10nVnTT99ReceivableHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s10_receivable.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S10-Receivable Ledger Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        recv_accounts = self.env['account.account'].search([
            ('company_ids', 'in', [self.env.company.id]),
            ('code', '=like', '131%'),
        ])
        
        if not recv_accounts:
            return []
        
        domain = [
            ('company_id', '=', self.env.company.id),
            ('account_id', 'in', recv_accounts.ids),
            ('parent_state', '=', 'posted'),  # sổ chỉ ghi chứng từ đã ghi sổ
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        move_lines = self.env['account.move.line'].search(domain, order='partner_id, date, move_id')
        
        for aml in move_lines:
            idx += 1
            lines.append((idx, {
                'id': f'aml~account.move.line~{aml.id}',
                'name': aml.name or aml.move_id.name or '',
                'level': 1,
                'columns': [
                    {'name': aml.date},
                    {'name': aml.partner_id.name or ''},
                    {'name': aml.move_id.name or ''},
                    {'name': aml.name or ''},
                    {'name': aml.debit},
                    {'name': aml.credit},
                    {'name': aml.debit - aml.credit},
                ],
            }))
        
        return lines


class L10nVnTT99PayableHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s21_payable.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S21-Payable Ledger Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        pay_accounts = self.env['account.account'].search([
            ('company_ids', 'in', [self.env.company.id]),
            ('code', '=like', '331%'),
        ])
        
        if not pay_accounts:
            return []
        
        domain = [
            ('company_id', '=', self.env.company.id),
            ('account_id', 'in', pay_accounts.ids),
            ('parent_state', '=', 'posted'),  # sổ chỉ ghi chứng từ đã ghi sổ
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        move_lines = self.env['account.move.line'].search(domain, order='partner_id, date, move_id')
        
        for aml in move_lines:
            idx += 1
            lines.append((idx, {
                'id': f'aml~account.move.line~{aml.id}',
                'name': aml.name or aml.move_id.name or '',
                'level': 1,
                'columns': [
                    {'name': aml.date},
                    {'name': aml.partner_id.name or ''},
                    {'name': aml.move_id.name or ''},
                    {'name': aml.name or ''},
                    {'name': aml.debit},
                    {'name': aml.credit},
                    {'name': aml.credit - aml.debit},
                ],
            }))
        
        return lines


class L10nVnTT99BankHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.s31_bank.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S31-Bank Ledger Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'other'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        
        bank_accounts = self.env['account.account'].search([
            ('company_ids', 'in', [self.env.company.id]),
            ('code', '=like', '112%'),
        ])
        
        if not bank_accounts:
            return []
        
        domain = [
            ('company_id', '=', self.env.company.id),
            ('account_id', 'in', bank_accounts.ids),
            ('parent_state', '=', 'posted'),  # sổ chỉ ghi chứng từ đã ghi sổ
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        
        lines = []
        idx = 0
        balance = 0.0
        
        opening_domain = [
            ('company_id', '=', self.env.company.id),
            ('account_id', 'in', bank_accounts.ids),
            ('parent_state', '=', 'posted'),  # Only posted moves for opening balance
        ]
        if date_from:
            opening_domain += [('date', '<', date_from)]
        opening_lines = self.env['account.move.line'].search(opening_domain)
        balance = sum(opening_lines.mapped('debit')) - sum(opening_lines.mapped('credit'))
        
        idx += 1
        lines.append((idx, {
            'id': 'opening~~opening_balance',
            'level': 0,
            'name': _('Opening Balance'),
            'columns': [
                {'name': ''},
                {'name': ''},
                {'name': ''},
                {'name': 0},
                {'name': 0},
                {'name': balance},
            ],
        }))
        
        move_lines = self.env['account.move.line'].search(domain, order='date, move_id, id')
        
        for aml in move_lines:
            balance += aml.debit - aml.credit
            idx += 1
            lines.append((idx, {
                'id': f'aml~account.move.line~{aml.id}',
                'name': aml.name or aml.move_id.name or '',
                'level': 1,
                'columns': [
                    {'name': aml.date},
                    {'name': aml.move_id.name or ''},
                    {'name': aml.name or ''},
                    {'name': aml.debit},
                    {'name': aml.credit},
                    {'name': balance},
                ],
            }))

        return lines


def _group_pairs_by_account(pairs):
    """Gom cap doi ung thanh phat sinh theo tung TK.

    Moi pair -> 2 phat sinh: ben No cua TK No, ben Co cua TK Co. Tra ve dict
    {account: [movement, ...]} voi movement = dict(date, move, cp, debit, credit,
    partner, pair).
    """
    movements = {}
    for p in pairs:
        movements.setdefault(p.debit_account_id, []).append({
            'date': p.date, 'move': p.move_id, 'cp': p.credit_account_id,
            'debit': p.amount, 'credit': 0.0,
            'partner': p.debit_line_id.partner_id, 'pair': p,
        })
        movements.setdefault(p.credit_account_id, []).append({
            'date': p.date, 'move': p.move_id, 'cp': p.debit_account_id,
            'debit': 0.0, 'credit': p.amount,
            'partner': p.credit_line_id.partner_id, 'pair': p,
        })
    return movements


class L10nVnTT99GeneralLedgerHandler(models.AbstractModel):
    """S03b - So Cai: moi TK mot section, doc tu counterpart.pair."""

    _name = 'l10n_vn_tt99.s03b_general_ledger.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S03b-General Ledger Handler for TT99'

    def _counterpart_pairs(self, options):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        # Pairs survive reset-to-draft and cancel: keep only those of posted moves.
        domain = [('company_id', '=', self.env.company.id), ('move_id.state', '=', 'posted')]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        return self.env['l10n_vn_tt99.counterpart.pair'].search(
            domain, order='date, move_id, id')

    def _dynamic_lines_generator(self, report, options,
                                 all_column_groups_expression_totals,
                                 warnings=None):
        movements = _group_pairs_by_account(self._counterpart_pairs(options))
        lines = []
        idx = 0
        for account in sorted(movements, key=lambda a: a.code or ''):
            idx += 1
            lines.append((idx, {
                'id': f'account~account.account~{account.id}',
                'name': f'{account.code} {account.name}',
                'level': 1,
                'unfoldable': False,
                'columns': [{'name': ''} for _ in range(6)],
            }))
            balance = 0.0
            for mv in sorted(movements[account],
                             key=lambda m: (m['date'], m['move'].id, m['pair'].id)):
                balance += mv['debit'] - mv['credit']
                idx += 1
                lines.append((idx, {
                    'id': f"pair~l10n_vn_tt99.counterpart.pair~{mv['pair'].id}",
                    'name': '',
                    'level': 2,
                    'columns': [
                        {'name': str(mv['date'])},
                        {'name': mv['move'].name or ''},
                        {'name': mv['cp'].code or ''},
                        {'name': mv['debit'], 'class': 'number'},
                        {'name': mv['credit'], 'class': 'number'},
                        {'name': balance, 'class': 'number'},
                    ],
                }))
        return lines


class L10nVnTT99AccountDetailHandler(models.AbstractModel):
    """S38 - So chi tiet tai khoan: nhu So Cai + cot doi tuong (partner)."""

    _name = 'l10n_vn_tt99.s38_account_detail.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'S38-Account Detail Handler for TT99'

    def _dynamic_lines_generator(self, report, options,
                                 all_column_groups_expression_totals,
                                 warnings=None):
        ledger = self.env['l10n_vn_tt99.s03b_general_ledger.handler']
        movements = _group_pairs_by_account(ledger._counterpart_pairs(options))
        lines = []
        idx = 0
        for account in sorted(movements, key=lambda a: a.code or ''):
            idx += 1
            lines.append((idx, {
                'id': f'account~account.account~{account.id}',
                'name': f'{account.code} {account.name}',
                'level': 1,
                'unfoldable': False,
                'columns': [{'name': ''} for _ in range(7)],
            }))
            balance = 0.0
            for mv in sorted(movements[account],
                             key=lambda m: (m['date'], m['move'].id, m['pair'].id)):
                balance += mv['debit'] - mv['credit']
                idx += 1
                lines.append((idx, {
                    'id': f"pair~l10n_vn_tt99.counterpart.pair~{mv['pair'].id}",
                    'name': '',
                    'level': 2,
                    'columns': [
                        {'name': str(mv['date'])},
                        {'name': mv['move'].name or ''},
                        {'name': mv['partner'].name or ''},
                        {'name': mv['cp'].code or ''},
                        {'name': mv['debit'], 'class': 'number'},
                        {'name': mv['credit'], 'class': 'number'},
                        {'name': balance, 'class': 'number'},
                    ],
                }))
        return lines


class L10nVnTT99SpecialJournalHandler(models.AbstractModel):
    """Nhat ky dac thu (Phase 2) - base tham so hoa.

    Chon but toan co TK 'neo' (vd Tien) o mot phia; cot tien chinh + cac cot doi
    ung gom theo nhom (tag). Doc tu counterpart.pair.
    Cot: [date, voucher, money] + 1 cot/tag (_counterpart_tag_codes) + 1 cot OTHER.
    """

    _name = 'l10n_vn_tt99.special_journal.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'TT99 Special Journal base handler'

    # Subclass ghi de:
    _anchor_side = 'debit'                 # phia TK neo: 'debit' / 'credit'
    _anchor_tag_codes = ()                 # ma tag cua TK neo (vd ('CASH', 'BANK'))
    _counterpart_tag_codes = ('REV', 'AR', 'AP', 'EXP', 'TAX')  # cot doi ung

    def _dynamic_lines_generator(self, report, options,
                                 all_column_groups_expression_totals,
                                 warnings=None):
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        anchor_field = ('debit_account_id' if self._anchor_side == 'debit'
                        else 'credit_account_id')
        cp_field = ('credit_account_id' if self._anchor_side == 'debit'
                    else 'debit_account_id')
        domain = [
            ('company_id', '=', self.env.company.id),
            ('move_id.state', '=', 'posted'),  # pairs survive reset-to-draft and cancel
            (f'{anchor_field}.counterpart_tag_id.code', 'in',
             list(self._anchor_tag_codes)),
        ]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]
        pairs = self.env['l10n_vn_tt99.counterpart.pair'].search(
            domain, order='date, move_id, id')

        by_move = {}
        for p in pairs:
            by_move.setdefault(p.move_id, self.env['l10n_vn_tt99.counterpart.pair'])
            by_move[p.move_id] |= p

        cp_codes = list(self._counterpart_tag_codes)
        lines = []
        idx = 0
        for move in sorted(by_move, key=lambda m: (m.date, m.id)):
            mpairs = by_move[move]
            money = sum(mpairs.mapped('amount'))
            buckets = {code: 0.0 for code in cp_codes}
            other = 0.0
            for p in mpairs:
                code = p[cp_field].counterpart_tag_id.code
                if code in buckets:
                    buckets[code] += p.amount
                else:
                    other += p.amount
            idx += 1
            cols = [
                {'name': str(move.date)},
                {'name': move.name or ''},
                {'name': money, 'class': 'number'},
            ]
            cols += [{'name': buckets[code], 'class': 'number'} for code in cp_codes]
            cols.append({'name': other, 'class': 'number'})
            lines.append((idx, {
                'id': f'move~account.move~{move.id}',
                'name': move.name or '',
                'level': 1,
                'columns': cols,
            }))
        return lines


class L10nVnTT99CashReceiptsHandler(models.AbstractModel):
    """S03a1 - Nhat ky thu tien (TK neo = Tien, phia No)."""

    _name = 'l10n_vn_tt99.s03a1_cash_receipts.handler'
    _inherit = 'l10n_vn_tt99.special_journal.handler'
    _description = 'S03a1-Cash Receipts Journal for TT99'

    _anchor_side = 'debit'
    _anchor_tag_codes = ('CASH', 'BANK')


class L10nVnTT99CashDisbursementsHandler(models.AbstractModel):
    """S03a2 - Nhat ky chi tien (TK neo = Tien, phia Co)."""

    _name = 'l10n_vn_tt99.s03a2_cash_disbursements.handler'
    _inherit = 'l10n_vn_tt99.special_journal.handler'
    _description = 'S03a2-Cash Disbursements Journal for TT99'

    _anchor_side = 'credit'
    _anchor_tag_codes = ('CASH', 'BANK')


class L10nVnTT99PurchasesJournalHandler(models.AbstractModel):
    """S03a3 - Nhat ky mua hang (TK neo = Phai tra NCC, phia Co)."""

    _name = 'l10n_vn_tt99.s03a3_purchases.handler'
    _inherit = 'l10n_vn_tt99.special_journal.handler'
    _description = 'S03a3-Purchases Journal for TT99'

    _anchor_side = 'credit'
    _anchor_tag_codes = ('AP',)
    _counterpart_tag_codes = ('INV', 'EXP', 'TAX')


class L10nVnTT99SalesJournalHandler(models.AbstractModel):
    """S03a4 - Nhat ky ban hang (TK neo = Phai thu KH, phia No)."""

    _name = 'l10n_vn_tt99.s03a4_sales.handler'
    _inherit = 'l10n_vn_tt99.special_journal.handler'
    _description = 'S03a4-Sales Journal for TT99'

    _anchor_side = 'debit'
    _anchor_tag_codes = ('AR',)
    _counterpart_tag_codes = ('REV', 'TAX')
