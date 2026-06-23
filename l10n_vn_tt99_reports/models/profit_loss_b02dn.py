# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99ProfitLossHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.profit_loss.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'B02-DN Profit and Loss Handler for TT99/2025'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate B02-DN (Báo cáo kết quả hoạt động kinh doanh) dynamically.

        Structure follows TT99/2025 format (B02-DN.xls):
        01. Doanh thu bán hàng và cung cấp dịch vụ
        02. Các khoản giảm trừ doanh thu
        10. Doanh thu thuần về bán hàng và cung cấp dịch vụ (10 = 01 - 02)
        11. Giá vốn hàng bán
        20. Lợi nhuận gộp về bán hàng và cung cấp dịch vụ (20 = 10 - 11)
        21. Lãi/lỗ của hoạt động bán, thanh lý bất động sản đầu tư [MỚI TT99]
        22. Doanh thu hoạt động tài chính
        23. Chi phí tài chính
        24. - Trong đó: Chi phí lãi vay
        25. Chi phí bán hàng
        26. Chi phí quản lý doanh nghiệp
        30. Lợi nhuận thuần từ hoạt động kinh doanh {30 = 20 + (21 - 22) - (25 + 26)}
        31. Thu nhập khác
        32. Chi phí khác
        40. Lợi nhuận khác (40 = 31 - 32)
        50. Tổng lợi nhuận kế toán trước thuế (50 = 30 + 40)
        51. Chi phí thuế TNDN hiện hành
        52. Chi phí thuế TNDN hoãn lại / thuế TNDN bổ sung (GMT)
        60. Lợi nhuận sau thuế thu nhập doanh nghiệp (60 = 50 - 51 - 52)
        70. Lãi cơ bản trên cổ phiếu (*) - Chỉ CTCP
        71. Lãi suy giảm trên cổ phiếu (*) - Chỉ CTCP
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        company_id = self.env.company.id

        # Parse dates if they are strings
        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        # Build domain for current period
        current_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            current_domain += [('date', '>=', date_from), ('date', '<=', date_to)]

        # Build domain for previous period (same date last year)
        previous_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            try:
                prev_date_from = date_from.replace(year=date_from.year - 1)
                prev_date_to = date_to.replace(year=date_to.year - 1)
                previous_domain += [('date', '>=', prev_date_from), ('date', '<=', prev_date_to)]
            except ValueError:
                # Feb 29 in leap year -> use Feb 28 of prior year
                prev_date_from = date_from.replace(year=date_from.year - 1, day=28)
                prev_date_to = date_to.replace(year=date_to.year - 1, day=28)
                previous_domain += [('date', '>=', prev_date_from), ('date', '<=', prev_date_to)]

        current_balances = self._get_account_balances(current_domain)
        previous_balances = self._get_account_balances(previous_domain)

        def net(code, balances):
            """Get net balance for account code prefix.
            Revenue accounts (5xx) are credit balance -> debit-credit is negative -> negate
            """
            prefix = str(code).ljust(3, '0')[:3]
            val = balances.get(prefix, 0)
            if str(code).startswith(('5', '7')):
                return -val
            return val

        def net_full(code_full, balances):
            """Get balance matching the full code or its prefix."""
            val = balances.get(code_full, 0)
            if str(code_full).startswith(('5', '7')):
                return -val
            return val

        def make_cols(curr, prev, bold=False):
            css = 'bold' if bold else None
            return [
                {'name': curr if curr else 0, 'css_class': css},
                {'name': prev if prev else 0, 'css_class': css},
            ]

        lines = []
        idx = 0

        # 01. Doanh thu bán hàng và cung cấp dịch vụ
        idx += 1
        doanh_thu = net('511', current_balances)
        doanh_thu_prev = net('511', previous_balances)
        lines.append((idx, {
            'id': 'line~~01',
            'name': _('01. Doanh thu bán hàng và cung cấp dịch vụ'),
            'level': 1,
            'columns': make_cols(doanh_thu, doanh_thu_prev),
        }))

        # 02. Các khoản giảm trừ doanh thu
        idx += 1
        giam_tru = net('521', current_balances)
        giam_tru_prev = net('521', previous_balances)
        lines.append((idx, {
            'id': 'line~~02',
            'name': _('02. Các khoản giảm trừ doanh thu'),
            'level': 1,
            'columns': make_cols(giam_tru, giam_tru_prev),
        }))

        # 10. Doanh thu thuần (01 - 02)
        idx += 1
        doanh_thu_thuan = doanh_thu + giam_tru  # giam_tru is already negative
        doanh_thu_thuan_prev = doanh_thu_prev + giam_tru_prev
        lines.append((idx, {
            'id': 'total~~10',
            'name': _('10. Doanh thu thuần về bán hàng và cung cấp dịch vụ (10 = 01 - 02)'),
            'level': 1,
            'columns': make_cols(doanh_thu_thuan, doanh_thu_thuan_prev, bold=True),
        }))

        # 11. Giá vốn hàng bán
        idx += 1
        gia_von = net('632', current_balances)
        gia_von_prev = net('632', previous_balances)
        lines.append((idx, {
            'id': 'line~~11',
            'name': _('11. Giá vốn hàng bán'),
            'level': 1,
            'columns': make_cols(gia_von, gia_von_prev),
        }))

        # 20. Lợi nhuận gộp (10 - 11)
        idx += 1
        loi_nhuan_gop = doanh_thu_thuan + gia_von  # gia_von is negative
        loi_nhuan_gop_prev = doanh_thu_thuan_prev + gia_von_prev
        lines.append((idx, {
            'id': 'total~~20',
            'name': _('20. Lợi nhuận gộp về bán hàng và cung cấp dịch vụ (20 = 10 - 11)'),
            'level': 1,
            'columns': make_cols(loi_nhuan_gop, loi_nhuan_gop_prev, bold=True),
        }))

        # 21. Lãi/lỗ của hoạt động bán, thanh lý BĐSĐT [MỚI TT99]
        # = TK 5117 (DT bán BĐSĐT) - TK 8117 (CP bán BĐSĐT)
        # net_full returns: positive = lãi, negative = lỗ
        idx += 1
        dt_bdsdt = net_full('5117', current_balances)  # Doanh thu bán BĐSĐT
        cp_bdsdt = net_full('8117', current_balances)   # Chi phí bán BĐSĐT
        lai_lo_bdsdt = dt_bdsdt + cp_bdsdt  # Net: positive = lãi, negative = lỗ
        dt_bdsdt_prev = net_full('5117', previous_balances)
        cp_bdsdt_prev = net_full('8117', previous_balances)
        lai_lo_bdsdt_prev = dt_bdsdt_prev + cp_bdsdt_prev
        lines.append((idx, {
            'id': 'line~~21',
            'name': _('21. Lãi/lỗ của hoạt động bán, thanh lý bất động sản đầu tư [MỚI TT99]'),
            'level': 1,
            'columns': make_cols(lai_lo_bdsdt, lai_lo_bdsdt_prev),
        }))

        # 22. Doanh thu hoạt động tài chính
        idx += 1
        doanh_thu_tc = net('515', current_balances)
        doanh_thu_tc_prev = net('515', previous_balances)
        lines.append((idx, {
            'id': 'line~~22',
            'name': _('22. Doanh thu hoạt động tài chính'),
            'level': 1,
            'columns': make_cols(doanh_thu_tc, doanh_thu_tc_prev),
        }))

        # 23. Chi phí tài chính
        idx += 1
        chi_phi_tc = net('635', current_balances)
        chi_phi_tc_prev = net('635', previous_balances)
        lines.append((idx, {
            'id': 'line~~23',
            'name': _('23. Chi phí tài chính'),
            'level': 1,
            'columns': make_cols(chi_phi_tc, chi_phi_tc_prev),
        }))

        # 24. Chi phí lãi vay (detail of 23)
        idx += 1
        chi_phi_lai_vay = net_full('6351', current_balances)
        chi_phi_lai_vay_prev = net_full('6351', previous_balances)
        lines.append((idx, {
            'id': 'line~~24',
            'name': _('   - Trong đó: Chi phí lãi vay'),
            'level': 2,
            'columns': make_cols(chi_phi_lai_vay, chi_phi_lai_vay_prev),
        }))

        # 25. Chi phí bán hàng
        idx += 1
        chi_phi_bh = net('641', current_balances)
        chi_phi_bh_prev = net('641', previous_balances)
        lines.append((idx, {
            'id': 'line~~25',
            'name': _('25. Chi phí bán hàng'),
            'level': 1,
            'columns': make_cols(chi_phi_bh, chi_phi_bh_prev),
        }))

        # 26. Chi phí quản lý doanh nghiệp
        idx += 1
        chi_phi_ql = net('642', current_balances)
        chi_phi_ql_prev = net('642', previous_balances)
        lines.append((idx, {
            'id': 'line~~26',
            'name': _('26. Chi phí quản lý doanh nghiệp'),
            'level': 1,
            'columns': make_cols(chi_phi_ql, chi_phi_ql_prev),
        }))

        # 30. Lợi nhuận thuần từ HĐKD
        # Formula: 30 = 20 + (21 - 22) - (25 + 26)
        # Where 21 is positive for profit, negative for loss
        # lai_lo_bdsdt is positive = lãi, negative = lỗ
        # doanh_thu_tc is positive, chi_phi_tc is negative
        # So: 30 = 20 - lai_lo_bdsdt + doanh_thu_tc - chi_phi_tc - chi_phi_bh - chi_phi_ql
        idx += 1
        loi_nhuan_thuan = (loi_nhuan_gop
                           - lai_lo_bdsdt  # subtract loss, add profit (lai_lo is negative for loss)
                           + doanh_thu_tc
                           + chi_phi_tc  # chi_phi_tc is already negative
                           + chi_phi_bh   # already negative
                           + chi_phi_ql)   # already negative
        loi_nhuan_thuan_prev = (loi_nhuan_gop_prev
                                - lai_lo_bdsdt_prev
                                + doanh_thu_tc_prev
                                + chi_phi_tc_prev
                                + chi_phi_bh_prev
                                + chi_phi_ql_prev)
        lines.append((idx, {
            'id': 'total~~30',
            'name': _('30. Lợi nhuận thuần từ hoạt động kinh doanh {30 = 20 + (21 - 22) - (25 + 26)}'),
            'level': 1,
            'columns': make_cols(loi_nhuan_thuan, loi_nhuan_thuan_prev, bold=True),
        }))

        # 31. Thu nhập khác
        idx += 1
        thu_nhap_khac = net('711', current_balances)
        thu_nhap_khac_prev = net('711', previous_balances)
        lines.append((idx, {
            'id': 'line~~31',
            'name': _('31. Thu nhập khác'),
            'level': 1,
            'columns': make_cols(thu_nhap_khac, thu_nhap_khac_prev),
        }))

        # 32. Chi phí khác
        idx += 1
        chi_phi_khac = net('811', current_balances)
        chi_phi_khac_prev = net('811', previous_balances)
        lines.append((idx, {
            'id': 'line~~32',
            'name': _('32. Chi phí khác'),
            'level': 1,
            'columns': make_cols(chi_phi_khac, chi_phi_khac_prev),
        }))

        # 40. Lợi nhuận khác (31 - 32)
        idx += 1
        loi_nhuan_khac = thu_nhap_khac + chi_phi_khac  # chi_phi_khac is negative
        loi_nhuan_khac_prev = thu_nhap_khac_prev + chi_phi_khac_prev
        lines.append((idx, {
            'id': 'total~~40',
            'name': _('40. Lợi nhuận khác (40 = 31 - 32)'),
            'level': 1,
            'columns': make_cols(loi_nhuan_khac, loi_nhuan_khac_prev, bold=True),
        }))

        # 50. Tổng lợi nhuận kế toán trước thuế (30 + 40)
        idx += 1
        tong_ln_truoc_thue = loi_nhuan_thuan + loi_nhuan_khac
        tong_ln_truoc_thue_prev = loi_nhuan_thuan_prev + loi_nhuan_khac_prev
        lines.append((idx, {
            'id': 'total~~50',
            'name': _('50. Tổng lợi nhuận kế toán trước thuế (50 = 30 + 40)'),
            'level': 1,
            'columns': make_cols(tong_ln_truoc_thue, tong_ln_truoc_thue_prev, bold=True),
        }))

        # 51. Chi phí thuế TNDN hiện hành
        idx += 1
        thue_tndn_hh = net('8211', current_balances)
        thue_tndn_hh_prev = net('8211', previous_balances)
        lines.append((idx, {
            'id': 'line~~51',
            'name': _('51. Chi phí thuế TNDN hiện hành'),
            'level': 1,
            'columns': make_cols(thue_tndn_hh, thue_tndn_hh_prev),
        }))

        # 52. Chi phí thuế TNDN hoãn lại / thuế TNDN bổ sung (GMT - MỚI TT99)
        # TK 8212: Chi phí thuế TNDN hoãn lại
        # TK 82112: Chi phí thuế TNDN bổ sung (Global Minimum Tax)
        idx += 1
        thue_hoan_lai = net('8212', current_balances)
        thue_hoan_lai_prev = net('8212', previous_balances)
        lines.append((idx, {
            'id': 'line~~52',
            'name': _('52. Chi phí thuế TNDN hoãn lại / thuế TNDN bổ sung (GMT) [MỚI TT99]'),
            'level': 1,
            'columns': make_cols(thue_hoan_lai, thue_hoan_lai_prev),
        }))

        # 60. Lợi nhuận sau thuế (50 - 51 - 52)
        idx += 1
        loi_nhuan_sau_thue = tong_ln_truoc_thue + thue_tndn_hh + thue_hoan_lai  # taxes are negative
        loi_nhuan_sau_thue_prev = (tong_ln_truoc_thue_prev
                                   + thue_tndn_hh_prev
                                   + thue_hoan_lai_prev)
        lines.append((idx, {
            'id': 'total~~60',
            'name': _('60. Lợi nhuận sau thuế thu nhập doanh nghiệp (60 = 50 - 51 - 52)'),
            'level': 1,
            'columns': make_cols(loi_nhuan_sau_thue, loi_nhuan_sau_thue_prev, bold=True),
        }))

        # 70. Lãi cơ bản trên cổ phiếu (Chỉ áp dụng CTCP)
        # = (Lợi nhuận sau thuế - Cổ tức CP ưu đãi) / Số cổ phiếu đang lưu hành
        idx += 1
        lines.append((idx, {
            'id': 'line~~70',
            'name': _('70. Lãi cơ bản trên cổ phiếu (*)'),
            'level': 1,
            'columns': make_cols(0, 0),  # Cần tính riêng dựa trên số cổ phiếu
        }))

        # 71. Lãi suy giảm trên cổ phiếu
        idx += 1
        lines.append((idx, {
            'id': 'line~~71',
            'name': _('71. Lãi suy giảm trên cổ phiếu (*)'),
            'level': 1,
            'columns': make_cols(0, 0),
        }))

        return lines

    def _inject_report_into_xlsx_sheet(self, options, workbook, sheet=None):
        """Inject B02-DN data into an Excel sheet.

        Creates a worksheet with company header, report title, table headers,
        all profit/loss lines, and signature block.

        Args:
            options: Report options dict with 'date' containing date_from/date_to
            workbook: xlsxwriter.Workbook instance
            sheet: Optional worksheet to use (creates new if not provided)
        """
        import xlsxwriter  # noqa: PLC0415
        from datetime import datetime

        # Get company and date info
        company = self.env.company
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        # Create worksheet if not provided
        if sheet is None:
            sheet = workbook.add_worksheet('B02-DN')

        # Create formats
        format_company = workbook.add_format({'font_name': 'Arial', 'font_size': 10})
        format_title = workbook.add_format({
            'font_name': 'Arial', 'font_size': 14, 'bold': True, 'align': 'center'
        })
        format_total = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'bold': True
        })
        format_normal = workbook.add_format({'font_name': 'Arial', 'font_size': 10})
        format_indented = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'indent': 1
        })
        format_header = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'bold': True,
            'align': 'center', 'border': 1, 'bg_color': '#D9E1F2'
        })
        format_number = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'num_format': '#,##0'
        })
        format_number_bold = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'bold': True, 'num_format': '#,##0'
        })

        # Set column widths
        sheet.set_column(0, 0, 45)   # Chỉ tiêu
        sheet.set_column(1, 1, 12)   # Mã số
        sheet.set_column(2, 2, 12)   # Thuyết minh
        sheet.set_column(3, 3, 18)   # Năm nay
        sheet.set_column(4, 4, 18)   # Năm trước

        row = 0

        # Company header row 1
        sheet.write(row, 0, company.name or '', format_company)
        sheet.write(row, 4, 'B 02-DN - Thông tư 99/2025/TT-BTC', format_company)
        row += 1

        # Address row 2
        sheet.write(row, 0, 'Địa chỉ: ' + (company.partner_id.street or ''), format_company)
        row += 2

        # Report title row 4
        sheet.write(row, 0, 'BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH', format_title)
        row += 1

        # Date range row 5
        date_from_str = date_from.strftime('%d/%m/%Y') if date_from else ''
        date_to_str = date_to.strftime('%d/%m/%Y') if date_to else ''
        sheet.write(row, 0, f'Kỳ kế toán: từ ngày {date_from_str} đến ngày {date_to_str}', format_company)
        row += 2

        # Table headers row 7
        headers = ['Chỉ tiêu', 'Mã số', 'Thuyết minh', 'Năm nay', 'Năm trước']
        for col, header in enumerate(headers):
            sheet.write(row, col, header, format_header)
        row += 1

        # Get all lines from dynamic_lines_generator
        report = self.env['account.report'].browse(options['report_id'])
        all_column_groups_expression_totals = []
        lines_data = self._dynamic_lines_generator(report, options, all_column_groups_expression_totals)

        # Write each line
        for idx, line in lines_data:
            level = line.get('level', 1)
            is_total = 'total~' in line.get('id', '') or '=' in line.get('name', '')
            columns = line.get('columns', [])
            name = line.get('name', '')
            line_id = line.get('id', '')

            # Get current and previous values
            curr = columns[0].get('name', 0) if len(columns) > 0 else 0
            prev = columns[1].get('name', 0) if len(columns) > 1 else 0
            if curr is None:
                curr = 0
            if prev is None:
                prev = 0

            # Choose format based on line type
            if is_total:
                fmt = format_total
                num_fmt = format_number_bold
            elif level == 2:
                fmt = format_indented
                num_fmt = format_number
            else:
                fmt = format_normal
                num_fmt = format_number

            # Extract code from name (e.g., '01. Doanh thu...' -> '01')
            code = ''
            if name and name[0].isdigit():
                parts = name.split('.')
                if len(parts) > 0:
                    code = parts[0].strip()

            # Write name, code, note, current, previous
            sheet.write(row, 0, name, fmt)
            sheet.write(row, 1, code, fmt)
            sheet.write(row, 2, '', fmt)
            sheet.write(row, 3, curr if curr else 0, num_fmt)
            sheet.write(row, 4, prev if prev else 0, num_fmt)
            row += 1

        # Add signature block
        row += 2
        sheet.write(row, 0, 'Người lập biểu', format_company)
        sheet.write(row, 1, 'Kế toán trưởng', format_company)
        sheet.write(row, 2, 'Người đại diện theo pháp luật', format_company)
        row += 1
        sheet.write(row, 0, '(Ký, họ tên)', format_company)
        sheet.write(row, 1, '(Ký, họ tên)', format_company)
        sheet.write(row, 2, '(Ký, họ tên, đóng dấu)', format_company)

    def _get_account_balances(self, domain):
        """Get account balances by account code prefix.

        Only includes posted moves to ensure correct balance calculation.
        Returns debit - credit balance for each prefix.
        """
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
