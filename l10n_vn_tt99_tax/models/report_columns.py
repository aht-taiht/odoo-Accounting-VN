from odoo import models


class L10nVnTT99ReportColumns(models.AbstractModel):
    """Builds dynamic report lines the way Odoo 19's report engine reads them."""
    _name = 'l10n_vn_tt99.report.columns.mixin'
    _description = 'TT99 report line builder'

    def _l10n_vn_line(self, report, options, key, name, level=1, **values):
        """A report line with a generic id built from `key` and one column per report column.

        `values` maps a column's expression label (e.g. ``amount``, ``base_amount``) to its value;
        columns without a value stay blank.
        """
        return {
            'id': report._get_generic_line_id(None, None, markup=key),
            'name': name,
            'level': level,
            'columns': [
                report._build_column_dict(values.get(column['expression_label']), column, options=options)
                for column in options['columns']
            ],
        }

    def _l10n_vn_single_company_options(self, options):
        """Keep only the active company in `options`: the report is a per-company declaration (CIT, PIT)."""
        companies = options.get('companies') or []
        options['companies'] = [c for c in companies if c['id'] == self.env.company.id] or companies[:1]
