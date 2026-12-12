from odoo import api, fields, models, _


class RetailProvision(models.Model):
    _name = 'retail.provision'
    _description = 'Retail Method Inventory Provision'

    name = fields.Char('Mo ta', required=True)
    category_id = fields.Many2one('product.category', string='Danh muc')
    provision_amount = fields.Float('So tien du phong', digits=(10, 2))
    date = fields.Date('Ngay')
    state = fields.Selection([
        ('draft', 'Nhap'),
        ('posted', 'Da ghi so'),
    ], default='draft')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
