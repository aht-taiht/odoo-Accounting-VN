# -*- coding: utf-8 -*-
from odoo import models, _
from datetime import datetime


class L10nVnTT99BalanceSheetHandler(models.AbstractModel):
    _name = 'l10n_vn_tt99.balance_sheet.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'B01-DN Balance Sheet Handler for TT99/2025'

    def _custom_options_initializer(self, report, options, previous_options=None):
        super()._custom_options_initializer(report, options, previous_options)
        options['move_type'] = 'all'

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        """Generate B01-DN (Báo cáo tình hình tài chính) dynamically.

        Structure follows TT99/2025 format (B01-DN.xls):

        A. TÀI SẢN NGẮN HẠN (100)
           I. Tiền và tương đương tiền (110)
              1. Tiền (111)
              2. Các khoản tương đương tiền (112)
           II. Đầu tư tài chính ngắn hạn (120)
              1. Chứng khoán kinh doanh (121)
              2. Dự phòng giảm giá chứng khoán kinh doanh (122)
              3. Đầu tư nắm giữ đến ngày đáo hạn ngắn hạn (123)
              4. Dự phòng đầu tư nắm giữ đến ngày đáo hạn (124)
              5. Đầu tư ngắn hạn khác (125)
              6. Dự phòng tổn thất đầu tư ngắn hạn khác (126)
           III. Các khoản phải thu ngắn hạn (130)
              1. Phải thu ngắn hạn của khách hàng (131)
              2. Trả trước cho người bán ngắn hạn (132)
              3. Phải thu nội bộ ngắn hạn (133)
              4. Phải thu theo tiến độ HĐXD (134)
              5. Phải thu ngắn hạn khác (135)
              6. Dự phòng phải thu ngắn hạn khó đòi (136)
              7. Tài sản thiếu chờ xử lý (137)
           IV. Hàng tồn kho (140)
              1. Hàng tồn kho (141)
              2. Dự phòng giảm giá hàng tồn kho (142)
           V. Tài sản sinh học ngắn hạn (150)
              1. Súc vật nuôi lấy sản phẩm một lần ngắn hạn (151)
              2. Cây trồng theo mùa vụ (152)
              3. Dự phòng tổn thất TS sinh học ngắn hạn (153)
           VI. Tài sản ngắn hạn khác (160)
              1. Chi phí chờ phân bổ ngắn hạn (161)
              2. Thuế GTGT được khấu trừ (162)
              3. Thuế và các khoản khác phải thu NN (163)
              4. Giao dịch mua bán lại trái phiếu CP (164)
              5. Tài sản ngắn hạn khác (165)

        B. TÀI SẢN DÀI HẠN (200)
           I. Các khoản phải thu dài hạn (210)
              1. Phải thu dài hạn của khách hàng (211)
              2. Trả trước cho người bán dài hạn (212)
              3. Vốn kinh doanh ở đơn vị trực thuộc (213)
              4. Phải thu nội bộ dài hạn (214)
              5. Tài sản ngắn hạn khác (215)
              7. Dự phòng phải thu dài hạn khó đòi (216)
           II. Tài sản cố định (220)
              1. Tài sản cố định hữu hình (221)
                 - Nguyên giá (222)
                 - Giá trị hao mòn luỹ kế (223)
              2. Tài sản cố định thuê tài chính (224)
                 - Nguyên giá (225)
                 - Giá trị hao mòn luỹ kế (226)
              3. Tài sản cố định vô hình (227)
                 - Nguyên giá
                 - Giá trị hao mòn luỹ kế
           III. Bất động sản đầu tư (230)
           IV. Đầu tư tài chính dài hạn (240)
           V. Tài sản sinh học dài hạn (250)
           VI. Tài sản dài hạn khác (260)
           VII. Chi phí sản xuất kinh doanh dở dang dài hạn (270)

        C. NỢ PHẢI TRẢ (300)
           I. Nợ ngắn hạn (310)
           II. Nợ dài hạn (320)

        D. VỐN CHỦ SỞ HỮU (400)
           I. Vốn chủ sở hữu (410)
           II. Nguồn khác thuộc VCSH (420)
        """
        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')
        company_id = self.env.company.id

        # Parse dates if they are strings
        if isinstance(date_from, str):
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if isinstance(date_to, str):
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()

        # Build domain for current period (year-end balances = cumulative)
        current_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_to:
            current_domain += [('date', '<=', date_to)]

        # Build domain for previous period (same date last year)
        previous_domain = [('company_id', '=', company_id), ('parent_state', '=', 'posted')]
        if date_from and date_to:
            try:
                prev_year = date_from.year - 1
                prev_date_from = date_from.replace(year=prev_year)
                prev_date_to = date_to.replace(year=prev_year)
                previous_domain += [('date', '>=', prev_date_from), ('date', '<=', prev_date_to)]
            except ValueError:
                prev_year = date_from.year - 1
                prev_date_from = date_from.replace(year=prev_year, day=28)
                prev_date_to = date_to.replace(year=prev_year, day=28)
                previous_domain += [('date', '>=', prev_date_from), ('date', '<=', prev_date_to)]

        current_balances = self._get_account_balances(current_domain)
        previous_balances = self._get_account_balances(previous_domain)

        def bal(code, balances):
            """Get balance for account code prefix.

            Tries exact match first, then progressively shorter prefixes.
            """
            if not code:
                return 0
            if code in balances:
                return balances[code]
            for length in range(len(code) - 1, 2, -1):
                prefix = code[:length]
                if prefix in balances:
                    return balances[prefix]
            return balances.get(code[:3], 0)

        def make_cols(curr, prev, bold=False):
            css = 'bold' if bold else None
            return [
                {'name': '', 'css_class': css},
                {'name': '', 'css_class': css},
                {'name': curr if curr else 0, 'css_class': css},
                {'name': prev if prev else 0, 'css_class': css},
            ]

        def detail_line(code, name, curr, prev, level=2):
            """Create a detail line with proper formatting."""
            return {
                'id': f'line~~{code}',
                'name': name,
                'level': level,
                'columns': make_cols(curr, prev),
            }

        lines = []
        idx = 0

        # === A. TÀI SẢN NGẮN HẠN ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~~A',
            'name': _('A. TÀI SẢN NGẮN HẠN'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # A-I: Tiền và tương đương tiền (110)
        tien_111 = bal('111', current_balances)
        tien_112 = bal('112', current_balances)
        tien_111_prev = bal('111', previous_balances)
        tien_112_prev = bal('112', previous_balances)
        tien_110 = tien_111 + tien_112
        tien_110_prev = tien_111_prev + tien_112_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~110',
            'name': _('   I. Tiền và tương đương tiền'),
            'level': 1,
            'columns': make_cols(tien_110, tien_110_prev, bold=True),
        }))

        # 111: Tiền
        idx += 1
        lines.append((idx, detail_line('111', _('      1. Tiền'), tien_111, tien_111_prev)))

        # 112: Các khoản tương đương tiền
        idx += 1
        lines.append((idx, detail_line('112', _('      2. Các khoản tương đương tiền'), tien_112, tien_112_prev)))

        # A-II: Đầu tư tài chính ngắn hạn (120)
        dt_121 = bal('121', current_balances)
        dt_122 = -bal('2291', current_balances)  # Dự phòng giảm giá (credit = negative)
        dt_123 = bal('1281', current_balances) + bal('1282', current_balances)
        dt_124 = -bal('2292', current_balances)
        dt_125 = bal('1288', current_balances)
        dt_126 = -bal('2293', current_balances)
        dt_120 = dt_121 + dt_122 + dt_123 + dt_124 + dt_125 + dt_126

        dt_121_prev = bal('121', previous_balances)
        dt_122_prev = -bal('2291', previous_balances)
        dt_123_prev = bal('1281', previous_balances) + bal('1282', previous_balances)
        dt_124_prev = -bal('2292', previous_balances)
        dt_125_prev = bal('1288', previous_balances)
        dt_126_prev = -bal('2293', previous_balances)
        dt_120_prev = dt_121_prev + dt_122_prev + dt_123_prev + dt_124_prev + dt_125_prev + dt_126_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~120',
            'name': _('   II. Đầu tư tài chính ngắn hạn'),
            'level': 1,
            'columns': make_cols(dt_120, dt_120_prev, bold=True),
        }))

        # 121-126 details
        idx += 1
        lines.append((idx, detail_line('121', _('      1. Chứng khoán kinh doanh'), dt_121, dt_121_prev)))
        idx += 1
        lines.append((idx, detail_line('122', _('      2. Dự phòng giảm giá chứng khoán kinh doanh'), dt_122, dt_122_prev)))
        idx += 1
        lines.append((idx, detail_line('123', _('      3. Đầu tư nắm giữ đến ngày đáo hạn ngắn hạn'), dt_123, dt_123_prev)))
        idx += 1
        lines.append((idx, detail_line('124', _('      4. Dự phòng đầu tư nắm giữ đến ngày đáo hạn'), dt_124, dt_124_prev)))
        idx += 1
        lines.append((idx, detail_line('125', _('      5. Đầu tư ngắn hạn khác'), dt_125, dt_125_prev)))
        idx += 1
        lines.append((idx, detail_line('126', _('      6. Dự phòng tổn thất đầu tư ngắn hạn khác'), dt_126, dt_126_prev)))

        # A-III: Các khoản phải thu ngắn hạn (130)
        pt_131 = bal('131', current_balances)
        pt_132 = bal('132', current_balances)
        pt_133 = bal('133', current_balances) + bal('1363', current_balances)
        pt_134 = bal('134', current_balances)
        pt_135 = bal('135', current_balances)
        pt_136 = -bal('139', current_balances)  # Dự phòng phải thu khó đòi
        pt_137 = bal('138', current_balances) + bal('141', current_balances)
        pt_130 = pt_131 + pt_132 + pt_133 + pt_134 + pt_135 + pt_136 + pt_137

        pt_131_prev = bal('131', previous_balances)
        pt_132_prev = bal('132', previous_balances)
        pt_133_prev = bal('133', previous_balances) + bal('1363', previous_balances)
        pt_134_prev = bal('134', previous_balances)
        pt_135_prev = bal('135', previous_balances)
        pt_136_prev = -bal('139', previous_balances)
        pt_137_prev = bal('138', previous_balances) + bal('141', previous_balances)
        pt_130_prev = pt_131_prev + pt_132_prev + pt_133_prev + pt_134_prev + pt_135_prev + pt_136_prev + pt_137_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~130',
            'name': _('   III. Các khoản phải thu ngắn hạn'),
            'level': 1,
            'columns': make_cols(pt_130, pt_130_prev, bold=True),
        }))

        # 131-137 details
        idx += 1
        lines.append((idx, detail_line('131', _('      1. Phải thu ngắn hạn của khách hàng'), pt_131, pt_131_prev)))
        idx += 1
        lines.append((idx, detail_line('132', _('      2. Trả trước cho người bán ngắn hạn'), pt_132, pt_132_prev)))
        idx += 1
        lines.append((idx, detail_line('133', _('      3. Phải thu nội bộ ngắn hạn'), pt_133, pt_133_prev)))
        idx += 1
        lines.append((idx, detail_line('134', _('      4. Phải thu theo tiến độ hợp đồng xây dựng'), pt_134, pt_134_prev)))
        idx += 1
        lines.append((idx, detail_line('135', _('      5. Phải thu ngắn hạn khác'), pt_135, pt_135_prev)))
        idx += 1
        lines.append((idx, detail_line('136', _('      6. Dự phòng phải thu ngắn hạn khó đòi'), pt_136, pt_136_prev)))
        idx += 1
        lines.append((idx, detail_line('137', _('      7. Tài sản thiếu chờ xử lý'), pt_137, pt_137_prev)))

        # A-IV: Hàng tồn kho (140)
        ht_141 = bal('151', current_balances) + bal('152', current_balances) + bal('153', current_balances) + \
                 bal('154', current_balances) + bal('155', current_balances) + bal('156', current_balances) + \
                 bal('157', current_balances) + bal('158', current_balances)
        ht_142 = -bal('159', current_balances)  # Dự phòng giảm giá hàng tồn kho
        ht_140 = ht_141 + ht_142

        ht_141_prev = bal('151', previous_balances) + bal('152', previous_balances) + bal('153', previous_balances) + \
                      bal('154', previous_balances) + bal('155', previous_balances) + bal('156', previous_balances) + \
                      bal('157', previous_balances) + bal('158', previous_balances)
        ht_142_prev = -bal('159', previous_balances)
        ht_140_prev = ht_141_prev + ht_142_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~140',
            'name': _('   IV. Hàng tồn kho'),
            'level': 1,
            'columns': make_cols(ht_140, ht_140_prev, bold=True),
        }))

        idx += 1
        lines.append((idx, detail_line('141', _('      1. Hàng tồn kho'), ht_141, ht_141_prev)))
        idx += 1
        lines.append((idx, detail_line('142', _('      2. Dự phòng giảm giá hàng tồn kho'), ht_142, ht_142_prev)))

        # A-V: Tài sản sinh học ngắn hạn (150) [MỚI TT99]
        ts_151 = bal('2151', current_balances)
        ts_152 = bal('2152', current_balances)
        ts_153 = -bal('2295', current_balances)  # Dự phòng tổn thất
        ts_150 = ts_151 + ts_152 + ts_153

        ts_151_prev = bal('2151', previous_balances)
        ts_152_prev = bal('2152', previous_balances)
        ts_153_prev = -bal('2295', previous_balances)
        ts_150_prev = ts_151_prev + ts_152_prev + ts_153_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~150',
            'name': _('   V. Tài sản sinh học ngắn hạn [MỚI TT99]'),
            'level': 1,
            'columns': make_cols(ts_150, ts_150_prev, bold=True),
        }))

        idx += 1
        lines.append((idx, detail_line('151', _('      1. Súc vật nuôi lấy sản phẩm một lần ngắn hạn'), ts_151, ts_151_prev)))
        idx += 1
        lines.append((idx, detail_line('152', _('      2. Cây trồng theo mùa vụ hoặc lấy sản phẩm dài hạn'), ts_152, ts_152_prev)))
        idx += 1
        lines.append((idx, detail_line('153', _('      3. Dự phòng tổn thất tài sản sinh học ngắn hạn'), ts_153, ts_153_prev)))

        # A-VI: Tài sản ngắn hạn khác (160)
        ts_161 = bal('142', current_balances) + bal('242', current_balances)
        ts_162 = bal('133', current_balances)  # Thuế GTGT được khấu trừ
        ts_163 = bal('138', current_balances) + bal('141', current_balances)
        ts_164 = 0  # Giao dịch mua bán lại trái phiếu CP
        ts_165 = bal('228', current_balances)
        ts_160 = ts_161 + ts_162 + ts_163 + ts_164 + ts_165

        ts_161_prev = bal('142', previous_balances) + bal('242', previous_balances)
        ts_162_prev = bal('133', previous_balances)
        ts_163_prev = bal('138', previous_balances) + bal('141', previous_balances)
        ts_164_prev = 0
        ts_165_prev = bal('228', previous_balances)
        ts_160_prev = ts_161_prev + ts_162_prev + ts_163_prev + ts_164_prev + ts_165_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~160',
            'name': _('   VI. Tài sản ngắn hạn khác'),
            'level': 1,
            'columns': make_cols(ts_160, ts_160_prev, bold=True),
        }))

        idx += 1
        lines.append((idx, detail_line('161', _('      1. Chi phí chờ phân bổ ngắn hạn'), ts_161, ts_161_prev)))
        idx += 1
        lines.append((idx, detail_line('162', _('      2. Thuế GTGT được khấu trừ'), ts_162, ts_162_prev)))
        idx += 1
        lines.append((idx, detail_line('163', _('      3. Thuế và các khoản khác phải thu Nhà nước'), ts_163, ts_163_prev)))
        idx += 1
        lines.append((idx, detail_line('164', _('      4. Giao dịch mua bán lại trái phiếu Chính phủ'), ts_164, ts_164_prev)))
        idx += 1
        lines.append((idx, detail_line('165', _('      5. Tài sản ngắn hạn khác'), ts_165, ts_165_prev)))

        # Total A: TÀI SẢN NGẮN HẠN (100)
        tong_tsnh = tien_110 + dt_120 + pt_130 + ht_140 + ts_150 + ts_160
        tong_tsnh_prev = tien_110_prev + dt_120_prev + pt_130_prev + ht_140_prev + ts_150_prev + ts_160_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~100',
            'name': _('    TỔNG CỘNG TÀI SẢN NGẮN HẠN (100)'),
            'level': 1,
            'columns': make_cols(tong_tsnh, tong_tsnh_prev, bold=True),
        }))

        # === B. TÀI SẢN DÀI HẠN ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~B',
            'name': _('B. TÀI SẢN DÀI HẠN'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # B-I: Các khoản phải thu dài hạn (210)
        ptdl_211 = bal('211', current_balances)
        ptdl_212 = bal('212', current_balances)
        ptdl_213 = 0  # Vốn kinh doanh ở đơn vị trực thuộc
        ptdl_214 = bal('214', current_balances)
        ptdl_215 = bal('215', current_balances)
        ptdl_216 = -bal('219', current_balances)  # Dự phòng
        ptdl_210 = ptdl_211 + ptdl_212 + ptdl_213 + ptdl_214 + ptdl_215 + ptdl_216

        ptdl_211_prev = bal('211', previous_balances)
        ptdl_212_prev = bal('212', previous_balances)
        ptdl_213_prev = 0
        ptdl_214_prev = bal('214', previous_balances)
        ptdl_215_prev = bal('215', previous_balances)
        ptdl_216_prev = -bal('219', previous_balances)
        ptdl_210_prev = ptdl_211_prev + ptdl_212_prev + ptdl_213_prev + ptdl_214_prev + ptdl_215_prev + ptdl_216_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~210',
            'name': _('   I. Các khoản phải thu dài hạn'),
            'level': 1,
            'columns': make_cols(ptdl_210, ptdl_210_prev, bold=True),
        }))

        idx += 1
        lines.append((idx, detail_line('211', _('      1. Phải thu dài hạn của khách hàng'), ptdl_211, ptdl_211_prev)))
        idx += 1
        lines.append((idx, detail_line('212', _('      2. Trả trước cho người bán dài hạn'), ptdl_212, ptdl_212_prev)))
        idx += 1
        lines.append((idx, detail_line('213', _('      3. Vốn kinh doanh ở đơn vị trực thuộc'), ptdl_213, ptdl_213_prev)))
        idx += 1
        lines.append((idx, detail_line('214', _('      4. Phải thu nội bộ dài hạn'), ptdl_214, ptdl_214_prev)))
        idx += 1
        lines.append((idx, detail_line('215', _('      5. Tài sản ngắn hạn khác'), ptdl_215, ptdl_215_prev)))
        idx += 1
        lines.append((idx, detail_line('216', _('      6. Dự phòng phải thu dài hạn khó đòi'), ptdl_216, ptdl_216_prev)))

        # B-II: Tài sản cố định (220)
        # 221: TSCĐ hữu hình
        tscd_nguyen_gia_221 = bal('2111', current_balances) + bal('2112', current_balances)
        tscd_hao_mon_221 = -bal('2141', current_balances) - bal('2142', current_balances)
        tscd_221 = tscd_nguyen_gia_221 + tscd_hao_mon_221
        tscd_nguyen_gia_221_prev = bal('2111', previous_balances) + bal('2112', previous_balances)
        tscd_hao_mon_221_prev = -bal('2141', previous_balances) - bal('2142', previous_balances)
        tscd_221_prev = tscd_nguyen_gia_221_prev + tscd_hao_mon_221_prev

        # 224: TSCĐ thuê tài chính
        tscd_nguyen_gia_224 = bal('2121', current_balances) + bal('2122', current_balances)
        tscd_hao_mon_224 = -bal('2143', current_balances) - bal('2144', current_balances)
        tscd_224 = tscd_nguyen_gia_224 + tscd_hao_mon_224
        tscd_nguyen_gia_224_prev = bal('2121', previous_balances) + bal('2122', previous_balances)
        tscd_hao_mon_224_prev = -bal('2143', previous_balances) - bal('2144', previous_balances)
        tscd_224_prev = tscd_nguyen_gia_224_prev + tscd_hao_mon_224_prev

        # 227: TSCĐ vô hình
        tscd_nguyen_gia_227 = bal('2131', current_balances) + bal('2132', current_balances)
        tscd_hao_mon_227 = -bal('2145', current_balances) - bal('2146', current_balances)
        tscd_227 = tscd_nguyen_gia_227 + tscd_hao_mon_227
        tscd_nguyen_gia_227_prev = bal('2131', previous_balances) + bal('2132', previous_balances)
        tscd_hao_mon_227_prev = -bal('2145', previous_balances) - bal('2146', previous_balances)
        tscd_227_prev = tscd_nguyen_gia_227_prev + tscd_hao_mon_227_prev

        tscd_220 = tscd_221 + tscd_224 + tscd_227
        tscd_220_prev = tscd_221_prev + tscd_224_prev + tscd_227_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~220',
            'name': _('   II. Tài sản cố định'),
            'level': 1,
            'columns': make_cols(tscd_220, tscd_220_prev, bold=True),
        }))

        # 221: TSCĐ hữu hình
        idx += 1
        lines.append((idx, detail_line('221', _('      1. Tài sản cố định hữu hình'), tscd_221, tscd_221_prev)))
        idx += 1
        lines.append((idx, {
            'id': 'line~~222',
            'name': _('         - Nguyên giá'),
            'level': 3,
            'columns': make_cols(tscd_nguyen_gia_221, tscd_nguyen_gia_221_prev),
        }))
        idx += 1
        lines.append((idx, {
            'id': 'line~~223',
            'name': _('         - Giá trị hao mòn luỹ kế'),
            'level': 3,
            'columns': make_cols(tscd_hao_mon_221, tscd_hao_mon_221_prev),
        }))

        # 224: TSCĐ thuê tài chính
        idx += 1
        lines.append((idx, detail_line('224', _('      2. Tài sản cố định thuê tài chính'), tscd_224, tscd_224_prev)))
        idx += 1
        lines.append((idx, {
            'id': 'line~~225',
            'name': _('         - Nguyên giá'),
            'level': 3,
            'columns': make_cols(tscd_nguyen_gia_224, tscd_nguyen_gia_224_prev),
        }))
        idx += 1
        lines.append((idx, {
            'id': 'line~~226',
            'name': _('         - Giá trị hao mòn luỹ kế'),
            'level': 3,
            'columns': make_cols(tscd_hao_mon_224, tscd_hao_mon_224_prev),
        }))

        # 227: TSCĐ vô hình
        idx += 1
        lines.append((idx, detail_line('227', _('      3. Tài sản cố định vô hình'), tscd_227, tscd_227_prev)))
        idx += 1
        lines.append((idx, {
            'id': 'line~~228',
            'name': _('         - Nguyên giá'),
            'level': 3,
            'columns': make_cols(tscd_nguyen_gia_227, tscd_nguyen_gia_227_prev),
        }))
        idx += 1
        lines.append((idx, {
            'id': 'line~~229',
            'name': _('         - Giá trị hao mòn luỹ kế'),
            'level': 3,
            'columns': make_cols(tscd_hao_mon_227, tscd_hao_mon_227_prev),
        }))

        # B-III: Bất động sản đầu tư (230)
        bdsdt_nguyen_gia = bal('217', current_balances)
        bdsdt_hao_mon = bal('2147', current_balances)  # Already negative
        bdsdt_230 = bdsdt_nguyen_gia + bdsdt_hao_mon
        bdsdt_nguyen_gia_prev = bal('217', previous_balances)
        bdsdt_hao_mon_prev = bal('2147', previous_balances)
        bdsdt_230_prev = bdsdt_nguyen_gia_prev + bdsdt_hao_mon_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~230',
            'name': _('   III. Bất động sản đầu tư'),
            'level': 1,
            'columns': make_cols(bdsdt_230, bdsdt_230_prev, bold=True),
        }))

        # B-IV: Đầu tư tài chính dài hạn (240)
        dt_241 = bal('221', current_balances) + bal('222', current_balances)
        dt_242 = bal('2281', current_balances) + bal('2288', current_balances)
        dt_243 = 0  # Đầu tư khác
        dt_240 = dt_241 + dt_242 + dt_243

        dt_241_prev = bal('221', previous_balances) + bal('222', previous_balances)
        dt_242_prev = bal('2281', previous_balances) + bal('2288', previous_balances)
        dt_243_prev = 0
        dt_240_prev = dt_241_prev + dt_242_prev + dt_243_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~240',
            'name': _('   IV. Đầu tư tài chính dài hạn'),
            'level': 1,
            'columns': make_cols(dt_240, dt_240_prev, bold=True),
        }))

        # B-V: Tài sản sinh học dài hạn (250) [MỚI TT99]
        ts_251 = bal('2153', current_balances)
        ts_252 = 0
        ts_253 = -bal('2295', current_balances)  # Dự phòng
        ts_250 = ts_251 + ts_252 + ts_253
        ts_251_prev = bal('2153', previous_balances)
        ts_252_prev = 0
        ts_253_prev = -bal('2295', previous_balances)
        ts_250_prev = ts_251_prev + ts_252_prev + ts_253_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~250',
            'name': _('   V. Tài sản sinh học dài hạn [MỚI TT99]'),
            'level': 1,
            'columns': make_cols(ts_250, ts_250_prev, bold=True),
        }))

        # B-VI: Tài sản dài hạn khác (260)
        ts_261 = bal('2441', current_balances) + bal('2442', current_balances)
        ts_260 = ts_261
        ts_261_prev = bal('2441', previous_balances) + bal('2442', previous_balances)
        ts_260_prev = ts_261_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~260',
            'name': _('   VI. Tài sản dài hạn khác'),
            'level': 1,
            'columns': make_cols(ts_260, ts_260_prev, bold=True),
        }))

        # B-VII: Chi phí sản xuất kinh doanh dở dang dài hạn (270) [MỚI TT99]
        ts_271 = bal('2411', current_balances) + bal('2412', current_balances) + \
                 bal('2413', current_balances) + bal('2414', current_balances)
        ts_270 = ts_271
        ts_271_prev = bal('2411', previous_balances) + bal('2412', previous_balances) + \
                      bal('2413', previous_balances) + bal('2414', previous_balances)
        ts_270_prev = ts_271_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~270',
            'name': _('   VII. Chi phí sản xuất kinh doanh dở dang dài hạn [MỚI TT99]'),
            'level': 1,
            'columns': make_cols(ts_270, ts_270_prev, bold=True),
        }))

        # Total B: TÀI SẢN DÀI HẠN (200)
        tong_tsdh = ptdl_210 + tscd_220 + bdsdt_230 + dt_240 + ts_250 + ts_260 + ts_270
        tong_tsdh_prev = ptdl_210_prev + tscd_220_prev + bdsdt_230_prev + dt_240_prev + ts_250_prev + ts_260_prev + ts_270_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~200',
            'name': _('    TỔNG CỘNG TÀI SẢN DÀI HẠN (200)'),
            'level': 1,
            'columns': make_cols(tong_tsdh, tong_tsdh_prev, bold=True),
        }))

        # Total Assets = TỔNG CỘNG TÀI SẢN (300 = 100 + 200)
        tong_ts = tong_tsnh + tong_tsdh
        tong_ts_prev = tong_tsnh_prev + tong_tsdh_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~300',
            'name': _('TỔNG CỘNG TÀI SẢN (300 = 100 + 200)'),
            'level': 0,
            'columns': make_cols(tong_ts, tong_ts_prev, bold=True),
        }))

        # === C. NỢ PHẢI TRẢ ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~C',
            'name': _('C. NỢ PHẢI TRẢ'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # C-I: Nợ ngắn hạn (310)
        no_311 = bal('311', current_balances)  # Phải trả người bán
        no_312 = bal('312', current_balances)  # Người mua trả tiền trước
        no_313 = bal('313', current_balances)  # Thuế phải nộp
        no_314 = bal('314', current_balances)  # Phải trả người lao động
        no_315 = bal('315', current_balances)  # Chi phí phải trả
        no_316 = bal('316', current_balances)  # Phải trả nội bộ
        no_317 = bal('317', current_balances)  # Phải trả theo tiến độ HĐXD
        no_318 = bal('318', current_balances)  # Doanh thu chưa thực hiện
        no_319 = bal('319', current_balances)  # Phải trả ngắn hạn khác
        no_320 = 0  # Vay ngắn hạn (nằm trong tài chính)

        no_311_prev = bal('311', previous_balances)
        no_312_prev = bal('312', previous_balances)
        no_313_prev = bal('313', previous_balances)
        no_314_prev = bal('314', previous_balances)
        no_315_prev = bal('315', previous_balances)
        no_316_prev = bal('316', previous_balances)
        no_317_prev = bal('317', previous_balances)
        no_318_prev = bal('318', previous_balances)
        no_319_prev = bal('319', previous_balances)

        # Tổng nợ ngắn hạn = sum of all
        no_310 = no_311 + no_312 + no_313 + no_314 + no_315 + no_316 + no_317 + no_318 + no_319
        no_310_prev = no_311_prev + no_312_prev + no_313_prev + no_314_prev + no_315_prev + no_316_prev + no_317_prev + no_318_prev + no_319_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~310',
            'name': _('   I. Nợ ngắn hạn'),
            'level': 1,
            'columns': make_cols(no_310, no_310_prev, bold=True),
        }))

        # C-II: Nợ dài hạn (320)
        no_321 = bal('321', current_balances)  # Phải trả dài hạn người bán
        no_322 = bal('322', current_balances)  # Phải trả dài hạn khác
        no_323 = 0  # Vay dài hạn
        no_324 = bal('324', current_balances)  # Thuế hoãn lại phải trả
        no_325 = 0  # Dự phòng

        no_321_prev = bal('321', previous_balances)
        no_322_prev = bal('322', previous_balances)
        no_323_prev = 0
        no_324_prev = bal('324', previous_balances)
        no_325_prev = 0

        no_320 = no_321 + no_322 + no_323 + no_324 + no_325
        no_320_prev = no_321_prev + no_322_prev + no_323_prev + no_324_prev + no_325_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~320',
            'name': _('   II. Nợ dài hạn'),
            'level': 1,
            'columns': make_cols(no_320, no_320_prev, bold=True),
        }))

        # Total C: TỔNG NỢ PHẢI TRẢ (400)
        tong_no = no_310 + no_320
        tong_no_prev = no_310_prev + no_320_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~400',
            'name': _('    TỔNG CỘNG NỢ PHẢI TRẢ (400)'),
            'level': 1,
            'columns': make_cols(tong_no, tong_no_prev, bold=True),
        }))

        # === D. VỐN CHỦ SỞ HỮU ===
        idx += 1
        lines.append((idx, {
            'id': 'section~~D',
            'name': _('D. VỐN CHỦ SỞ HỮU'),
            'level': 0,
            'columns': make_cols(0, 0),
        }))

        # D-I: Vốn chủ sở hữu (410)
        vcsh_411 = bal('4111', current_balances) + bal('4112', current_balances)
        vcsh_412 = bal('4113', current_balances)  # Thặng dư vốn
        vcsh_413 = bal('4118', current_balances)  # Vốn khác
        vcsh_414 = bal('412', current_balances)   # Chênh lệch đánh giá tài sản
        vcsh_415 = bal('413', current_balances)   # Chênh lệch tỷ giá
        vcsh_416 = bal('414', current_balances) + bal('418', current_balances)  # Quỹ
        vcsh_417 = -bal('419', current_balances)  # Cổ phiếu mua lại (ghi âm)
        vcsh_418 = bal('4211', current_balances) + bal('4212', current_balances)  # LN chưa phân phối
        vcsh_410 = vcsh_411 + vcsh_412 + vcsh_413 + vcsh_414 + vcsh_415 + vcsh_416 + vcsh_417 + vcsh_418

        vcsh_411_prev = bal('4111', previous_balances) + bal('4112', previous_balances)
        vcsh_412_prev = bal('4113', previous_balances)
        vcsh_413_prev = bal('4118', previous_balances)
        vcsh_414_prev = bal('412', previous_balances)
        vcsh_415_prev = bal('413', previous_balances)
        vcsh_416_prev = bal('414', previous_balances) + bal('418', previous_balances)
        vcsh_417_prev = -bal('419', previous_balances)
        vcsh_418_prev = bal('4211', previous_balances) + bal('4212', previous_balances)
        vcsh_410_prev = vcsh_411_prev + vcsh_412_prev + vcsh_413_prev + vcsh_414_prev + vcsh_415_prev + vcsh_416_prev + vcsh_417_prev + vcsh_418_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~410',
            'name': _('   I. Vốn chủ sở hữu'),
            'level': 1,
            'columns': make_cols(vcsh_410, vcsh_410_prev, bold=True),
        }))

        # D-II: Nguồn khác thuộc VCSH (420)
        vcsh_420 = 0  # Quỹ hỗ trợ tái cơ cấu
        vcsh_420_prev = 0

        idx += 1
        lines.append((idx, {
            'id': 'total~~420',
            'name': _('   II. Nguồn khác thuộc vốn chủ sở hữu'),
            'level': 1,
            'columns': make_cols(vcsh_420, vcsh_420_prev, bold=True),
        }))

        # Total D: TỔNG VỐN CHỦ SỞ HỮU (430)
        tong_vcsh = vcsh_410 + vcsh_420
        tong_vcsh_prev = vcsh_410_prev + vcsh_420_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~430',
            'name': _('    TỔNG CỘNG VỐN CHỦ SỞ HỮU (430)'),
            'level': 1,
            'columns': make_cols(tong_vcsh, tong_vcsh_prev, bold=True),
        }))

        # Total E: TỔNG NGUỒN VỐN (450 = 400 + 430)
        tong_nguon_von = tong_no + tong_vcsh
        tong_nguon_von_prev = tong_no_prev + tong_vcsh_prev

        idx += 1
        lines.append((idx, {
            'id': 'total~~450',
            'name': _('TỔNG CỘNG NGUỒN VỐN (450 = 400 + 430)'),
            'level': 0,
            'columns': make_cols(tong_nguon_von, tong_nguon_von_prev, bold=True),
        }))

        return lines

    def _inject_report_into_xlsx_sheet(self, options, workbook, sheet=None):
        """Inject B01-DN data into an Excel sheet.

        Creates a worksheet with company header, report title, table headers,
        all balance sheet lines, and signature block.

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
            sheet = workbook.add_worksheet('B01-DN')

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
        sheet.set_column(1, 1, 12)   # Mã số
        sheet.set_column(2, 2, 12)  # Thuyết minh
        sheet.set_column(3, 3, 18)   # Số cuối năm
        sheet.set_column(4, 4, 18)   # Số đầu năm

        row = 0

        # Company header row 1
        sheet.write(row, 0, company.name or '', format_company)
        sheet.write(row, 4, 'B 01-DN - Thông tư 99/2025/TT-BTC', format_company)
        row += 1

        # Address and Tax ID row 2
        sheet.write(row, 0, 'Địa chỉ: ' + (company.partner_id.street or ''), format_company)
        sheet.write(row, 4, 'Mã số thuế: ' + (company.vat or ''), format_company)
        row += 2

        # Report title row 4
        sheet.write(row, 0, 'BÁO CÁO TÌNH HÌNH TÀI CHÍNH', format_title)
        row += 1

        # Date range row 5
        date_from_str = date_from.strftime('%d/%m/%Y') if date_from else ''
        date_to_str = date_to.strftime('%d/%m/%Y') if date_to else ''
        sheet.write(row, 0, f'Kỳ kế toán: từ ngày {date_from_str} đến ngày {date_to_str}', format_company)
        row += 2

        # Table headers row 7
        headers = ['TÀI SẢN', 'Mã số', 'Thuyết minh', 'Số cuối năm', 'Số đầu năm']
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
            is_total = 'total~' in line.get('id', '') or (level == 0 and 'TỔNG' in line.get('name', ''))
            columns = line.get('columns', [])
            name = line.get('name', '')
            line_id = line.get('id', '')

            # Get current and previous values
            curr = columns[2].get('name', 0) if len(columns) > 2 else 0
            prev = columns[3].get('name', 0) if len(columns) > 3 else 0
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

            # Extract code from id (e.g., 'line~~111' -> '111', 'total~~100' -> '100')
            code = ''
            if '~' in line_id:
                parts = line_id.split('~')
                if len(parts) >= 3:
                    code = parts[2]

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
        Uses cumulative balance (debit - credit) for the period.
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
