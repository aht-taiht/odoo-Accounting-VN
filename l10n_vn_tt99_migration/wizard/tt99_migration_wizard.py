# -*- coding: utf-8 -*-
from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError

# TT 99/2025/TT-BTC Đ29 k1, Đ30 k3: (TT200 source code, TT99 target code). Only the detail part of 338
# (dividends, profit payable) and of 2413 (upgrade/renovation in progress) moves: the accountant enters it.
SUGGESTED_PAIRS = [
    ('3388', '332'),
    ('2413', '2414'),
    ('441', '4118'),
    ('466', '4118'),
    ('138', '2281'),
    ('412', '4211'),
]
# Sources of which only a detail part moves (cổ tức in 338, nâng cấp in 2413, vốn BCC in 138): the amount
# starts at 0 so a click-through cannot move the whole balance.
PARTIAL_SOURCE_PREFIXES = ('3388', '2413', '138')

# TK đích TT99 mà hệ TK l10n_vn của Odoo 17 (theo TT200) chưa có: tên, loại, đối soát như hệ TK l10n_vn
# của Odoo 18+. Kế toán bấm tạo trên wizard; không tạo ngầm lúc cài module.
TT99_TARGET_ACCOUNTS = {
    '332': ('Dividend payable', 'Phải trả cổ tức, lợi nhuận', 'liability_payable', True),
    '2414': ('Upgrading, renovating fixed assets', 'Nâng cấp, cải tạo TSCĐ', 'asset_non_current', False),
}


class TT99MigrationWizard(models.TransientModel):
    _name = 'l10n_vn_tt99.migration.wizard'
    _description = 'Migration Wizard for TT99 Balance Transfer'
    _check_company_auto = True

    company_id = fields.Many2one('res.company', 'Công ty', required=True, default=lambda self: self.env.company)
    date = fields.Date(
        'Ngày chuyển', required=True, default=lambda self: fields.Date.context_today(self).replace(month=1, day=1),
        help="Ngày của bút toán chuyển, thường là ngày đầu áp dụng TT99. Số dư lấy đến trước ngày này.")
    journal_id = fields.Many2one(
        'account.journal', 'Sổ nhật ký', required=True, check_company=True, domain="[('type', '=', 'general')]",
        compute='_compute_journal_id', store=True, readonly=False, precompute=True)
    line_ids = fields.One2many(
        'l10n_vn_tt99.migration.wizard.line', 'wizard_id', default=lambda self: self._default_line_ids())
    missing_tt99_codes = fields.Char('TK TT99 còn thiếu', compute='_compute_missing_tt99_codes')

    @api.depends('company_id')
    def _compute_journal_id(self):
        for wizard in self:
            wizard.journal_id = self.env['account.journal'].search([
                *self.env['account.journal']._check_company_domain(wizard.company_id),
                ('type', '=', 'general'),
            ], limit=1)

    @api.depends('company_id')
    def _compute_missing_tt99_codes(self):
        for wizard in self:
            missing = [code for code in TT99_TARGET_ACCOUNTS if not wizard._find_account(wizard.company_id, code)]
            wizard.missing_tt99_codes = ', '.join(missing) or False

    @api.model
    def _create_missing_tt99_accounts(self, company):
        """Tạo các TK đích TT99 công ty chưa có; TK đã có (kể cả do kế toán tự tạo) giữ nguyên."""
        Account = self.env['account.account'].with_company(company)
        vietnamese = self.env['res.lang']._lang_get('vi_VN')
        created = Account
        for code, (name, name_vi, account_type, reconcile) in TT99_TARGET_ACCOUNTS.items():
            if self._find_account(company, code):
                continue
            account = Account.create({'code': code, 'name': name, 'account_type': account_type,
                                      'reconcile': reconcile, 'company_id': company.id})
            if vietnamese:
                account.with_context(lang=vietnamese.code).name = name_vi
            created |= account
        return created

    def action_create_tt99_accounts(self):
        """Tạo TK đích TT99 còn thiếu rồi gợi ý lại các cặp chuyển theo công ty và ngày của wizard."""
        self.ensure_one()
        self._create_missing_tt99_accounts(self.company_id)
        self.invalidate_recordset(['missing_tt99_codes'])
        self.line_ids = [Command.clear()] + self._suggested_line_commands(self.company_id, self.date)
        return {
            'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': self.id,
            'view_mode': 'form', 'target': 'new', 'context': self.env.context,
        }

    def _find_account(self, company, code):
        # Odoo pads template codes shorter than the chart's code length with zeros (VN chart: 4 digits,
        # so TT99 account 332 is created as 3320): try the code as written, then padded.
        candidates = [code] + ([code.ljust(4, '0')] if len(code) < 4 else [])
        for candidate in candidates:
            account = self.env['account.account'].search([
                *self.env['account.account']._check_company_domain(company), ('code', '=', candidate)], limit=1)
            if account:
                return account
        return self.env['account.account']

    def _account_balance(self, account, company, date):
        """Signed balance (debit positive) of posted lines of `account` before `date`."""
        if not account or not company or not date:
            return 0.0
        [(total,)] = self.env['account.move.line']._read_group(
            [('account_id', '=', account.id), ('company_id', '=', company.id),
             ('parent_state', '=', 'posted'), ('date', '<', date)],
            aggregates=['balance:sum'])
        return total or 0.0

    def _default_line_ids(self):
        date = fields.Date.context_today(self).replace(month=1, day=1)
        return self._suggested_line_commands(self.env.company, date)

    def _suggested_line_commands(self, company, date):
        commands = []
        for source_code, target_code in SUGGESTED_PAIRS:
            source = self._find_account(company, source_code)
            target = self._find_account(company, target_code)
            if source and target and self._account_balance(source, company, date):
                commands.append(Command.create({'source_account_id': source.id, 'target_account_id': target.id}))
        return commands

    def action_create_entries(self):
        """Create one draft entry moving each line's amount, and log each pair so it cannot run twice."""
        self.ensure_one()
        lines = self.line_ids.filtered('amount')
        if not lines:
            raise UserError(_("There is nothing to transfer."))
        currency = self.company_id.currency_id
        Log = self.env['l10n_vn_tt99.transfer.log']
        logs = Log.search([('company_id', '=', self.company_id.id)])
        # A transfer whose entry was deleted or cancelled did not happen: drop its log so it can be redone.
        stale = logs.filtered(lambda log: not log.move_id or log.move_id.state == 'cancel')
        stale.sudo().unlink()
        done_pairs = {(log.source_account_id, log.target_account_id) for log in logs - stale}
        seen_pairs = set()
        for line in lines:
            pair = (line.source_account_id, line.target_account_id)
            if pair in seen_pairs:
                raise UserError(_("%(source)s → %(target)s appears twice in this transfer.") % {'source': line.source_account_id.display_name, 'target': line.target_account_id.display_name})
            seen_pairs.add(pair)
        for source in lines.source_account_id:
            source_lines = lines.filtered(lambda l: l.source_account_id == source)
            if currency.compare_amounts(sum(source_lines.mapped('amount')), abs(source_lines[0].balance)) > 0:
                raise UserError(_("The amounts transferred from %(source)s exceed its balance %(balance)s.") % {'source': source.display_name, 'balance': abs(source_lines[0].balance)})
        for line in lines:
            if (line.source_account_id, line.target_account_id) in done_pairs:
                raise UserError(_("%(source)s → %(target)s has already been transferred for %(company)s.") % {'source': line.source_account_id.display_name, 'target': line.target_account_id.display_name, 'company': self.company_id.name})
            if currency.compare_amounts(line.amount, 0) < 0 or currency.compare_amounts(line.amount, abs(line.balance)) > 0:
                raise UserError(_("The amount to transfer from %(source)s must be between 0 and its balance %(balance)s.") % {'source': line.source_account_id.display_name, 'balance': abs(line.balance)})

        move_lines = []
        for line in lines:
            name = _("TT99 transfer %(source)s → %(target)s") % {'source': line.source_account_id.code, 'target': line.target_account_id.code}
            # A debit balance leaves the source by a credit; a credit balance by a debit.
            out_debit, out_credit = (0.0, line.amount) if line.balance > 0 else (line.amount, 0.0)
            move_lines += [
                Command.create({'account_id': line.source_account_id.id, 'name': name,
                                'debit': out_debit, 'credit': out_credit}),
                Command.create({'account_id': line.target_account_id.id, 'name': name,
                                'debit': out_credit, 'credit': out_debit}),
            ]
        move = self.env['account.move'].create({
            'journal_id': self.journal_id.id,
            'date': self.date,
            'ref': _("TT99 balance transfer (TT 99/2025/TT-BTC art. 29-30)"),
            'line_ids': move_lines,
        })
        Log.create([{
            'company_id': self.company_id.id,
            'source_account_id': line.source_account_id.id,
            'target_account_id': line.target_account_id.id,
            'amount': line.amount,
            'move_id': move.id,
        } for line in lines])
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': move.id,
            'view_mode': 'form',
        }


class TT99MigrationWizardLine(models.TransientModel):
    _name = 'l10n_vn_tt99.migration.wizard.line'
    _description = 'TT99 balance transfer line'

    wizard_id = fields.Many2one('l10n_vn_tt99.migration.wizard', required=True, ondelete='cascade')
    company_id = fields.Many2one(related='wizard_id.company_id')
    currency_id = fields.Many2one(related='wizard_id.company_id.currency_id')
    source_account_id = fields.Many2one('account.account', 'TK nguồn', required=True, check_company=True)
    target_account_id = fields.Many2one('account.account', 'TK đích', required=True, check_company=True)
    balance = fields.Monetary('Số dư', compute='_compute_balance', currency_field='currency_id',
                              help="Số dư trước ngày chuyển; dương là dư Nợ.")
    amount = fields.Monetary('Số chuyển', compute='_compute_amount', store=True, readonly=False,
                             currency_field='currency_id',
                             help="Số tiền chuyển, tối đa bằng số dư. Bắt đầu từ 0 với tài khoản chỉ chuyển một "
                                  "phần chi tiết (cổ tức trong 338, nâng cấp trong 2413, vốn BCC trong 138).")

    @api.depends('source_account_id', 'wizard_id.date', 'wizard_id.company_id')
    def _compute_balance(self):
        for line in self:
            line.balance = line.wizard_id._account_balance(
                line.source_account_id, line.wizard_id.company_id, line.wizard_id.date)

    @api.depends('balance', 'source_account_id')
    def _compute_amount(self):
        for line in self:
            partial = (line.source_account_id.code or '').startswith(PARTIAL_SOURCE_PREFIXES)
            line.amount = 0.0 if partial else abs(line.balance)
