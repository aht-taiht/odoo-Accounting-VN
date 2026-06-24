# -*- coding: utf-8 -*-
{
    'name': 'Vietnam - TT99 Counterpart Account Engine',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Tu sinh tai khoan doi ung (cap No-Co) cho but toan phuc vu so ke toan TT99',
    'description': 'Engine phan ra but toan thanh cap doi ung (TK No, TK Co, so tien) '
                   'lam nguon cho So Cai / So chi tiet TK / Nhat ky chung. Co che hybrid: '
                   'but toan thuc + Account Tags rieng + bang config tag-tag.',
    'author': 'Your Company',
    'depends': ['l10n_vn_tt99_core'],
    'data': [
        'security/ir.model.access.csv',
        'data/account_tag_data.xml',
        'data/counterpart_rule_data.xml',
        'views/counterpart_views.xml',
        'wizard/recompute_wizard_views.xml',
    ],
    'post_init_hook': '_counterpart_post_init',
    'license': 'LGPL-3',
}
