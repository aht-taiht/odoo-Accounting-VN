from odoo import api, fields, models

class ProductCategory(models.Model):
    _inherit = 'product.category'

    property_cost_method = fields.Selection(
        selection_add=[('retail', 'Retail Method / Phương pháp giá bán lẻ')],
        ondelete={'retail': 'set standard'}
    )

    retail_margin_ratio = fields.Float(
        string='Gross Margin Ratio (%)',
        digits=(5, 2),
        help='Tỷ lệ lợi nhuận gộp dùng để tính COGS theo phương pháp giá bán lẻ.'
    )
