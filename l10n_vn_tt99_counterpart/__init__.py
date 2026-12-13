# -*- coding: utf-8 -*-
from . import models
from . import wizard


def _counterpart_post_init(env):
    """Gán nhóm đối ứng mặc định cho tài khoản, rồi sinh cặp đối ứng cho bút toán đã ghi sổ."""
    env['l10n_vn_tt99.account.tag']._l10n_vn_assign_default_groups()
    env['account.move']._recompute_counterpart_pairs()
