# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import _, models


class L10nVnTT99VatInvoiceListingHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.vat_invoice_listing.handler'
    _inherit = ['l10n_vn.tax.report.handler', 'l10n_vn_tt99.report.columns.mixin']
    _description = 'VAT Invoice Listing Handler (Bảng kê hóa đơn GTGT)'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })

    SECTIONS = (
        # key, title, move types, sign turning the company-currency balance into a positive amount
        ('A', 'sale', ('out_invoice', 'out_refund'), -1),
        ('B', 'purchase', ('in_invoice', 'in_refund'), 1),
    )

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Bảng kê hoá đơn GTGT bán ra / mua vào, one line per VAT rate.

        Amounts come from posted journal items in company currency (VND) with their sign, so a credit
        note reduces its rate's base and tax; "Số HĐ" counts invoices, not invoice lines.
        """
        titles = {
            'sale': (_('A. Hóa đơn bán ra'), _('Tổng cộng bán ra')),
            'purchase': (_('B. Hóa đơn mua vào'), _('Tổng cộng mua vào')),
        }
        lines = []
        for key, kind, move_types, sign in self.SECTIONS:
            groups = self._l10n_vn_vat_groups(report, options, move_types, sign)
            section_title, total_title = titles[kind]
            lines.append(self._l10n_vn_line(report, options, f'section_{key}', section_title, 0))
            for rate in sorted(groups):
                group = groups[rate]
                name = (_('Hóa đơn bán ra %(rate)s%% VAT', rate=f'{rate:g}') if kind == 'sale'
                        else _('Hóa đơn mua vào %(rate)s%% VAT', rate=f'{rate:g}'))
                lines.append(self._l10n_vn_line(
                    report, options, f'line_{key}_{rate:g}', name, 1,
                    count=len(group['moves']), base_amount=group['base'], tax_amount=group['tax']))
            lines.append(self._l10n_vn_line(
                report, options, f'total_{key}', total_title, 0,
                count=len(set().union(*(g['moves'] for g in groups.values()))) if groups else 0,
                base_amount=sum(g['base'] for g in groups.values()),
                tax_amount=sum(g['tax'] for g in groups.values())))
        return [(0, line) for line in lines]

    def _l10n_vn_vat_groups(self, report, options, move_types, sign):
        """{rate: {'moves': set of move ids, 'base': float, 'tax': float}} for the report's companies and dates."""
        domain = [
            ('company_id', 'in', report.get_report_company_ids(options)),
            ('parent_state', '=', 'posted'),
            ('move_id.move_type', 'in', move_types),
            ('display_type', 'in', ('product', 'tax')),
        ]
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        if date_from:
            domain.append(('move_id.invoice_date', '>=', date_from))
        if date_to:
            domain.append(('move_id.invoice_date', '<=', date_to))

        groups = defaultdict(lambda: {'moves': set(), 'base': 0.0, 'tax': 0.0})
        for aml in self.env['account.move.line'].search(domain):
            if aml.display_type == 'tax':
                if aml.tax_line_id.amount_type == 'percent':
                    groups[aml.tax_line_id.amount]['tax'] += sign * aml.balance
                continue
            rate = next((tax.amount for tax in aml.tax_ids if tax.amount_type == 'percent'), 0.0)
            groups[rate]['base'] += sign * aml.balance
            groups[rate]['moves'].add(aml.move_id.id)
        return groups
