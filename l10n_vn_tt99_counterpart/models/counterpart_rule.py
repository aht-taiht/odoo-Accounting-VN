# -*- coding: utf-8 -*-
from odoo import fields, models


class L10nVnTT99CounterpartRule(models.Model):
    """Bang config tag<->tag: nhom nao uu tien doi ung voi nhom nao.

    Quan he mot-nhieu: mot source_tag_id lap tren nhieu dong, sequence xep uu tien.
    Chi la goi y xep hang khi 1 dong co nhieu ung vien - khong tra cuu tinh.
    """

    _name = 'l10n_vn_tt99.counterpart.rule'
    _description = 'TT99 Counterpart Mapping Rule'
    _order = 'sequence, id'

    source_tag_id = fields.Many2one(
        'l10n_vn_tt99.account.tag', required=True, ondelete='cascade',
        string='Nhóm nguồn')
    counterpart_tag_id = fields.Many2one(
        'l10n_vn_tt99.account.tag', required=True, ondelete='cascade',
        string='Nhóm đối ứng ưu tiên')
    sequence = fields.Integer(default=10, help='Nhỏ hơn = ưu tiên cao hơn')
    company_id = fields.Many2one('res.company', help='Để trống: áp dụng cho mọi công ty')
    active = fields.Boolean(default=True)

    _unique_tag_pair = models.Constraint(
        'unique(source_tag_id, counterpart_tag_id, company_id)',
        'Cặp nhóm đối ứng này đã có cho công ty.',
    )
