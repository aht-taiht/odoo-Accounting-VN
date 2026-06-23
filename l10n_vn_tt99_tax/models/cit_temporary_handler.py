# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99CitTemporaryHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.cit_temporary.handler'
    _inherit = ['l10n_vn.tax.report.handler']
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
            """Net balance for revenue/expense account."""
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

        # A. Thu nhập tính thuế = Doanh thu - Giá vốn
        doanh_thu = net('511') + net('515') + net('711')
        gia_von = net('632') + net('635') + net('641') + net('642') + net('811')
        thu_nhap_tinh_thue = doanh_thu - gia_von

        idx += 1
        lines.append((idx, {
            'id': 'section~A',
            'name': _('A. Thu nhập tính thuế'),
            'level': 0,
            'columns': col(0),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~A1',
            'name': _('1. Doanh thu accounting'),
            'level': 1,
            'columns': col(doanh_thu),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'line~A2',
            'name': _('2. Chi phí được trừ'),
            'level': 1,
            'columns': col(gia_von),
        }))

        idx += 1
        lines.append((idx, {
            'id': 'total~A',
            'name': _('Thu nhập tính thuế (A = Doanh thu - Chi phí)'),
            'level': 1,
            'columns': col(thu_nhap_tinh_thue, 'bold'),
        }))

        # B. Các khoản điều chỉnh tăng
        idx += 1
        lines.append((idx, {
            'id': 'section~B',
            'name': _('B. Các khoản điều chỉnh tăng'),
            'level': 0,
            'columns': col(0),
        }))

        # Các khoản chi không được trừ theo TT99
        # TK 6429 - Chi phí không được khấu trừ
        dieu_chinh_tang = balances.get('6429', 0) if '6429' in balances else 0
        if not dieu_chinh_tang:
            dieu_chinh_tang = 0

        idx += 1
        lines.append((idx, {
            'id': 'line~B1',
            'name': _('1. Chi phí không được khấu trừ'),
            'level': 1,
            'columns': col(dieu_chinh_tang),
        }))

        # C. Các khoản điều chỉnh giảm
        idx += 1
        lines.append((idx, {
            'id': 'section~C',
            'name': _('C. Các khoản điều chỉnh giảm'),
            'level': 0,
            'columns': col(0),
        }))

        # Thu nhập miễn thuế (TK 5118, 5158, 7118)
        thu_nhap_mien_thue = 0
        idx += 1
        lines.append((idx, {
            'id': 'line~C1',
            'name': _('1. Thu nhập miễn thuế'),
            'level': 1,
            'columns': col(thu_nhap_mien_thue),
        }))

        # D. Thu nhập chịu thuế
        idx += 1
        thu_nhap_chiu_thue = thu_nhap_tinh_thue + dieu_chinh_tang - thu_nhap_mien_thue
        lines.append((idx, {
            'id': 'total~D',
            'name': _('D. Thu nhập chịu thuế (A + B - C)'),
            'level': 0,
            'columns': col(thu_nhap_chiu_thue, 'bold'),
        }))

        # E. Thuế TNDN phải nộp (20% standard rate)
        idx += 1
        thue_tndn_phai_nop = thu_nhap_chiu_thue * 0.20
        lines.append((idx, {
            'id': 'total~E',
            'name': _('E. Thuế TNDN phải nộp (20%)'),
            'level': 0,
            'columns': col(thue_tndn_phai_nop, 'bold'),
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
