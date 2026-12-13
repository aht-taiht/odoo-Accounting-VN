TABLES = (
    'l10n_vn_tt99_payroll_sheet',
    'l10n_vn_tt99_fixed_asset_handover',
    'l10n_vn_tt99_fixed_asset_liquidation',
)


def migrate(cr, version):
    """unique(name) was declared with _sql_constraints, which Odoo 19 ignores, so duplicate voucher numbers
    could be saved. Odoo skips a constraint it cannot create (only a warning), so give every duplicate but the
    first its id as a suffix before the module update adds the constraints."""
    for table in TABLES:
        cr.execute("SELECT to_regclass(%s)", (table,))
        if not cr.fetchone()[0]:
            continue
        cr.execute(f"""
            UPDATE {table} t SET name = t.name || ' (' || t.id || ')'
              FROM (SELECT name, min(id) AS keep FROM {table} GROUP BY name HAVING count(*) > 1) d
             WHERE t.name = d.name AND t.id <> d.keep
        """)
