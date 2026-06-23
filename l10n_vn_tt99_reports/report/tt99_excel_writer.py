# -*- coding: utf-8 -*-
"""
TT99 Excel Writer - Base class for TT99/2025/TT-BTC Financial Report Excel exports.

Provides common formatting, styling, and utility methods for generating
Excel files that match the official TT99 templates.
"""
import io
from datetime import datetime

from odoo import _


class TT99ExcelWriter:
    """Base class for TT99 Financial Report Excel exports using xlsxwriter."""

    # Column widths matching TT99 templates
    COL_WIDTHS = {
        'indicator': 40,   # Chỉ tiêu
        'code': 12,        # Mã số
        'note': 12,        # Thuyết minh
        'current': 18,     # Năm nay / Số cuối năm
        'previous': 18,    # Năm trước / Số đầu năm
    }

    def __init__(self, workbook, report_name, report_code):
        """Initialize the Excel writer.

        Args:
            workbook: xlsxwriter.Workbook instance
            report_name: Vietnamese report name (e.g., 'BÁO CÁO TÌNH HÌNH TÀI CHÍNH')
            report_code: Report code (e.g., 'B 01-DN')
        """
        self.workbook = workbook
        self.report_name = report_name
        self.report_code = report_code
        self.sheet = None
        self.current_row = 0

        # Create common formats
        self._create_formats()

    def _create_formats(self):
        """Create reusable cell formats."""
        wb = self.workbook

        # Company header style
        self.format_company = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
        })

        # Report title style (bold, larger)
        self.format_title = wb.add_format({
            'font_name': 'Arial',
            'font_size': 14,
            'bold': True,
            'align': 'center',
        })

        # Section header style
        self.format_section = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bold': True,
        })

        # Total line style (bold)
        self.format_total = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bold': True,
        })

        # Normal line style
        self.format_normal = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
        })

        # Indented line style (for detail lines under totals)
        self.format_indented = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'indent': 1,
        })

        # Number format for amounts
        self.format_number = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'num_format': '#,##0',
        })

        # Bold number format for totals
        self.format_number_bold = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bold': True,
            'num_format': '#,##0',
        })

        # Table header style
        self.format_header = wb.add_format({
            'font_name': 'Arial',
            'font_size': 10,
            'bold': True,
            'align': 'center',
            'border': 1,
            'bg_color': '#D9E1F2',  # Light blue background
        })

    def set_worksheet(self, sheet):
        """Set the current worksheet."""
        self.sheet = sheet

    def write_header(self, company, date_from, date_to):
        """Write company header and report title.

        Args:
            company: res.company record
            date_from: Start date
            date_to: End date
        """
        if not self.sheet:
            return

        # Set column widths
        self.sheet.set_column(0, 0, self.COL_WIDTHS['indicator'])
        self.sheet.set_column(1, 1, self.COL_WIDTHS['code'])
        self.sheet.set_column(2, 2, self.COL_WIDTHS['note'])
        self.sheet.set_column(3, 3, self.COL_WIDTHS['current'])
        self.sheet.set_column(4, 4, self.COL_WIDTHS['previous'])

        row = self.current_row

        # Company name
        self.sheet.write(row, 0, company.name or '', self.format_company)
        self.sheet.write(row, 4, self.report_code + ' - Thông tư 99/2025/TT-BTC', self.format_company)
        row += 1

        # Address and Tax ID
        self.sheet.write(row, 0, 'Địa chỉ: ' + (company.partner_id.street or ''), self.format_company)
        self.sheet.write(row, 4, 'Mã số thuế: ' + (company.vat or ''), self.format_company)
        row += 2

        # Report title
        self.sheet.write(row, 0, self.report_name, self.format_title)
        row += 1

        # Date range
        date_from_str = date_from.strftime('%d/%m/%Y') if isinstance(date_from, datetime) else date_from
        date_to_str = date_to.strftime('%d/%m/%Y') if isinstance(date_to, datetime) else date_to
        self.sheet.write(row, 0, f'Kỳ kế toán: từ ngày {date_from_str} đến ngày {date_to_str}', self.format_company)
        row += 2

        self.current_row = row

    def write_table_header(self, headers):
        """Write table column headers.

        Args:
            headers: List of header strings
        """
        if not self.sheet:
            return

        for col, header in enumerate(headers):
            self.sheet.write(self.current_row, col, header, self.format_header)

        self.current_row += 1

    def write_line(self, name, code='', note='', current=0, previous=0, is_total=False, level=1):
        """Write a single data line.

        Args:
            name: Line description
            code: Line code (mã số)
            note: Note reference (thuyết minh)
            current: Current period value
            previous: Previous period value
            is_total: Whether this is a total line
            level: Hierarchy level (1 = normal, 2+ = indented)
        """
        if not self.sheet:
            return

        fmt = self.format_total if is_total else (self.format_indented if level > 1 else self.format_normal)
        num_fmt = self.format_number_bold if is_total else self.format_number

        self.sheet.write(self.current_row, 0, name, fmt)
        self.sheet.write(self.current_row, 1, code, fmt)
        self.sheet.write(self.current_row, 2, note, fmt)
        self.sheet.write(self.current_row, 3, current, num_fmt)
        self.sheet.write(self.current_row, 4, previous, num_fmt)

        self.current_row += 1

    def write_section_header(self, name):
        """Write a section header line.

        Args:
            name: Section name (e.g., 'A. TÀI SẢN NGẮN HẠN')
        """
        if not self.sheet:
            return

        self.sheet.write(self.current_row, 0, name, self.format_section)
        self.current_row += 1

    def write_empty_line(self):
        """Write an empty row."""
        if self.sheet:
            self.current_row += 1

    def write_footer(self):
        """Write the signature block at the bottom."""
        if not self.sheet:
            return

        row = self.current_row + 2

        # Signature placeholders
        self.sheet.write(row, 0, 'Người lập biểu', self.format_company)
        self.sheet.write(row, 1, 'Kế toán trưởng', self.format_company)
        self.sheet.write(row, 2, 'Người đại diện theo pháp luật', self.format_company)

        row += 1
        self.sheet.write(row, 0, '(Ký, họ tên)', self.format_company)
        self.sheet.write(row, 1, '(Ký, họ tên)', self.format_company)
        self.sheet.write(row, 2, '(Ký, họ tên, đóng dấu)', self.format_company)

    def format_value(self, value):
        """Format a numeric value for display."""
        if value is None:
            return 0
        return value
