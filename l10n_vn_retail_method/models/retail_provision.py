from odoo import api, fields, models, _


class RetailProvision(models.Model):
    _name = 'retail.provision'
    _description = _('Retail Method Inventory Provision')

    name = fields.Char(_('Mo ta'), required=True)
    category_id = fields.Many2one('product.category', string=_('Danh muc'))
    provision_amount = fields.Float(_('So tien du phong'), digits=(10, 2))
    date = fields.Date(_('Ngay'))
    state = fields.Selection([
        ('draft', _('Nhap')),
        ('posted', _('Da ghi so')),
    ], default='draft')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
