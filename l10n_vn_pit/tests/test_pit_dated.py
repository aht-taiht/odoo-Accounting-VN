from datetime import date

from psycopg2 import IntegrityError

from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestPITDated(TransactionCase):
    """Biểu thuế và giảm trừ theo ngày hiệu lực (2025: 7 bậc, 11/4,4 tr; từ 01/01/2026: 5 bậc, 15,5/6,2 tr)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Bracket = cls.env['l10n_vn.pit.bracket']

    def _pit(self, on_date, gross=30_000_000, insurance=3_150_000, dependents=0):
        return self.Bracket.compute_pit_from_gross(gross, insurance, dependents, on_date=on_date)

    def test_pit_2025_month(self):
        # 30.000.000 − 3.150.000 − 11.000.000 = 15.850.000 → 5tr×5% + 5tr×10% + 5,85tr×15%
        self.assertEqual(self._pit(date(2025, 11, 30)), 1_627_500)

    def test_pit_2026_month(self):
        # 30.000.000 − 3.150.000 − 15.500.000 = 11.350.000 → 10tr×5% + 1,35tr×10%
        self.assertEqual(self._pit(date(2026, 3, 31)), 635_000)

    def test_pit_year_boundary(self):
        self.assertEqual(self._pit(date(2025, 12, 31)), 1_627_500)
        self.assertEqual(self._pit(date(2026, 1, 1)), 635_000)

    def test_second_company_has_brackets(self):
        company_2 = self.env['res.company'].create({'name': 'PIT company 2'})
        # 10tr×5% + 20tr×10% + 20tr×20%
        self.assertEqual(self.Bracket.compute_pit(50_000_000, company_2, date(2026, 3, 31)), 6_500_000)

    def test_non_resident_flat_20(self):
        employee = self.env['hr.employee'].create({
            'name': 'Non-resident', 'pit_calculation_method': 'non_resident', 'pit_dependents_count': 1})
        tax = self.Bracket.compute_pit_for_employee(employee, 40_000_000, 4_000_000, on_date=date(2026, 3, 31))
        self.assertEqual(tax, 8_000_000)

    def test_date_is_required(self):
        # Without a date, a December 2025 payroll run in January 2026 would silently use the 2026 table.
        with self.assertRaises(ValueError):
            self.Bracket.compute_pit_from_gross(30_000_000, 3_150_000)

    def test_shared_bracket_duplicate_refused(self):
        # A shared row has no company; NULLs are distinct in a plain unique constraint.
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            self.Bracket.create({'name': 'dup', 'threshold_from': 0, 'threshold_to': 10_000_000, 'rate': 5,
                                 'effective_date': '2026-01-01', 'company_id': False})
            self.env.flush_all()

    def test_shared_deduction_duplicate_refused(self):
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            self.env['l10n_vn_pit.deduction'].create({
                'effective_date': '2026-01-01', 'self_amount': 1, 'dependent_amount': 1, 'company_id': False})
            self.env.flush_all()
