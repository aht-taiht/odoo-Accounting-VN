# -*- coding: utf-8 -*-
"""
Migration to fix B03-DN and B09-DN Access Error.

Problem: Reports were originally created with root_report_id pointing to Odoo's
built-in cash flow and general ledger reports. When the XML was updated to
remove root_report_id, the database records still had the old reference,
causing Access Error in web client when trying to load report data.

Solution: Clear any stale root_report_id references and ensure reports
are properly configured as standalone reports.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Clear stale root_report_id from B03-DN and B09-DN reports."""
    if not version:
        return

    _logger.info("Starting B03-DN/B09-DN Access Error fix migration...")

    # Clear root_report_id from cash flow report (B03-DN)
    cr.execute("""
        UPDATE account_report
        SET root_report_id = NULL
        WHERE id IN (
            SELECT id FROM account_report
            WHERE name = 'Bao cao luu chuyen tien te'
              OR name = 'Bao cao luu chuyen tien te (B 03-DN)'
        )
        AND root_report_id IS NOT NULL
    """)
    b03_updated = cr.rowcount
    _logger.info(f"Updated {b03_updated} B03-DN report(s) to remove root_report_id")

    # Clear root_report_id from financial notes report (B09-DN)
    cr.execute("""
        UPDATE account_report
        SET root_report_id = NULL
        WHERE id IN (
            SELECT id FROM account_report
            WHERE name = 'Ban thuyet minh BCTC'
              OR name = 'Ban thuyet minh BCTC (B 09-DN)'
        )
        AND root_report_id IS NOT NULL
    """)
    b09_updated = cr.rowcount
    _logger.info(f"Updated {b09_updated} B09-DN report(s) to remove root_report_id")

    # Also ensure the country_id is set correctly for Vietnam
    cr.execute("""
        UPDATE account_report
        SET country_id = (SELECT id FROM res_country WHERE code = 'VN' LIMIT 1)
        WHERE name IN ('Bao cao luu chuyen tien te (B 03-DN)', 'Ban thuyet minh BCTC (B 09-DN)')
          AND (country_id IS NULL OR country_id != (SELECT id FROM res_country WHERE code = 'VN' LIMIT 1))
    """)
    _logger.info("Ensured Vietnam country_id is set for B03-DN and B09-DN")

    _logger.info("B03-DN/B09-DN Access Error fix migration completed.")