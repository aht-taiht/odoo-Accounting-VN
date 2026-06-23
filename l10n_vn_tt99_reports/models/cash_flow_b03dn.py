# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99CashFlowHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.cash_flow.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'B03-DN Cash Flow Statement Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate B03-DN (Báo cáo lưu chuyển tiền tệ) dynamically.

        Structure follows TT99 B03-DN format:
        I. Lưu chuyển tiền từ hoạt động kinh doanh (indirect method)
        II. Lưu chuyển tiền từ hoạt động đầu tư
        III. Lưu chuyển tiền từ hoạt động tài chính
        Lưu chuyển tiền thuần trong kỳ
        Tiền và tương đương tiền đầu kỳ
        Ảnh hưởng của thay đổi tỷ giá hối đoái
        Tiền và tương đương tiền cuối kỳ
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        company_id = self.env.company.id

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        # Current period domain
        current_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            current_domain += [('date', '>=', date_from), ('date', '<=', date_to)]

        # Previous period domain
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

        # Year-start to date-end domain for cash position
        year_start_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from:
            year_start_domain += [('date', '<', date_from)]

        curr = self._compute_cash_flow(current_domain)
        prev = self._compute_cash_flow(previous_domain)
        year_start = self._get_cash_at_date(year_start_domain, date_from)
        year_end = self._get_cash_at_date(current_domain, date_to)
        # Calculate prior year start date with Feb 29 handling
        if date_from:
            try:
                prev_year_start_date = date_from.replace(year=date_from.year - 1)
            except ValueError:
                prev_year_start_date = date_from.replace(year=date_from.year - 1, day=28)
        else:
            prev_year_start_date = None
        prev_year_start = self._get_cash_at_date(previous_domain, prev_year_start_date)

        def make_cols(curr_val, prev_val, bold=False):
            css = 'bold' if bold else None
            return [
                {'name': curr_val if curr_val else 0, 'css_class': css},
                {'name': prev_val if prev_val else 0, 'css_class': css},
            ]

        lines = []
        idx = 0

        # === I. LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG KINH DOANH ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~I',
            'name': _('I. LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG KINH DOANH'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # 01. Lợi nhuận trước thuế
        idx += 1
        lines.append((idx, {
            'id': 'line~~01',
            'name': _('01. Lợi nhuận trước thuế'),
            'level': 1,
            'columns': make_cols(curr['loi_nhuan_truoc_thue'], prev['loi_nhuan_truoc_thue']),
        }))

        # 02. Điều chỉnh cho:
        idx += 1
        lines.append((idx, {
            'id': 'line~~02',
            'name': _('02. Điều chỉnh cho'),
            'level': 1,
            'columns': make_cols(0, 0),
        }))

        # 03. Khấu hao TSCĐ
        idx += 1
        lines.append((idx, {
            'id': 'line~~03',
            'name': _('   03. Khấu hao TSCĐ'),
            'level': 2,
            'columns': make_cols(curr['khau_hao'], prev['khau_hao']),
        }))

        # 04. Các khoản dự phòng
        idx += 1
        lines.append((idx, {
            'id': 'line~~04',
            'name': _('   04. Các khoản dự phòng'),
            'level': 2,
            'columns': make_cols(curr['du_phong'], prev['du_phong']),
        }))

        # 05. Lãi/lỗ chênh lệch tỷ giá
        idx += 1
        lines.append((idx, {
            'id': 'line~~05',
            'name': _('   05. Lãi/lỗ chênh lệch tỷ giá'),
            'level': 2,
            'columns': make_cols(curr['cl_ty_gia'], prev['cl_ty_gia']),
        }))

        # 06. Lãi/lỗ từ hoạt động đầu tư
        idx += 1
        lines.append((idx, {
            'id': 'line~~06',
            'name': _('   06. Lãi/lỗ từ hoạt động đầu tư'),
            'level': 2,
            'columns': make_cols(curr['lai_lo_dtu'], prev['lai_lo_dtu']),
        }))

        # 07. Chi phí lãi vay
        idx += 1
        lines.append((idx, {
            'id': 'line~~07',
            'name': _('   07. Chi phí lãi vay'),
            'level': 2,
            'columns': make_cols(curr['chi_phi_lai_vay'], prev['chi_phi_lai_vay']),
        }))

        # 08. Thay đổi vốn lưu động
        idx += 1
        lines.append((idx, {
            'id': 'line~~08',
            'name': _('   08. Thay đổi vốn lưu động'),
            'level': 2,
            'columns': make_cols(0, 0),
        }))

        # 08a. Tăng/giảm các khoản phải thu
        idx += 1
        lines.append((idx, {
            'id': 'line~~08a',
            'name': _('      08a. Tăng/giảm các khoản phải thu'),
            'level': 3,
            'columns': make_cols(curr['tang_giam_phai_thu'], prev['tang_giam_phai_thu']),
        }))

        # 08b. Tăng/giảm hàng tồn kho
        idx += 1
        lines.append((idx, {
            'id': 'line~~08b',
            'name': _('      08b. Tăng/giảm hàng tồn kho'),
            'level': 3,
            'columns': make_cols(curr['tang_giam_hang_ton_kho'], prev['tang_giam_hang_ton_kho']),
        }))

        # 08c. Tăng/giảm các khoản phải trả
        idx += 1
        lines.append((idx, {
            'id': 'line~~08c',
            'name': _('      08c. Tăng/giảm các khoản phải trả (không kể lãi vay)'),
            'level': 3,
            'columns': make_cols(curr['tang_giam_phai_tra'], prev['tang_giam_phai_tra']),
        }))

        # 08d. Tăng/giảm chi phí trả trước
        idx += 1
        lines.append((idx, {
            'id': 'line~~08d',
            'name': _('      08d. Tăng/giảm chi phí trả trước'),
            'level': 3,
            'columns': make_cols(curr['tang_giam_chi_phi_truoc'], prev['tang_giam_chi_phi_truoc']),
        }))

        # 20. Lưu chuyển tiền thuần từ HĐKD
        idx += 1
        lines.append((idx, {
            'id': 'total~~20',
            'name': _('   20. Lưu chuyển tiền thuần từ hoạt động kinh doanh'),
            'level': 1,
            'columns': make_cols(curr['lct_hdkd'], prev['lct_hdkd'], bold=True),
        }))

        # === II. LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG ĐẦU TƯ ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~II',
            'name': _('II. LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG ĐẦU TƯ'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # 21. Tiền mua sắm, xây dựng TSCĐ
        idx += 1
        lines.append((idx, {
            'id': 'line~~21',
            'name': _('21. Tiền mua sắm, xây dựng TSCĐ và các tài sản dài hạn khác'),
            'level': 1,
            'columns': make_cols(curr['mua_tscd'], prev['mua_tscd']),
        }))

        # 22. Tiền thu từ thanh lý TSCĐ
        idx += 1
        lines.append((idx, {
            'id': 'line~~22',
            'name': _('22. Tiền thu từ thanh lý, bán TSCĐ và các tài sản dài hạn khác'),
            'level': 1,
            'columns': make_cols(curr['thu_thanh_ly_tscd'], prev['thu_thanh_ly_tscd']),
        }))

        # 23. Tiền cho vay, mua công cụ nợ
        idx += 1
        lines.append((idx, {
            'id': 'line~~23',
            'name': _('23. Tiền cho vay và mua các công cụ nợ của đơn vị khác'),
            'level': 1,
            'columns': make_cols(curr['cho_vay'], prev['cho_vay']),
        }))

        # 24. Tiền thu hồi cho vay, bán công cụ nợ
        idx += 1
        lines.append((idx, {
            'id': 'line~~24',
            'name': _('24. Tiền thu hồi cho vay, bán công cụ nợ'),
            'level': 1,
            'columns': make_cols(curr['thu_hoi_cho_vay'], prev['thu_hoi_cho_vay']),
        }))

        # 25. Đầu tư vào đơn vị khác
        idx += 1
        lines.append((idx, {
            'id': 'line~~25',
            'name': _('25. Tiền đầu tư vào đơn vị khác'),
            'level': 1,
            'columns': make_cols(curr['dau_tu_khac'], prev['dau_tu_khac']),
        }))

        # 26. Tiền thu hồi đầu tư
        idx += 1
        lines.append((idx, {
            'id': 'line~~26',
            'name': _('26. Tiền thu hồi đầu tư'),
            'level': 1,
            'columns': make_cols(curr['thu_hoi_dau_tu'], prev['thu_hoi_dau_tu']),
        }))

        # 30. Lưu chuyển tiền thuần từ HĐĐT
        idx += 1
        lines.append((idx, {
            'id': 'total~~30',
            'name': _('   30. Lưu chuyển tiền thuần từ hoạt động đầu tư'),
            'level': 1,
            'columns': make_cols(curr['lct_hddt'], prev['lct_hddt'], bold=True),
        }))

        # === III. LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG TÀI CHÍNH ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~III',
            'name': _('III. LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG TÀI CHÍNH'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # 31. Tiền vay nhận được
        idx += 1
        lines.append((idx, {
            'id': 'line~~31',
            'name': _('31. Tiền vay nhận được'),
            'level': 1,
            'columns': make_cols(curr['vay_nhan'], prev['vay_nhan']),
        }))

        # 32. Tiền trả nợ gốc vay
        idx += 1
        lines.append((idx, {
            'id': 'line~~32',
            'name': _('32. Tiền trả nợ gốc vay'),
            'level': 1,
            'columns': make_cols(curr['tra_no_goc'], prev['tra_no_goc']),
        }))

        # 33. Tiền trả nợ thuê tài chính
        idx += 1
        lines.append((idx, {
            'id': 'line~~33',
            'name': _('33. Tiền trả nợ thuê tài chính'),
            'level': 1,
            'columns': make_cols(curr['tra_no_thue_tc'], prev['tra_no_thue_tc']),
        }))

        # 34. Cổ tức đã trả
        idx += 1
        lines.append((idx, {
            'id': 'line~~34',
            'name': _('34. Cổ tức đã trả'),
            'level': 1,
            'columns': make_cols(curr['co_tuc_da_tra'], prev['co_tuc_da_tra']),
        }))

        # 40. Lưu chuyển tiền thuần từ HĐTC
        idx += 1
        lines.append((idx, {
            'id': 'total~~40',
            'name': _('   40. Lưu chuyển tiền thuần từ hoạt động tài chính'),
            'level': 1,
            'columns': make_cols(curr['lct_hdtc'], prev['lct_hdtc'], bold=True),
        }))

        # === TỔNG LƯỢT LƯU CHUYỂN TIỀN THUẦN ===
        idx += 1
        lct_thuan = curr['lct_hdkd'] + curr['lct_hddt'] + curr['lct_hdtc']
        lct_thuan_prev = prev['lct_hdkd'] + prev['lct_hddt'] + prev['lct_hdtc']
        lines.append((idx, {
            'id': 'total~~50',
            'name': _('   LƯU CHUYỂN TIỀN THUẦN TRONG KỲ (20 + 30 + 40)'),
            'level': 0,
            'columns': make_cols(lct_thuan, lct_thuan_prev, bold=True),
        }))

        # 60. Tiền và tương đương tiền đầu kỳ
        idx += 1
        lines.append((idx, {
            'id': 'line~~60',
            'name': _('60. Tiền và tương đương tiền đầu kỳ'),
            'level': 1,
            'columns': make_cols(year_start, prev_year_start),
        }))

        # 61. Ảnh hưởng của thay đổi tỷ giá hối đoái
        idx += 1
        lines.append((idx, {
            'id': 'line~~61',
            'name': _('61. Ảnh hưởng của thay đổi tỷ giá hối đoái'),
            'level': 1,
            'columns': make_cols(curr['cl_ty_gia'], prev['cl_ty_gia']),
        }))

        # 70. Tiền và tương đương tiền cuối kỳ
        idx += 1
        tien_cuoi_ky = year_start + lct_thuan + curr['cl_ty_gia']
        tien_cuoi_ky_prev = prev_year_start + lct_thuan_prev + prev['cl_ty_gia']
        lines.append((idx, {
            'id': 'total~~70',
            'name': _('70. Tiền và tương đương tiền cuối kỳ (50 + 60 + 61)'),
            'level': 1,
            'columns': make_cols(tien_cuoi_ky, tien_cuoi_ky_prev, bold=True),
        }))

        return lines

    def _inject_report_into_xlsx_sheet(self, options, workbook, sheet=None):
        """Inject B03-DN data into an Excel sheet.

        Creates a worksheet with company header, report title, table headers,
        all cash flow lines, and signature block.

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
            sheet = workbook.add_worksheet('B03-DN')

        # Create formats
        format_company = workbook.add_format({'font_name': 'Arial', 'font_size': 10})
        format_title = workbook.add_format({
            'font_name': 'Arial', 'font_size': 14, 'bold': True, 'align': 'center'
        })
        format_section = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'bold': True
        })
        format_total = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'bold': True
        })
        format_normal = workbook.add_format({'font_name': 'Arial', 'font_size': 10})
        format_indented = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'indent': 1
        })
        format_indented2 = workbook.add_format({
            'font_name': 'Arial', 'font_size': 10, 'indent': 2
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
        sheet.set_column(1, 1, 10)   # Mã số
        sheet.set_column(2, 2, 18)   # Năm nay
        sheet.set_column(3, 3, 18)   # Năm trước

        row = 0

        # Company header row 1
        sheet.write(row, 0, company.name or '', format_company)
        sheet.write(row, 3, 'B 03-DN - Thông tư 99/2025/TT-BTC', format_company)
        row += 1

        # Address row 2
        sheet.write(row, 0, 'Địa chỉ: ' + (company.partner_id.street or ''), format_company)
        row += 2

        # Report title row 4
        method = options.get('cash_flow_method', 'indirect')
        method_text = '(Theo phương pháp gián tiếp)' if method == 'indirect' else '(Theo phương pháp trực tiếp)'
        sheet.write(row, 0, 'BÁO CÁO LƯU CHUYỂN TIỀN TỆ', format_title)
        row += 1
        sheet.write(row, 0, method_text, format_company)
        row += 1

        # Date range row 6
        date_from_str = date_from.strftime('%d/%m/%Y') if date_from else ''
        date_to_str = date_to.strftime('%d/%m/%Y') if date_to else ''
        sheet.write(row, 0, f'Kỳ kế toán: từ ngày {date_from_str} đến ngày {date_to_str}', format_company)
        row += 1

        # Unit label
        sheet.write(row, 3, 'Đơn vị tính: VND', format_company)
        row += 2

        # Table headers row 8
        headers = ['Chỉ tiêu', 'Mã số', 'Năm nay', 'Năm trước']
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
            is_section = level == 0
            is_total = 'total~' in line.get('id', '')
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
            if is_section:
                fmt = format_section
                num_fmt = format_number_bold
            elif is_total:
                fmt = format_total
                num_fmt = format_number_bold
            elif level == 2:
                fmt = format_indented
                num_fmt = format_number
            elif level == 3:
                fmt = format_indented2
                num_fmt = format_number
            else:
                fmt = format_normal
                num_fmt = format_number

            # Extract code from id (e.g., 'line~~20' -> '20')
            code = ''
            if '~' in line_id:
                parts = line_id.split('~')
                if len(parts) >= 3:
                    code = parts[2]

            # Write name, code, current, previous
            sheet.write(row, 0, name, fmt)
            sheet.write(row, 1, code, fmt)
            sheet.write(row, 2, curr if curr else 0, num_fmt)
            sheet.write(row, 3, prev if prev else 0, num_fmt)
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

    def _compute_cash_flow(self, domain):
        """Compute cash flow components from account move lines."""
        domain = list(domain) + [('parent_state', '=', 'posted')]
        amls = self.env['account.move.line'].search(domain)

        # Aggregate by account prefix
        prefixes = {}
        for aml in amls:
            code = aml.account_id.code or ''
            for length in range(3, len(code) + 1):
                p = code[:length]
                prefixes[p] = prefixes.get(p, 0) + aml.debit - aml.credit

        def net(code):
            p = str(code).ljust(3, '0')[:3]
            val = prefixes.get(p, 0)
            # Revenue accounts have credit balance → negate
            if str(code).startswith(('5', '7')):
                return -val
            return val

        # Net profit before tax (5xx - 6xx - 8xx)
        loi_nhuan_truoc_thue = net('5') + net('6') + net('7') + net('8')

        # Depreciation (214x credited = depreciation)
        khau_hao = abs(prefixes.get('214', 0))

        # Provisions (229x, 359)
        du_phong = abs(prefixes.get('229', 0)) + abs(prefixes.get('359', 0))

        # FX differences (413)
        cl_ty_gia = prefixes.get('413', 0)

        # Gains/losses from investing activities (5157, 711, 811)
        lai_lo_dtu = -(net('5157') + net('711') + net('811'))

        # Interest expense (635)
        chi_phi_lai_vay = net('635')

        # Working capital changes
        tang_giam_phai_thu = -(prefixes.get('131', 0) + prefixes.get('136', 0) +
                                 prefixes.get('138', 0) + prefixes.get('141', 0))
        tang_giam_hang_ton_kho = -(prefixes.get('151', 0) + prefixes.get('152', 0) +
                                     prefixes.get('153', 0) + prefixes.get('154', 0) +
                                     prefixes.get('155', 0) + prefixes.get('156', 0) +
                                     prefixes.get('157', 0) + prefixes.get('158', 0))
        tang_giam_phai_tra = (prefixes.get('331', 0) + prefixes.get('333', 0) +
                                prefixes.get('334', 0) + prefixes.get('335', 0) +
                                prefixes.get('336', 0) + prefixes.get('337', 0) +
                                prefixes.get('338', 0) + prefixes.get('344', 0))
        tang_giam_chi_phi_truoc = -(prefixes.get('242', 0) + prefixes.get('241', 0))

        # Operating cash flow (indirect method)
        lct_hdkd = (loi_nhuan_truoc_thue + khau_hao + du_phong + cl_ty_gia +
                    lai_lo_dtu - chi_phi_lai_vay + tang_giam_phai_thu +
                    tang_giam_hang_ton_kho + tang_giam_phai_tra + tang_giam_chi_phi_truoc)

        # Investment activities
        mua_tscd = -abs(prefixes.get('211', 0) + prefixes.get('212', 0) +
                         prefixes.get('213', 0))
        thu_thanh_ly_tscd = abs(prefixes.get('711', 0))
        cho_vay = -(prefixes.get('128', 0) + prefixes.get('171', 0))
        thu_hoi_cho_vay = prefixes.get('128', 0) + prefixes.get('171', 0)
        dau_tu_khac = -(prefixes.get('221', 0) + prefixes.get('222', 0) +
                         prefixes.get('228', 0))
        thu_hoi_dau_tu = prefixes.get('221', 0) + prefixes.get('222', 0) + prefixes.get('228', 0)
        lct_hddt = mua_tscd + thu_thanh_ly_tscd + cho_vay + thu_hoi_cho_vay + dau_tu_khac + thu_hoi_dau_tu

        # Financing activities
        vay_nhan = abs(prefixes.get('341', 0) + prefixes.get('343', 0))
        tra_no_goc = -abs(prefixes.get('341', 0) + prefixes.get('343', 0))
        tra_no_thue_tc = 0  # Would need lease contract data
        co_tuc_da_tra = -abs(prefixes.get('332', 0))  # TK 332 cổ tức (TT99)
        lct_hdtc = vay_nhan + tra_no_goc + tra_no_thue_tc + co_tuc_da_tra

        return {
            'loi_nhuan_truoc_thue': loi_nhuan_truoc_thue,
            'khau_hao': khau_hao,
            'du_phong': du_phong,
            'cl_ty_gia': cl_ty_gia,
            'lai_lo_dtu': lai_lo_dtu,
            'chi_phi_lai_vay': chi_phi_lai_vay,
            'tang_giam_phai_thu': tang_giam_phai_thu,
            'tang_giam_hang_ton_kho': tang_giam_hang_ton_kho,
            'tang_giam_phai_tra': tang_giam_phai_tra,
            'tang_giam_chi_phi_truoc': tang_giam_chi_phi_truoc,
            'lct_hdkd': lct_hdkd,
            'mua_tscd': mua_tscd,
            'thu_thanh_ly_tscd': thu_thanh_ly_tscd,
            'cho_vay': cho_vay,
            'thu_hoi_cho_vay': thu_hoi_cho_vay,
            'dau_tu_khac': dau_tu_khac,
            'thu_hoi_dau_tu': thu_hoi_dau_tu,
            'lct_hddt': lct_hddt,
            'vay_nhan': vay_nhan,
            'tra_no_goc': tra_no_goc,
            'tra_no_thue_tc': tra_no_thue_tc,
            'co_tuc_da_tra': co_tuc_da_tra,
            'lct_hdtc': lct_hdtc,
        }

    def _get_cash_at_date(self, domain, date):
        """Get total cash (111 + 112) balance up to a specific date."""
        if date is None:
            return 0
        domain = list(domain) + [('date', '<=', date)]
        domain = list(domain) + [('parent_state', '=', 'posted')]
        amls = self.env['account.move.line'].search(domain)
        total = 0
        for aml in amls:
            code = aml.account_id.code or ''
            if code.startswith(('111', '112')):
                total += aml.debit - aml.credit
        return total
