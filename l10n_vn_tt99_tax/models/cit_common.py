from datetime import date

from odoo import models

# Luật 67/2025/QH15 Đ10 (from the 2025 tax period): rate by the previous year's total revenue.
CIT_RATE_BANDS = (
    (3_000_000_000, 0.15),
    (50_000_000_000, 0.17),
)
CIT_STANDARD_RATE = 0.20
# Revenue for the rate: 511, 515, 711 net of revenue deductions 521 (credit balances, so the sum is negated).
CIT_REVENUE_PREFIXES = ('511', '515', '711', '521')


class L10nVnTT99CitMixin(models.AbstractModel):
    """Shared figures for the CIT reports (quyết toán and tạm tính)."""
    _name = 'l10n_vn_tt99.cit.mixin'
    _description = 'TT99 CIT helpers'

    def _l10n_vn_cit_domain(self, company, date_from, date_to):
        """Posted journal items of `company` in the period, without moves that touch 911.

        Year-end closing moves 5xx/6xx/7xx/8xx balances into 911; keeping them would bring income and
        expenses back to zero.
        """
        domain = [('company_id', '=', company.id), ('parent_state', '=', 'posted')]
        if date_from:
            domain.append(('date', '>=', date_from))
        if date_to:
            domain.append(('date', '<=', date_to))
        closing_moves = self.env['account.move.line'].search(domain + [('account_id.code', '=like', '911%')]).move_id
        if closing_moves:
            domain.append(('move_id', 'not in', closing_moves.ids))
        return domain

    def _l10n_vn_balance_by_account(self, domain):
        """[(account, balance)] of the items in `domain`, summed in SQL per account."""
        return self.env['account.move.line']._read_group(domain, ['account_id'], ['balance:sum'])

    def _get_account_balances(self, domain):
        """{code prefix (3 chars and longer): balance} — e.g. '511' and '5111' both hold account 5111's balance."""
        balances = {}
        for account, total in self._l10n_vn_balance_by_account(domain):
            code = account.code or ''
            for length in range(3, len(code) + 1):
                balances[code[:length]] = balances.get(code[:length], 0.0) + total
        return balances

    def _l10n_vn_sum_balance(self, domain, prefixes):
        """Sum of `balance` (debit − credit) of the items in `domain` whose account code starts with a prefix."""
        return sum(total for account, total in self._l10n_vn_balance_by_account(domain)
                   if (account.code or '').startswith(prefixes))

    def _l10n_vn_cit_rate(self, company, period_start):
        """CIT rate for the tax period starting at `period_start`, from the previous calendar year's revenue."""
        year = period_start.year - 1
        domain = self._l10n_vn_cit_domain(company, date(year, 1, 1), date(year, 12, 31))
        revenue = -self._l10n_vn_sum_balance(domain, CIT_REVENUE_PREFIXES)
        for ceiling, rate in CIT_RATE_BANDS:
            if revenue <= ceiling:
                return rate
        return CIT_STANDARD_RATE

    def _l10n_vn_cit_paid(self, company, date_from, date_to):
        """CIT paid in the period: debits on 3334 (thuế TNDN), not the deferred tax asset 243."""
        domain = self._l10n_vn_cit_domain(company, date_from, date_to)
        [(paid,)] = self.env['account.move.line']._read_group(
            domain + [('account_id.code', '=like', '3334%')], aggregates=['debit:sum'])
        return paid or 0.0
