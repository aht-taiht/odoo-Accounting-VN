from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Up to 19.0.1.0.0 no account had a counterpart group, so every move was paired by code order only
    (a sale with its cost of goods came out as 131/156), and pairs stayed on moves reset to draft or
    cancelled. Give accounts their default group, drop pairs of moves that are not posted, re-pair the
    posted moves."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['l10n_vn_tt99.account.tag']._l10n_vn_assign_default_groups()
    Pair = env['l10n_vn_tt99.counterpart.pair']
    Pair.search([('move_id.state', '!=', 'posted')]).unlink()
    env['account.move']._recompute_counterpart_pairs()
