from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """19.0.1.0.1 gave default groups on every chart, but the prefixes are the Vietnamese chart's (in the
    generic chart 400000 is sales, not equity). On accounts of companies not on the Vietnamese chart, drop
    a group that is exactly the guessed one — another group was chosen by hand and stays — then re-pair."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    Tag = env['l10n_vn_tt99.account.tag']
    accounts = env['account.account'].search([('counterpart_tag_id', '!=', False)])
    for account in accounts:
        companies = account.company_ids
        if any(c.root_id.chart_template == 'vn' for c in companies):
            continue
        code = account.with_company(companies[:1]).code
        if account.counterpart_tag_id.code == Tag._l10n_vn_default_group_code(code):
            account.counterpart_tag_id = False
    env['account.move']._recompute_counterpart_pairs()
