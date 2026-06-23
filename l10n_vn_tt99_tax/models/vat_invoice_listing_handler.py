# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99VatInvoiceListingHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.vat_invoice_listing.handler'
    _inherit = ['l10n_vn.tax.report.handler']
    _description = 'VAT Invoice Listing Handler (Bảng kê hóa đơn GTGT)'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate VAT Invoice Listing (Bảng kê hóa đơn GTGT bán ra / mua vào) dynamically.

        Lists all invoices with VAT, grouped by:
        - Sales invoices (bán ra) - with VAT rate breakdown
        - Purchase invoices (mua vào) - with VAT rate breakdown
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        company_id = self.env.company.id

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        lines = []
        idx = 0

        def col(value, css=None):
            result = {'name': value if value else ''}
            if css:
                result['css_class'] = css
            return [result]

        # Section A: Sales invoices (Bán ra)
        idx += 1
        lines.append((idx, {
            'id': 'section~A',
            'name': _('A. Hóa đơn bán ra'),
            'level': 0,
            'columns': col(''),
        }))

        sale_invoices = self._get_vat_invoices(company_id, date_from, date_to, 'sale')

        vat_groups = {}
        for inv in sale_invoices:
            for line in inv.invoice_line_ids:
                vat_rate = 0
                tax_amount = 0
                for tax in line.tax_ids:
                    if tax.amount_type == 'percent':
                        vat_rate = tax.amount
                    tax_amount += line.price_subtotal * vat_rate / 100
                if vat_rate not in vat_groups:
                    vat_groups[vat_rate] = {'count': 0, 'base': 0, 'vat': 0}
                vat_groups[vat_rate]['count'] += 1
                vat_groups[vat_rate]['base'] += line.price_subtotal
                vat_groups[vat_rate]['vat'] += tax_amount

        for rate in sorted(vat_groups.keys()):
            idx += 1
            group = vat_groups[rate]
            lines.append((idx, {
                'id': f'line~A_{rate}',
                'name': _(f'Hóa đơn bán ra {rate}% VAT'),
                'level': 1,
                'columns': [
                    col(group['count']),
                    col(group['base']),
                    col(group['vat']),
                ],
            }))

        idx += 1
        total_sale_base = sum(g['base'] for g in vat_groups.values())
        total_sale_vat = sum(g['vat'] for g in vat_groups.values())
        lines.append((idx, {
            'id': 'total~A',
            'name': _('Tổng cộng bán ra'),
            'level': 0,
            'columns': [
                col(sum(g['count'] for g in vat_groups.values())),
                col(total_sale_base, 'bold'),
                col(total_sale_vat, 'bold'),
            ],
        }))

        # Section B: Purchase invoices (Mua vào)
        idx += 1
        lines.append((idx, {
            'id': 'section~B',
            'name': _('B. Hóa đơn mua vào'),
            'level': 0,
            'columns': col(''),
        }))

        purchase_invoices = self._get_vat_invoices(company_id, date_from, date_to, 'purchase')
        purchase_vat_groups = {}
        for inv in purchase_invoices:
            for line in inv.invoice_line_ids:
                vat_rate = 0
                tax_amount = 0
                for tax in line.tax_ids:
                    if tax.amount_type == 'percent':
                        vat_rate = tax.amount
                    tax_amount += line.price_subtotal * vat_rate / 100
                if vat_rate not in purchase_vat_groups:
                    purchase_vat_groups[vat_rate] = {'count': 0, 'base': 0, 'vat': 0}
                purchase_vat_groups[vat_rate]['count'] += 1
                purchase_vat_groups[vat_rate]['base'] += line.price_subtotal
                purchase_vat_groups[vat_rate]['vat'] += tax_amount

        for rate in sorted(purchase_vat_groups.keys()):
            idx += 1
            group = purchase_vat_groups[rate]
            lines.append((idx, {
                'id': f'line~B_{rate}',
                'name': _(f'Hóa đơn mua vào {rate}% VAT'),
                'level': 1,
                'columns': [
                    col(group['count']),
                    col(group['base']),
                    col(group['vat']),
                ],
            }))

        idx += 1
        total_purchase_base = sum(g['base'] for g in purchase_vat_groups.values())
        total_purchase_vat = sum(g['vat'] for g in purchase_vat_groups.values())
        lines.append((idx, {
            'id': 'total~B',
            'name': _('Tổng cộng mua vào'),
            'level': 0,
            'columns': [
                col(sum(g['count'] for g in purchase_vat_groups.values())),
                col(total_purchase_base, 'bold'),
                col(total_purchase_vat, 'bold'),
            ],
        }))

        return lines

    def _get_vat_invoices(self, company_id, date_from, date_to, invoice_type):
        """Get invoices with VAT for the period."""
        domain = [
            ('company_id', '=', company_id),
            ('state', '=', 'posted'),
        ]
        if invoice_type == 'sale':
            domain += [('move_type', 'in', ['out_invoice', 'out_refund'])]
        else:
            domain += [('move_type', 'in', ['in_invoice', 'in_refund'])]

        if date_from:
            domain += [('invoice_date', '>=', date_from)]
        if date_to:
            domain += [('invoice_date', '<=', date_to)]

        return self.env['account.move'].search(domain)
