from odoo import api, fields, models, _
from odoo.exceptions import UserError

class RetailPeriodConfig(models.Model):
    _name = 'retail.period.config'
    _description = 'Retail Method Period Configuration'
    _order = 'date_start desc'

    name = fields.Char(string='Period Name', required=True, compute='_compute_name', store=True, precompute=True)
    category_id = fields.Many2one('product.category', string='Product Category', required=True)
    date_start = fields.Date(string='Start Date', required=True)
    date_end = fields.Date(string='End Date', required=True)

    opening_stock_cost = fields.Float(string='Tồn đầu kỳ (giá mua)', digits=(10, 2))
    opening_stock_retail = fields.Float(string='Tồn đầu kỳ (giá bán)', digits=(10, 2))
    purchases_cost = fields.Float(string='Nhập trong kỳ (giá mua)', digits=(10, 2), compute='_compute_purchases', store=True)
    purchases_retail = fields.Float(string='Nhập trong kỳ (giá bán)', digits=(10, 2), compute='_compute_purchases', store=True)
    retail_sales = fields.Float(string='Doanh thu bán lẻ', digits=(10, 2), compute='_compute_retail_sales', store=True)

    computed_margin_ratio = fields.Float(string='Tỷ lệ lợi nhuận gộp (%)', digits=(5, 2), compute='_compute_ratios', store=True)
    computed_cogs = fields.Float(string='Giá vốn hàng bán (COGS)', digits=(10, 2), compute='_compute_cogs', store=True)
    ending_inventory_cost = fields.Float(string='Tồn cuối kỳ (giá mua)', digits=(10, 2), compute='_compute_cogs', store=True)

    state = fields.Selection([
        ('draft', 'Nháp'),
        ('computed', 'Đã tính'),
        ('posted', 'Đã ghi sổ'),
    ], default='draft', required=True)

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    @api.depends('category_id', 'date_start')
    def _compute_name(self):
        for rec in self:
            if rec.category_id and rec.date_start:
                rec.name = f"{rec.category_id.name} — {rec.date_start.strftime('%m/%Y')}"
            else:
                rec.name = False

    @api.depends('category_id', 'date_start', 'date_end')
    def _compute_purchases(self):
        for rec in self:
            moves = self.env['stock.move'].search([
                ('product_id.categ_id', '=', rec.category_id.id),
                ('state', '=', 'done'),
                ('date', '>=', rec.date_start),
                ('date', '<=', rec.date_end),
                ('location_dest_id.usage', '=', 'internal'),
            ])
            rec.purchases_cost = sum(moves.mapped('value'))
            rec.purchases_retail = sum(m.product_qty * m.product_id.list_price for m in moves)

    @api.depends('category_id', 'date_start', 'date_end')
    def _compute_retail_sales(self):
        for rec in self:
            pos_lines = self.env['pos.order.line'].search([
                ('product_id.categ_id', '=', rec.category_id.id),
                ('order_id.date_order', '>=', rec.date_start),
                ('order_id.date_order', '<=', rec.date_end),
                ('order_id.state', 'in', ['paid', 'done', 'invoiced']),
            ])
            rec.retail_sales = sum(pos_lines.mapped('price_subtotal'))

    @api.depends('opening_stock_cost', 'purchases_cost', 'opening_stock_retail', 'purchases_retail', 'retail_sales')
    def _compute_ratios(self):
        for rec in self:
            total_cost = rec.opening_stock_cost + rec.purchases_cost
            total_retail = rec.opening_stock_retail + rec.purchases_retail
            if total_retail:
                rec.computed_margin_ratio = (total_retail - total_cost) / total_retail * 100
            else:
                rec.computed_margin_ratio = 0.0

    @api.depends('retail_sales', 'computed_margin_ratio', 'opening_stock_cost', 'purchases_cost')
    def _compute_cogs(self):
        for rec in self:
            cost_to_retail = 100 - rec.computed_margin_ratio
            rec.computed_cogs = rec.retail_sales * cost_to_retail / 100
            rec.ending_inventory_cost = (rec.opening_stock_cost + rec.purchases_cost) - rec.computed_cogs

    def action_compute_cogs(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_('Chỉ có thể tính cho kỳ ở trạng thái Nháp'))
        self.state = 'computed'
