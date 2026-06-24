# -*- coding: utf-8 -*-
from . import models
from . import wizard


def _counterpart_post_init(env):
    """Backfill: sinh cap doi ung cho but toan posted da co khi cai module."""
    env['account.move']._recompute_counterpart_pairs()
