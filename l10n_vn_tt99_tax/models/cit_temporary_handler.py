# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import date, datetime


class L10nVnTT99CitTemporaryHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.cit_temporary.handler'
    _inherit = ['l10n_vn.tax.report.handler', 'l10n_vn_tt99.report.columns.mixin', 'l10n_vn_tt99.cit.mixin']
    _description = 'CIT Temporary Tax Report Handler (TNDN tạm tính quý)'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate CIT Temporary Report (Tờ khai TNDN tạm tính) dynamically.

        Structure per TT99:
        A. Thu nhập tính thuế
        B. Các khoản điều chỉnh tăng
        C. Các khoản điều chỉnh giảm
        D. Thu nhập chịu thuế
        E. Thuế TNDN phải nộp
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        company = self.env.company
        domain = self._l10n_vn_cit_domain(company, date_from, date_to)
        rate = self._l10n_vn_cit_rate(company, date_from or date.today().replace(month=1, day=1))

        balances = self._get_account_balances(domain)
        lines = []
        idx = 0

        def net(code):
            """Net balance for revenue/expense account."""
            prefix = str(code).ljust(3, '0')[:3]
            val = balances.get(prefix, 0)
            if str(code).startswith(('5', '7')):
                return -val
            return val


        # A. Thu nhập tính thuế = Doanh thu - Giá vốn
        doanh_thu = net('511') + net('515') + net('711')
        gia_von = net('632') + net('635') + net('641') + net('642') + net('811')
        thu_nhap_tinh_thue = doanh_thu - gia_von

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'section_A', _('A. Thu nhập tính thuế'), 0)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_A1', _('1. Doanh thu accounting'), 1, amount=doanh_thu)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_A2', _('2. Chi phí được trừ'), 1, amount=gia_von)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'total_A', _('Thu nhập tính thuế (A = Doanh thu - Chi phí)'), 1, amount=thu_nhap_tinh_thue)))

        # B. Các khoản điều chỉnh tăng
        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'section_B', _('B. Các khoản điều chỉnh tăng'), 0)))

        # Các khoản chi không được trừ theo TT99
        # Chi phí không được trừ: chưa có nguồn số liệu (TK 6429 không có trong hệ thống TK); nhập tay ở GĐ3.
        dieu_chinh_tang = 0

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_B1', _('1. Chi phí không được khấu trừ'), 1, amount=dieu_chinh_tang)))

        # C. Các khoản điều chỉnh giảm
        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'section_C', _('C. Các khoản điều chỉnh giảm'), 0)))

        # Thu nhập miễn thuế (TK 5118, 5158, 7118)
        thu_nhap_mien_thue = 0
        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_C1', _('1. Thu nhập miễn thuế'), 1, amount=thu_nhap_mien_thue)))

        # D. Thu nhập chịu thuế
        idx += 1
        thu_nhap_chiu_thue = thu_nhap_tinh_thue + dieu_chinh_tang - thu_nhap_mien_thue
        lines.append((idx, self._l10n_vn_line(report, options, 'total_D', _('D. Thu nhập chịu thuế (A + B - C)'), 0, amount=thu_nhap_chiu_thue)))

        # E. Thuế TNDN phải nộp: thuế suất theo doanh thu năm trước (Luật 67/2025/QH15 Đ10), không âm
        idx += 1
        thue_tndn_phai_nop = max(thu_nhap_chiu_thue * rate, 0)
        lines.append((idx, self._l10n_vn_line(report, options, 'total_E', _('E. Thuế TNDN phải nộp (%(rate)s%%)', rate=f'{rate * 100:g}'), 0, amount=thue_tndn_phai_nop)))

        return lines

    def _get_account_balances(self, domain):
        """Get account balances by account code prefix."""
        domain = list(domain) + [('parent_state', '=', 'posted')]
        amls = self.env['account.move.line'].search(domain)
        balances = {}
        for aml in amls:
            code = aml.account_id.code or ''
            for length in range(3, len(code) + 1):
                prefix = code[:length]
                if prefix not in balances:
                    balances[prefix] = 0.0
                balances[prefix] += aml.debit - aml.credit
        return balances
