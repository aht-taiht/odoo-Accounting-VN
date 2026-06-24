# -*- coding: utf-8 -*-
from odoo import fields, models


class L10nVnTT99AccountTag(models.Model):
    """Nhom tai khoan (phuc vu xac dinh tai khoan doi ung).

    Model rieng, quan he m2o voi account.account (moi TK dung 1 nhom) - tach
    khoi account.account.tag (m2m, dung chung voi thue/BCTC).
    """

    _name = 'l10n_vn_tt99.account.tag'
    _description = 'TT99 Account Group (counterpart)'
    _order = 'code, name'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(help='Ma ngan de seed/tham chieu (vd CASH, AR, REV)')
    company_id = fields.Many2one('res.company', help='De trong = ap dung moi cong ty')
    active = fields.Boolean(default=True)
