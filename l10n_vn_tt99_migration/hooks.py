# -*- coding: utf-8 -*-
import logging
from odoo import fields

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Post-install hook to transfer balances for TT99 compliance.

    Transfers account balances from old TT200 accounts to new TT99 accounts:
    - 3388 -> 332 (Cổ tức phải trả)
    - 2413 -> 2414 (Nâng cấp, cải tạo TSCĐ)
    - 441 -> 4118 (Vốn khác - nguồn kinh phí hình thành TSCĐ)
    - 466 -> 4118 (Vốn khác - quỹ phát triển)

    Safety: Uses exact code match (=) to avoid matching sub-accounts.
    Only transfers accounts that have a non-zero balance.
    """
    _logger.info("Starting TT99 migration hook...")

    _transfer_account_balance(env, '3388', '332', 'Co tuc')
    _transfer_account_balance(env, '2413', '2414', 'Nang cap TSCĐ')
    _transfer_account_balance(env, '441', '4118', 'Von nguon kinh phi hinh thanh TSCĐ')
    _transfer_account_balance(env, '466', '4118', 'Quy phat trien KH&CN')

    _logger.info("TT99 migration hook completed.")


def _transfer_account_balance(env, old_code, new_code, description):
    """Transfer balance from old account to new account.

    Uses exact code match (=) to avoid matching sub-accounts.
    Creates a journal entry to transfer the balance, then deactivates the old account.

    :param env: Odoo environment
    :param old_code: Old account code (e.g., '3388')
    :param new_code: New account code (e.g., '332')
    :param description: Description for logging
    """
    old_acc = env['account.account'].search([
        ('code', '=', old_code),
        ('company_id', '=', env.company.id),
    ], limit=1)

    if not old_acc:
        _logger.info(f"Account {old_code} not found - skipping {description} transfer")
        return

    new_acc = env['account.account'].search([
        ('code', '=', new_code),
        ('company_id', '=', env.company.id),
    ], limit=1)

    if not new_acc:
        _logger.warning(f"New account {new_code} not found - cannot transfer {old_code}")
        return

    # Get balance
    balance = old_acc.balance
    if not balance:
        _logger.info(f"Account {old_code} has zero balance - skipping transfer, deactivating...")
        old_acc.active = False
        return

    # Find general journal
    journal = env['account.journal'].search([
        ('type', '=', 'general'),
        ('company_id', '=', env.company.id),
    ], limit=1)

    if not journal:
        _logger.warning(f"No general journal found - cannot create transfer entry for {old_code}")
        return

    # Create journal entry to transfer balance
    debit = balance if balance > 0 else 0
    credit = abs(balance) if balance < 0 else 0

    try:
        move = env['account.move'].create({
            'journal_id': journal.id,
            'date': fields.Date.today(),
            'ref': f'TT99 Migration: {old_code} -> {new_code} ({description})',
            'line_ids': [
                (0, 0, {
                    'account_id': old_acc.id,
                    'debit': debit,
                    'credit': credit,
                    'name': f'Transfer balance {old_code} -> {new_code}',
                }),
                (0, 0, {
                    'account_id': new_acc.id,
                    'debit': credit,
                    'credit': debit,
                    'name': f'Transfer balance {old_code} -> {new_code}',
                }),
            ],
        })
        move.action_post()
        _logger.info(f"Created journal entry {move.name} for {old_code} -> {new_code} (amount: {balance})")
    except Exception as e:
        _logger.error(f"Failed to create journal entry for {old_code} -> {new_code}: {e}")
        return

    # Deactivate old account
    old_acc.active = False
    _logger.info(f"Deactivated account {old_code} (ID: {old_acc.id})")
