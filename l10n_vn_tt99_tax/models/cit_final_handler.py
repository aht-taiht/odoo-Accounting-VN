# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import date, datetime


class L10nVnTT99CitFinalHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.cit_final.handler'
    _inherit = ['l10n_vn.tax.report.handler', 'l10n_vn_tt99.report.columns.mixin', 'l10n_vn_tt99.cit.mixin']
    _description = 'CIT Final Tax Report Handler (Quyết toán TNDN năm)'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options.update({
            'move_type': 'all',
        })

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate CIT Final Report (Quyết toán TNDN) dynamically.

        Structure per TT99:
        1. Tổng thu nhập chịu thuế
        2. Tổng chi phí được trừ
        3. Thu nhập miễn thuế
        4. Thu nhập tính thuế
        5. Thuế TNDN tính ra
        6. Các khoản giam khấu hao
        7. Thuế TNDN còn phải nộp (hoặc thuế nộp thừa)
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
            prefix = str(code).ljust(3, '0')[:3]
            val = balances.get(prefix, 0)
            if str(code).startswith(('5', '7')):
                return -val
            return val


        # 1. Tổng thu nhập (doanh thu các loại)
        dt_ban_hang = net('511')
        dt_tai_chinh = net('515')
        thu_nhap_khac = net('711')
        tong_thu_nhap = dt_ban_hang + dt_tai_chinh + thu_nhap_khac

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_01', _('1. Doanh thu bán hàng và cung cấp dịch vụ'), 1, amount=dt_ban_hang)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_02', _('2. Doanh thu hoạt động tài chính'), 1, amount=dt_tai_chinh)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_03', _('3. Thu nhập khác'), 1, amount=thu_nhap_khac)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'total_1', _('Tổng thu nhập'), 1, amount=tong_thu_nhap)))

        # 2. Tổng chi phí được trừ
        cp_gia_von = net('632')
        cp_tai_chinh = net('635')
        cp_ban_hang = net('641')
        cp_ql = net('642')
        cp_khac = net('811')
        tong_chi_phi = cp_gia_von + cp_tai_chinh + cp_ban_hang + cp_ql + cp_khac

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_04', _('4. Giá vốn hàng bán'), 1, amount=cp_gia_von)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_05', _('5. Chi phí tài chính'), 1, amount=cp_tai_chinh)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_06', _('6. Chi phí bán hàng'), 1, amount=cp_ban_hang)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_07', _('7. Chi phí quản lý doanh nghiệp'), 1, amount=cp_ql)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_08', _('8. Chi phí khác'), 1, amount=cp_khac)))

        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'total_2', _('Tổng chi phí được trừ'), 1, amount=tong_chi_phi)))

        # 3. Thu nhập miễn thuế
        thu_nhap_mien_thue = 0
        idx += 1
        lines.append((idx, self._l10n_vn_line(report, options, 'line_09', _('9. Thu nhập miễn thuế'), 1, amount=thu_nhap_mien_thue)))

        # 4. Thu nhập tính thuế
        idx += 1
        thu_nhap_tinh_thue = tong_thu_nhap - tong_chi_phi - thu_nhap_mien_thue
        lines.append((idx, self._l10n_vn_line(report, options, 'total_4', _('Thu nhập tính thuế'), 0, amount=thu_nhap_tinh_thue)))

        # 5. Thuế TNDN tính ra (20%)
        idx += 1
        thue_tndn_tinh_ra = max(thu_nhap_tinh_thue * rate, 0)
        lines.append((idx, self._l10n_vn_line(report, options, 'line_10', _('Thuế TNDN tính ra (%(rate)s%%)', rate=f'{rate * 100:g}'), 1, amount=thue_tndn_tinh_ra)))

        # 6. Thuế TNDN đã nộp trong năm (tạm tính các quý)
        idx += 1
        # Phát sinh Nợ TK 3334 trong kỳ (243 là tài sản thuế TNDN hoãn lại, không phải thuế đã nộp)
        thue_da_nop = self._l10n_vn_cit_paid(company, date_from, date_to)
        lines.append((idx, self._l10n_vn_line(report, options, 'line_11', _('Thuế TNDN đã nộp trong năm'), 1, amount=thue_da_nop)))

        # 7. Thuế TNDN còn phải nộp (hoặc nộp thừa)
        idx += 1
        thue_con_phai_nop = thue_tndn_tinh_ra - thue_da_nop
        lines.append((idx, self._l10n_vn_line(report, options, 'total_7', _('Thuế TNDN còn phải nộp (hoặc nộp thừa)'), 0, amount=thue_con_phai_nop)))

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
