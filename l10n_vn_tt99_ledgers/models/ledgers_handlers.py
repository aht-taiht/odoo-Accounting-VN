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
        
        domain = [('company_id', '=', self.env.company.id)]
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
