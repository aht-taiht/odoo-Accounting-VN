from odoo import api, fields, models

class ComputeCogsWizard(models.TransientModel):
    _name = 'compute.cogs.wizard'
    _description = 'Compute COGS Wizard'

    category_id = fields.Many2one('product.category', string='Category', required=True)
    date_start = fields.Date(string='Start Date', required=True)
    date_end = fields.Date(string='End Date', required=True)

    def action_compute(self):
        self.ensure_one()
        config = self.env['retail.period.config'].create({
            'category_id': self.category_id.id,
            'date_start': self.date_start,
            'date_end': self.date_end,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'retail.period.config',
            'res_id': config.id,
            'view_mode': 'form',
        }
