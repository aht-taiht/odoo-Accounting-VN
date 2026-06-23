from odoo import api, fields, models

class DetailLedger(models.Model):
    _name = 'l10n_vn_bctc_full.detail_ledger'
    _description = 'Detail ledger by product/category for BCTC'

    name = fields.Char(string='Description', required=True)
    product_id = fields.Many2one('product.product', string='Product')
    category_id = fields.Many2one('product.category', string='Category')
    date = fields.Date(string='Date', required=True)
    document_number = fields.Char(string='Document Number')
    document_type = fields.Selection([
        (' receipt', 'Receipt'),
        ('delivery', 'Delivery'),
        ('adjustment', 'Adjustment'),
        ('inventory', 'Inventory'),
    ], string='Document Type')
    quantity_start = fields.Float(string='Qty Start', digits='Product Unit of Measure')
    quantity_in = fields.Float(string='Qty In', digits='Product Unit of Measure')
    quantity_out = fields.Float(string='Qty Out', digits='Product Unit of Measure')
    quantity_end = fields.Float(string='Qty End', compute='_compute_quantity_end', store=True)
    unit_cost = fields.Float(string='Unit Cost', digits='Product Price')
    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost', store=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    @api.depends('quantity_start', 'quantity_in', 'quantity_out')
    def _compute_quantity_end(self):
        for rec in self:
            rec.quantity_end = rec.quantity_start + rec.quantity_in - rec.quantity_out

    @api.depends('quantity_end', 'unit_cost')
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = rec.quantity_end * rec.unit_cost