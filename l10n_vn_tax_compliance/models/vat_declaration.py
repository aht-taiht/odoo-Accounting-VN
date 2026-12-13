from odoo import _, api, fields, models
from odoo.exceptions import UserError


class VatDeclaration(models.Model):
    _name = 'l10n_vn_tax_compliance.vat_declaration'
    _description = 'VAT Declaration with GDT XML Export'

    name = fields.Char('So phieu khai thue', required=True)
    period = fields.Char('Ky thue', required=True)  # MM/YYYY
    company_id = fields.Many2one('res.company', string='Cong ty', required=True, default=lambda self: self.env.company)
    line_ids = fields.One2many('l10n_vn_tax_compliance.vat_declaration_line', 'declaration_id', string='Dong')
    xml_file = fields.Binary('File XML GDT', readonly=True, attachment=False)
    xml_filename = fields.Char('Ten file XML', readonly=True)
    state = fields.Selection([
        ('draft', 'Nhap'),
        ('exported', 'Da xuat'),
    ], default='draft')

    def action_export_gdt_xml(self):
        """The eTax XML (01/GTGT) is not implemented yet: say so rather than export an empty file."""
        raise UserError(_("Chưa hỗ trợ xuất XML tờ khai GTGT theo mẫu eTax."))


class VatDeclarationLine(models.Model):
    _name = 'l10n_vn_tax_compliance.vat_declaration_line'
    _description = 'VAT Declaration Line'

    declaration_id = fields.Many2one('l10n_vn_tax_compliance.vat_declaration', string='Khai thue', required=True)
    product_name = fields.Char('Ten san pham/dich vu')
    quantity = fields.Float('So luong')
    unit_price = fields.Float('Don gia')
    total_amount = fields.Float('Thanh tien')
    vat_rate = fields.Selection([
        ('0', '0%'),
        ('5', '5%'),
        ('8', '8%'),
        ('10', '10%'),
    ], string='Ty le thue GTGT', default='10')
    vat_amount = fields.Float('Tien thue GTGT', compute='_compute_vat', store=True)
    company_id = fields.Many2one('res.company', related='declaration_id.company_id', string='Cong ty')

    @api.depends('total_amount', 'vat_rate')
    def _compute_vat(self):
        for line in self:
            # Keep the sign: a negative line (adjustment, credit) lowers the VAT.
            line.vat_amount = line.total_amount * float(line.vat_rate) / 100
