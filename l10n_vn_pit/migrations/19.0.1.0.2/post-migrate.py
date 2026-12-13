def migrate(cr, version):
    """Brackets shipped by the module were tied to the company active at install time, so other companies
    had none and their PIT came out as 0. Make them shared (company_id empty)."""
    cr.execute("""
        UPDATE l10n_vn_pit_bracket SET company_id = NULL
         WHERE id IN (SELECT res_id FROM ir_model_data
                       WHERE module = 'l10n_vn_pit' AND model = 'l10n_vn.pit.bracket')
    """)
