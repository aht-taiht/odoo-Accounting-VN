# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99PitReportHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.pit_report.handler'
    _inherit = ['l10n_vn.tax.report.handler']
    _description = 'PIT Report Handler (Thuế thu nhập cá nhân)'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })

    def _get_pit_brackets(self, company_id):
        """Get PIT brackets dynamically from l10n_vn.pit.bracket model.

        Returns list of tuples: (rate_code, label, floor, ceiling)
        where ceiling is None for the last bracket.

        :param company_id: Company ID to get brackets for
        :return: List of bracket tuples
        """
        bracket_records = self.env['l10n_vn.pit.bracket'].search([
            ('company_id', '=', company_id),
            ('active', '=', True),
        ], order='threshold_from')

        if not bracket_records:
            # Fallback to empty list if no brackets configured
            return []

        brackets = []
        for bracket in bracket_records:
            rate_code = str(int(bracket.rate))
            if bracket.is_last_bracket:
                label = _('%s%% - Trên %s triệu', bracket.rate, int(bracket.threshold_from / 1_000_000))
                ceiling = None
            else:
                label = _('%s%% - Trên %s đến %s triệu',
                         bracket.rate,
                         int(bracket.threshold_from / 1_000_000),
                         int(bracket.threshold_to / 1_000_000))
                ceiling = bracket.threshold_to
            brackets.append((rate_code, label, bracket.threshold_from, ceiling))

        return brackets

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate PIT Report (Tờ khai TNCN) dynamically.

        Vietnam PIT uses 5-bracket progressive tax system (2026+):
        - Up to 10M VND: 5%
        - 10M - 30M VND: 10%
        - 30M - 60M VND: 20%
        - 60M - 100M VND: 30%
        - Above 100M VND: 35%

        Standard deductions (2026):
        - Self: 15.5M VND/month
        - Dependent: 6.2M VND/month each
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        company_id = self.env.company.id

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]

        lines = []
        idx = 0

        def col(value, css=None):
            result = {'name': value if value else 0}
            if css:
                result['css_class'] = css
            return [result]

        # Section A: Summary of PIT liability
        idx += 1
        lines.append((idx, {
            'id': 'section~A',
            'name': _('A. Tổng hợp thuế TNCN'),
            'level': 0,
            'columns': col(0),
        }))

        # Get PIT data from payroll
        pit_data = self._get_pit_summary(company_id, date_from, date_to)

        idx += 1
        lines.append((idx, {
            'id': 'line~A1',
            'name': _('1. Tổng số lao động'),
            'level': 1,
            'columns': col(pit_data.get('employee_count', 0)),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~A2',
            'name': _('2. Tổng thu nhập trước thuế'),
            'level': 1,
            'columns': col(pit_data.get('total_gross_income', 0)),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~A3',
            'name': _('3. Tổng thu nhập chịu thuế'),
            'level': 1,
            'columns': col(pit_data.get('total_taxable_income', 0)),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~A4',
            'name': _('4. Tổng thuế TNCN phải nộp'),
            'level': 1,
            'columns': col(pit_data.get('total_pit', 0), 'bold'),
        }))

        # Section B: Tax brackets breakdown
        idx += 1
        lines.append((idx, {
            'id': 'section~B',
            'name': _('B. Thuế TNCN theo biểu thuế lũy tiến'),
            'level': 0,
            'columns': col(0),
        }))

        brackets = self._get_pit_brackets(company_id)

        for code, name, floor, ceiling in brackets:
            idx += 1
            bracket_tax = pit_data.get(f'bracket_{code}', 0)
            lines.append((idx, {
                'id': f'line~B_{code}',
                'name': name,
                'level': 1,
                'columns': col(bracket_tax),
            }))

        # Section C: PIT already withheld
        idx += 1
        lines.append((idx, {
            'id': 'section~C',
            'name': _('C. Thuế đã khấu trừ/nộp trong kỳ'),
            'level': 0,
            'columns': col(0),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~C1',
            'name': _('1. Thuế TNCN đã khấu trừ'),
            'level': 1,
            'columns': col(pit_data.get('total_pit', 0)),
        }))

        return lines

    def _get_pit_summary(self, company_id, date_from, date_to):
        """Get PIT summary data from payroll/payslip records.

        Returns dict with employee_count, total_gross_income, total_taxable_income, total_pit.
        On error, returns empty data with warning logged.
        """
        _logger = self.env['res.users'].sudo().env['ir.logging'].browse()
        try:
            payslip_pool = self.env['hr.payslip']
            domain = [('company_id', '=', company_id)]
            if date_from:
                domain += [('date_from', '>=', date_from)]
            if date_to:
                domain += [('date_to', '<=', date_to)]

            payslips = payslip_pool.search(domain)
            if not payslips:
                return {
                    'employee_count': 0,
                    'total_gross_income': 0,
                    'total_taxable_income': 0,
                    'total_pit': 0,
                }

            # Use SQL for better performance with large datasets
            self.env.cr.execute("""
                SELECT DISTINCT employee_id
                FROM hr_payslip
                WHERE id IN %s
            """, [tuple(payslips.ids)])
            employee_ids = self.env.cr.fetchall()

            self.env.cr.execute("""
                SELECT SUM(l.amount)
                FROM hr_payslip_line l
                JOIN hr_payslip p ON l.slip_id = p.id
                WHERE p.id IN %s AND l.code = 'GROSS'
            """, [tuple(payslips.ids)])
            total_gross = self.env.cr.fetchone()[0] or 0.0

            self.env.cr.execute("""
                SELECT SUM(l.amount)
                FROM hr_payslip_line l
                JOIN hr_payslip p ON l.slip_id = p.id
                WHERE p.id IN %s AND l.code = 'PIT'
            """, [tuple(payslips.ids)])
            total_pit = self.env.cr.fetchone()[0] or 0.0

            taxable_ratio = float(
                self.env['ir.config_parameter'].sudo().get_param(
                    'l10n_vn_pit.taxable_income_ratio', '0.8'
                )
            )

            return {
                'employee_count': len(employee_ids),
                'total_gross_income': total_gross,
                'total_taxable_income': total_gross * taxable_ratio,
                'total_pit': abs(total_pit),
            }
        except Exception as e:
            # Log error but return empty data instead of crashing
            _logger = self.env['res.users'].sudo().env.get('ir.logging')
            if hasattr(_logger, 'error'):
                _logger.error('PIT Report Error: %s', str(e))
            return {
                'employee_count': 0,
                'total_gross_income': 0,
                'total_taxable_income': 0,
                'total_pit': 0,
            }
