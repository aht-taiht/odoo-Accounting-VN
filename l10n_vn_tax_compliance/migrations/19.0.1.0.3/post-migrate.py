def migrate(cr, version):
    """vat_amount is stored: lines saved while the compute used abs() keep a positive VAT on a negative
    amount. Recompute those lines with the sign kept (amount × rate / 100)."""
    cr.execute("""
        UPDATE l10n_vn_tax_compliance_vat_declaration_line
           SET vat_amount = total_amount * vat_rate::numeric / 100
         WHERE total_amount < 0 AND vat_rate IS NOT NULL
    """)
