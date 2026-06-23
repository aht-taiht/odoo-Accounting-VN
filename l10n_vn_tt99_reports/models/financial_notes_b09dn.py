# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99FinancialNotesHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.financial_notes.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'B09-DN Financial Notes Handler for TT99'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate B09-DN (Thuyết minh BCTC) dynamically.

        Structure follows TT99 B09-DN format with comprehensive disclosures.
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        company_id = self.env.company.id

        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        # Current period
        current_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            current_domain += [('date', '>=', date_from), ('date', '<=', date_to)]

        # Previous period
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

        # Year-start domain for some comparisons
        year_start_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from:
            year_start_domain += [('date', '<', date_from)]

        current_balances = self._get_account_balances(current_domain)
        previous_balances = self._get_account_balances(previous_domain)
        year_start_balances = self._get_account_balances(year_start_domain)

        company = self.env.company

        def net(code, balances):
            """Net balance for revenue/expense account."""
            prefix = str(code).ljust(3, '0')[:3]
            val = balances.get(prefix, 0)
            if str(code).startswith(('5', '7')):
                return -val
            return val

        def col(value, css=None):
            result = {'name': value if value is not None else 0}
            if css:
                result['css_class'] = css
            return [result]

        def section_header(name):
            return {
                'id': f'section~~{name}',
                'name': name,
                'level': 0,
                'columns': col(0),
            }

        lines = []
        idx = 0

        # ========== I. THÔNG TIN CHUNG VỀ DOANH NGHIỆP ==========
        idx += 1
        lines.append((idx, section_header(_('I. THÔNG TIN CHUNG VỀ DOANH NGHIỆP'))))

        idx += 1
        lines.append((idx, {
            'id': f'line~~I_1',
            'name': _('1. Tên doanh nghiệp'),
            'level': 1,
            'columns': col(company.name),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~I_2',
            'name': _('2. Mã số thuế'),
            'level': 1,
            'columns': col(company.vat or ''),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~I_3',
            'name': _('3. Địa chỉ trụ sở chính'),
            'level': 1,
            'columns': col(company.partner_id.street or ''),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~I_4',
            'name': _('4. Số điện thoại'),
            'level': 1,
            'columns': col(company.phone or ''),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~I_5',
            'name': _('5. Email'),
            'level': 1,
            'columns': col(company.email or ''),
        }))

        # ========== II. CHÍNH SÁCH KẾ TOÁN ==========
        idx += 1
        lines.append((idx, section_header(_('II. CHÍNH SÁCH KẾ TOÁN ÁP DỤNG'))))

        idx += 1
        lines.append((idx, {
            'id': f'line~~II_1',
            'name': _('1. Đơn vị tiền tệ sử dụng'),
            'level': 1,
            'columns': col(company.currency_id.name or 'VND'),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~II_2',
            'name': _('2. Kỳ kế toán năm'),
            'level': 1,
            'columns': col(_('Năm dương lịch (01/01 - 31/12)')),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~II_3',
            'name': _('3. Phương pháp kế toán'),
            'level': 1,
            'columns': col(_('Kê khai thường xuyên')),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~II_4',
            'name': _('4. Phương pháp tính giá hàng tồn kho'),
            'level': 1,
            'columns': col(_('Nhập trước - Xuất trước (FIFO)')),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~II_5',
            'name': _('5. Phương pháp khấu hao TSCĐ'),
            'level': 1,
            'columns': col(_('Đường thẳng theo thời gian sử dụng ước tính')),
        }))

        # ========== III. THUYẾT MINH TÀI SẢN ==========
        idx += 1
        lines.append((idx, section_header(_('III. THUYẾT MINH TÀI SẢN'))))

        # III.1 Tiền và tương đương tiền
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_1',
            'name': _('1. Tiền và tương đương tiền'),
            'level': 1,
            'columns': col(0),
        }))

        tien_111 = current_balances.get('111', 0)
        tien_112 = current_balances.get('112', 0)
        tien_tq = tien_111 + tien_112
        tien_111_prev = previous_balances.get('111', 0)
        tien_112_prev = previous_balances.get('112', 0)
        tien_tq_prev = tien_111_prev + tien_112_prev

        idx += 1
        lines.append((idx, {
            'id': f'line~~III_1a',
            'name': _('   a) Tiền mặt (TK 111)'),
            'level': 2,
            'columns': col(tien_111),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_1b',
            'name': _('   b) Tiền gửi ngân hàng (TK 112)'),
            'level': 2,
            'columns': col(tien_112),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_1c',
            'name': _('   c) Tổng cộng tiền và tương đương tiền'),
            'level': 2,
            'columns': col(tien_tq, 'bold'),
        }))

        # III.2 Hàng tồn kho
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_2',
            'name': _('2. Hàng tồn kho'),
            'level': 1,
            'columns': col(0),
        }))

        for tk, name in [('151', 'Nguyên liệu, vật liệu'),
                          ('152', 'Công cụ, dụng cụ'),
                          ('153', 'Chi phí sản xuất kinh doanh dở dang'),
                          ('154', 'Thành phẩm'),
                          ('155', 'Hàng hóa'),
                          ('156', 'Hàng gửi bán'),
                          ('157', 'Hàng hóa kho bảo thuế'),
                          ('158', 'Hàng hóa khác')]:
            val = current_balances.get(tk, 0)
            if val:
                idx += 1
                lines.append((idx, {
                    'id': f'line~~III_2_{tk}',
                    'name': f'   {name} (TK {tk})',
                    'level': 2,
                    'columns': col(val),
                }))

        ht_tong = sum(current_balances.get(tk, 0) for tk in ['151', '152', '153', '154', '155', '156', '157', '158'])
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_2_total',
            'name': _('   Tổng cộng hàng tồn kho'),
            'level': 2,
            'columns': col(ht_tong, 'bold'),
        }))

        # III.3 Tài sản cố định
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_3',
            'name': _('3. Tài sản cố định'),
            'level': 1,
            'columns': col(0),
        }))

        nguyen_gia_tscd = (current_balances.get('2111', 0) + current_balances.get('2112', 0) +
                           current_balances.get('2121', 0) + current_balances.get('2122', 0) +
                           current_balances.get('2131', 0) + current_balances.get('2132', 0))
        hao_mon_lk = current_balances.get('2141', 0) + current_balances.get('2142', 0) + current_balances.get('2143', 0)
        gia_tri_con_lai = nguyen_gia_tscd - hao_mon_lk

        idx += 1
        lines.append((idx, {
            'id': f'line~~III_3a',
            'name': _('   a) Nguyên giá TSCĐ'),
            'level': 2,
            'columns': col(nguyen_gia_tscd),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_3b',
            'name': _('   b) Hao mòn lũy kế'),
            'level': 2,
            'columns': col(-hao_mon_lk if hao_mon_lk else hao_mon_lk),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~III_3c',
            'name': _('   c) Giá trị còn lại'),
            'level': 2,
            'columns': col(gia_tri_con_lai),
        }))

        # III.4 Bất động sản đầu tư
        idx += 1
        bdsdt_nguyen_gia = current_balances.get('217', 0)
        bdsdt_hao_mon = current_balances.get('2147', 0)
        bdsdt_con_lai = bdsdt_nguyen_gia - bdsdt_hao_mon
        lines.append((idx, {
            'id': f'line~~III_4',
            'name': _('4. Bất động sản đầu tư'),
            'level': 1,
            'columns': col(bdsdt_con_lai),
        }))

        # III.5 Các khoản phải thu
        idx += 1
        phai_thu_tong = (current_balances.get('131', 0) + current_balances.get('133', 0) +
                          current_balances.get('136', 0) + current_balances.get('138', 0) +
                          current_balances.get('141', 0))
        lines.append((idx, {
            'id': f'line~~III_5',
            'name': _('5. Các khoản phải thu'),
            'level': 1,
            'columns': col(phai_thu_tong),
        }))

        # III.6 Tài sản sinh học (MỚI TT99)
        idx += 1
        ts_sinh_hoc = (current_balances.get('2151', 0) + current_balances.get('2152', 0) +
                        current_balances.get('2153', 0) - current_balances.get('2295', 0))
        lines.append((idx, {
            'id': f'line~~III_6',
            'name': _('6. Tài sản sinh học (TK 215 - MỚI TT99)'),
            'level': 1,
            'columns': col(ts_sinh_hoc),
        }))

        # ========== IV. THUYẾT MINH NGUỒN VỐN ==========
        idx += 1
        lines.append((idx, section_header(_('IV. THUYẾT MINH NGUỒN VỐN'))))

        # IV.1 Vốn chủ sở hữu
        idx += 1
        lines.append((idx, {
            'id': f'line~~IV_1',
            'name': _('1. Vốn chủ sở hữu'),
            'level': 1,
            'columns': col(0),
        }))

        von_co_phieu = current_balances.get('41111', 0) + current_balances.get('41112', 0)
        thang_du = current_balances.get('4112', 0)
        von_khac = current_balances.get('4118', 0)
        cl_danh_gia = current_balances.get('412', 0)
        cl_ty_gia = current_balances.get('413', 0)
        quy_pt = current_balances.get('414', 0) + current_balances.get('418', 0)
        ln_chua_pp = current_balances.get('4211', 0) + current_balances.get('4212', 0)
        co_phieu_mua_lai = -current_balances.get('419', 0)
        tong_vcsh = von_co_phieu + thang_du + von_khac + cl_danh_gia + cl_ty_gia + quy_pt + ln_chua_pp + co_phieu_mua_lai

        for label, val in [
            (_('   a) Vốn cổ phần (TK 411)'), von_co_phieu),
            (_('   b) Thặng dư vốn (TK 4112)'), thang_du),
            (_('   c) Vốn khác (TK 4118 - THAY THẾ TK 441, 466 THEO TT99)'), von_khac),
            (_('   d) Chênh lệch đánh giá tài sản (TK 412)'), cl_danh_gia),
            (_('   e) Chênh lệch tỷ giá (TK 413)'), cl_ty_gia),
            (_('   f) Quỹ đầu tư phát triển (TK 414)'), quy_pt),
            (_('   g) Lợi nhuận chưa phân phối (TK 421)'), ln_chua_pp),
            (_('   h) Cổ phiếu mua lại (TK 419)'), co_phieu_mua_lai),
        ]:
            if val:
                idx += 1
                lines.append((idx, {
                    'id': f'line~~IV_1_{idx}',
                    'name': label,
                    'level': 2,
                    'columns': col(val),
                }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~IV_1_total',
            'name': _('   Tổng cộng vốn chủ sở hữu'),
            'level': 2,
            'columns': col(tong_vcsh, 'bold'),
        }))

        # IV.2 Nợ phải trả
        idx += 1
        lines.append((idx, {
            'id': f'line~~IV_2',
            'name': _('2. Nợ phải trả'),
            'level': 1,
            'columns': col(0),
        }))

        tong_no = (current_balances.get('331', 0) + current_balances.get('332', 0) +
                    current_balances.get('333', 0) + current_balances.get('334', 0) +
                    current_balances.get('335', 0) + current_balances.get('336', 0) +
                    current_balances.get('337', 0) + current_balances.get('338', 0) +
                    current_balances.get('341', 0) + current_balances.get('343', 0) +
                    current_balances.get('344', 0) + current_balances.get('347', 0) +
                    current_balances.get('352', 0) + current_balances.get('353', 0) +
                    current_balances.get('356', 0) + current_balances.get('357', 0))

        no_ngan_han = (current_balances.get('311', 0) + current_balances.get('315', 0) +
                        current_balances.get('317', 0) + current_balances.get('331', 0) +
                        current_balances.get('333', 0) + current_balances.get('334', 0) +
                        current_balances.get('335', 0) + current_balances.get('336', 0) +
                        current_balances.get('337', 0) + current_balances.get('338', 0) +
                        current_balances.get('341', 0) + current_balances.get('343', 0) +
                        current_balances.get('352', 0))
        no_dai_han = tong_no - no_ngan_han

        idx += 1
        lines.append((idx, {
            'id': f'line~~IV_2a',
            'name': _('   a) Nợ ngắn hạn'),
            'level': 2,
            'columns': col(no_ngan_han),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~IV_2b',
            'name': _('   b) Nợ dài hạn'),
            'level': 2,
            'columns': col(no_dai_han if no_dai_han > 0 else 0),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~IV_2_total',
            'name': _('   Tổng cộng nợ phải trả'),
            'level': 2,
            'columns': col(tong_no, 'bold'),
        }))

        # ========== V. DOANH THU VÀ THU NHẬP ==========
        idx += 1
        lines.append((idx, section_header(_('V. DOANH THU VÀ THU NHẬP'))))

        dt_ban_hang = net('511', current_balances)
        dt_tai_chinh = net('515', current_balances)
        thu_nhap_khac = net('711', current_balances)
        tong_dt_thuan = dt_ban_hang - abs(net('521', current_balances))

        idx += 1
        lines.append((idx, {
            'id': f'line~~V_1',
            'name': _('1. Doanh thu bán hàng và cung cấp dịch vụ (TK 511)'),
            'level': 1,
            'columns': col(dt_ban_hang),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~V_2',
            'name': _('2. Doanh thu hoạt động tài chính (TK 515)'),
            'level': 1,
            'columns': col(dt_tai_chinh),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~V_3',
            'name': _('3. Thu nhập khác (TK 711)'),
            'level': 1,
            'columns': col(thu_nhap_khac),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~V_total',
            'name': _('Tổng cộng'),
            'level': 1,
            'columns': col(dt_ban_hang + dt_tai_chinh + thu_nhap_khac, 'bold'),
        }))

        # ========== VI. CHI PHÍ SẢN XUẤT KINH DOANH ==========
        idx += 1
        lines.append((idx, section_header(_('VI. CHI PHÍ SẢN XUẤT KINH DOANH'))))

        gia_von = abs(net('632', current_balances))
        cp_ban_hang = abs(net('641', current_balances))
        cp_ql = abs(net('642', current_balances))
        cp_tai_chinh = abs(net('635', current_balances))
        cp_khac = abs(net('811', current_balances))

        idx += 1
        lines.append((idx, {
            'id': f'line~~VI_1',
            'name': _('1. Giá vốn hàng bán (TK 632)'),
            'level': 1,
            'columns': col(gia_von),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VI_2',
            'name': _('2. Chi phí tài chính (TK 635)'),
            'level': 1,
            'columns': col(cp_tai_chinh),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VI_3',
            'name': _('3. Chi phí bán hàng (TK 641)'),
            'level': 1,
            'columns': col(cp_ban_hang),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VI_4',
            'name': _('4. Chi phí quản lý doanh nghiệp (TK 642)'),
            'level': 1,
            'columns': col(cp_ql),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VI_5',
            'name': _('5. Chi phí khác (TK 811)'),
            'level': 1,
            'columns': col(cp_khac),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VI_total',
            'name': _('Tổng cộng'),
            'level': 1,
            'columns': col(gia_von + cp_ban_hang + cp_ql + cp_tai_chinh + cp_khac, 'bold'),
        }))

        # ========== VII. THUẾ VÀ CÁC KHOẢN PHẢI NỘP ==========
        idx += 1
        lines.append((idx, section_header(_('VII. THUẾ VÀ CÁC KHOẢN PHẢI NỘP NHÀ NƯỚC'))))

        thue_gtgt = current_balances.get('3331', 0)
        thue_ttdb = current_balances.get('3332', 0)
        thue_tndn = abs(current_balances.get('8211', 0))
        thue_tncn = current_balances.get('3335', 0)
        thue_nn_khac = current_balances.get('3338', 0)

        idx += 1
        lines.append((idx, {
            'id': f'line~~VII_1',
            'name': _('1. Thuế GTGT được khấu trừ / phải nộp (TK 3331)'),
            'level': 1,
            'columns': col(thue_gtgt),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VII_2',
            'name': _('2. Thuế tiêu thụ đặc biệt (TK 3332)'),
            'level': 1,
            'columns': col(thue_ttdb),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VII_3',
            'name': _('3. Thuế TNDN hiện hành (TK 8211)'),
            'level': 1,
            'columns': col(thue_tndn),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VII_4',
            'name': _('4. Thuế TNCN (TK 3335)'),
            'level': 1,
            'columns': col(thue_tncn),
        }))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VII_5',
            'name': _('5. Các loại thuế khác (TK 3338)'),
            'level': 1,
            'columns': col(thue_nn_khac),
        }))

        # VII.6 Thuế tối thiểu toàn cầu / Global Minimum Tax (MỚI TT99)
        thue_gmt = abs(current_balances.get('82112', 0))
        idx += 1
        lines.append((idx, {
            'id': f'line~~VII_6',
            'name': _('6. Thuế tối thiểu toàn cầu - GMT (TK 82112 - MỚI TT99)'),
            'level': 1,
            'columns': col(thue_gmt),
        }))

        # ========== VIII. LỢI NHUẬN VÀ PHÂN PHỐI ==========
        idx += 1
        lines.append((idx, section_header(_('VIII. LỢI NHUẬN VÀ PHÂN PHỐI LỢI NHUẬN'))))

        loi_nhuan_truoc_thue = tong_dt_thuan - gia_von - cp_ban_hang - cp_ql + dt_tai_chinh - cp_tai_chinh + thu_nhap_khac - cp_khac
        idx += 1
        lines.append((idx, {
            'id': f'line~~VIII_1',
            'name': _('1. Lợi nhuận trước thuế'),
            'level': 1,
            'columns': col(loi_nhuan_truoc_thue),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~VIII_2',
            'name': _('2. Chi phí thuế TNDN hiện hành (TK 8211)'),
            'level': 1,
            'columns': col(thue_tndn),
        }))

        idx += 1
        lines.append((idx, {
            'id': f'line~~VIII_3',
            'name': _('3. Chi phí thuế TNDN bổ sung - GMT (TK 82112)'),
            'level': 1,
            'columns': col(thue_gmt),
        }))

        loi_nhuan_sau_thue = loi_nhuan_truoc_thue - thue_tndn - thue_gmt
        idx += 1
        lines.append((idx, {
            'id': f'line~~VIII_4',
            'name': _('4. Lợi nhuận sau thuế'),
            'level': 1,
            'columns': col(loi_nhuan_sau_thue, 'bold'),
        }))

        return lines

    def _inject_report_into_xlsx_sheet(self, options, workbook, sheet=None):
        """Inject B09-DN data into an Excel sheet.

        Creates a worksheet with company header, report title, table headers,
        all financial notes lines, and signature block.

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
            sheet = workbook.add_worksheet('B09-DN')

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
        sheet.set_column(1, 1, 18)   # Số cuối năm / Năm nay
        sheet.set_column(2, 2, 18)   # Số đầu năm / Năm trước

        row = 0

        # Company header row 1
        sheet.write(row, 0, company.name or '', format_company)
        sheet.write(row, 2, 'B 09-DN - Thông tư 99/2025/TT-BTC', format_company)
        row += 1

        # Address and Tax ID row 2
        sheet.write(row, 0, 'Địa chỉ: ' + (company.partner_id.street or ''), format_company)
        sheet.write(row, 2, 'Mã số thuế: ' + (company.vat or ''), format_company)
        row += 2

        # Report title row 4
        sheet.write(row, 0, 'BẢN THUYẾT MINH BÁO CÁO TÀI CHÍNH', format_title)
        row += 1

        # Date range row 5
        date_from_str = date_from.strftime('%d/%m/%Y') if date_from else ''
        date_to_str = date_to.strftime('%d/%m/%Y') if date_to else ''
        sheet.write(row, 0, f'Kỳ kế toán: từ ngày {date_from_str} đến ngày {date_to_str}', format_company)
        row += 2

        # Table headers row 7
        headers = ['Thông tin', 'Số cuối năm', 'Số đầu năm']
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
            columns = line.get('columns', [])
            name = line.get('name', '')

            # Get current value
            curr = columns[0].get('name', 0) if len(columns) > 0 else 0
            if curr is None:
                curr = 0

            # Choose format based on line type
            if is_section:
                fmt = format_section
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

            # Write name and value
            sheet.write(row, 0, name, fmt)
            # Check if value is numeric
            if isinstance(curr, (int, float)):
                sheet.write(row, 1, curr, num_fmt)
                sheet.write(row, 2, '', fmt)
            else:
                sheet.write(row, 1, str(curr), fmt)
                sheet.write(row, 2, '', fmt)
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
