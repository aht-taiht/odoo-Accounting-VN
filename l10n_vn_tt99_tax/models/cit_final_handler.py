# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99CitFinalHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.cit_final.handler'
    _inherit = ['l10n_vn.tax.report.handler']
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
        company_id = self.env.company.id

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            domain += [('date', '>=', date_from), ('date', '<=', date_to)]

        balances = self._get_account_balances(domain)
        lines = []
        idx = 0

        def net(code):
            prefix = str(code).ljust(3, '0')[:3]
            val = balances.get(prefix, 0)
            if str(code).startswith(('5', '7')):
                return -val
            return val

        def col(value, css=None):
            result = {'name': value if value else 0}
            if css:
                result['css_class'] = css
            return [result]

        # 1. Tổng thu nhập (doanh thu các loại)
        dt_ban_hang = net('511')
        dt_tai_chinh = net('515')
        thu_nhap_khac = net('711')
        tong_thu_nhap = dt_ban_hang + dt_tai_chinh + thu_nhap_khac

        idx += 1
        lines.append((idx, {
            'id': 'line~01',
            'name': _('1. Doanh thu bán hàng và cung cấp dịch vụ'),
            'level': 1,
            'columns': col(dt_ban_hang),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~02',
            'name': _('2. Doanh thu hoạt động tài chính'),
            'level': 1,
            'columns': col(dt_tai_chinh),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~03',
            'name': _('3. Thu nhập khác'),
            'level': 1,
            'columns': col(thu_nhap_khac),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'total~1',
            'name': _('Tổng thu nhập'),
            'level': 1,
            'columns': col(tong_thu_nhap, 'bold'),
        }))

        # 2. Tổng chi phí được trừ
        cp_gia_von = net('632')
        cp_tai_chinh = net('635')
        cp_ban_hang = net('641')
        cp_ql = net('642')
        cp_khac = net('811')
        tong_chi_phi = cp_gia_von + cp_tai_chinh + cp_ban_hang + cp_ql + cp_khac

        idx += 1
        lines.append((idx, {
            'id': 'line~04',
            'name': _('4. Giá vốn hàng bán'),
            'level': 1,
            'columns': col(cp_gia_von),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~05',
            'name': _('5. Chi phí tài chính'),
            'level': 1,
            'columns': col(cp_tai_chinh),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~06',
            'name': _('6. Chi phí bán hàng'),
            'level': 1,
            'columns': col(cp_ban_hang),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~07',
            'name': _('7. Chi phí quản lý doanh nghiệp'),
            'level': 1,
            'columns': col(cp_ql),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~08',
            'name': _('8. Chi phí khác'),
            'level': 1,
            'columns': col(cp_khac),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'total~2',
            'name': _('Tổng chi phí được trừ'),
            'level': 1,
            'columns': col(tong_chi_phi, 'bold'),
        }))

        # 3. Thu nhập miễn thuế
        thu_nhap_mien_thue = 0
        idx += 1
        lines.append((idx, {
            'id': 'line~09',
            'name': _('9. Thu nhập miễn thuế'),
            'level': 1,
            'columns': col(thu_nhap_mien_thue),
        }))

        # 4. Thu nhập tính thuế
        idx += 1
        thu_nhap_tinh_thue = tong_thu_nhap - tong_chi_phi - thu_nhap_mien_thue
        lines.append((idx, {
            'id': 'total~4',
            'name': _('Thu nhập tính thuế'),
            'level': 0,
            'columns': col(thu_nhap_tinh_thue, 'bold'),
        }))

        # 5. Thuế TNDN tính ra (20%)
        idx += 1
        thue_tndn_tinh_ra = max(thu_nhap_tinh_thue * 0.20, 0)
        lines.append((idx, {
            'id': 'line~10',
            'name': _('Thuế TNDN tính ra (20%)'),
            'level': 1,
            'columns': col(thue_tndn_tinh_ra),
        }))

        # 6. Thuế TNDN đã nộp trong năm (tạm tính các quý)
        idx += 1
        # TK 243 - Thuế TNDN tạm nộp trong năm
        thue_da_nop = abs(balances.get('243', 0))
        lines.append((idx, {
            'id': 'line~11',
            'name': _('Thuế TNDN đã nộp trong năm'),
            'level': 1,
            'columns': col(thue_da_nop),
        }))

        # 7. Thuế TNDN còn phải nộp (hoặc nộp thừa)
        idx += 1
        thue_con_phai_nop = thue_tndn_tinh_ra - thue_da_nop
        lines.append((idx, {
            'id': 'total~7',
            'name': _('Thuế TNDN còn phải nộp (hoặc nộp thừa)'),
            'level': 0,
            'columns': col(thue_con_phai_nop, 'bold'),
        }))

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
