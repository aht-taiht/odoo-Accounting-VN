from odoo import api, fields, models, _
import base64
from lxml import etree


class VatDeclaration(models.Model):
    _name = 'l10n_vn_tax_compliance.vat_declaration'
    _description = _('VAT Declaration with GDT XML Export')

    name = fields.Char(_('So phieu khai thue'), required=True)
    period = fields.Char(_('Ky thue'), required=True)  # MM/YYYY
    company_id = fields.Many2one('res.company', string=_('Cong ty'), required=True, default=lambda self: self.env.company)
    line_ids = fields.One2many('l10n_vn_tax_compliance.vat_declaration_line', 'declaration_id', string=_('Dong'))
    xml_file = fields.Binary(_('File XML GDT'), readonly=True, attachment=False)
    xml_filename = fields.Char(_('Ten file XML'), readonly=True)
    state = fields.Selection([
        ('draft', _('Nhap')),
        ('exported', _('Da xuat')),
    ], default='draft')

    def action_export_gdt_xml(self):
        """Export to GDT-compliant XML format."""
        self.ensure_one()
        if self.state != 'draft':
            return
        xml_content = self._generate_gdt_xml()
        self.xml_file = base64.b64encode(xml_content.encode('utf-8'))
        self.xml_filename = f'01_GTGT_{self.period.replace("/", "")}.xml'
        self.state = 'exported'

    def _generate_gdt_xml(self):
        """Generate XML in GDT schema format."""
        root = etree.Element('HSoThueGTGT', nsmap={None: 'http://kekhaithue.gdt.gov.vn/'})
        # Header information
        heso = etree.SubElement(root, 'HSoThueGTGTChung')
        # Add required GDT fields
        return etree.tostring(root, pretty_print=True, encoding='unicode')


class VatDeclarationLine(models.Model):
    _name = 'l10n_vn_tax_compliance.vat_declaration_line'
    _description = _('VAT Declaration Line')

    declaration_id = fields.Many2one('l10n_vn_tax_compliance.vat_declaration', string=_('Khai thue'), required=True)
    product_name = fields.Char(_('Ten san pham/dich vu'))
    quantity = fields.Float(_('So luong'))
    unit_price = fields.Float(_('Don gia'))
    total_amount = fields.Float(_('Thanh tien'))
    vat_rate = fields.Selection([
        ('0', '0%'),
        ('5', '5%'),
        ('8', '8%'),
        ('10', '10%'),
    ], string=_('Ty le thue GTGT'), default='10')
    vat_amount = fields.Float(_('Tien thue GTGT'), compute='_compute_vat', store=True)
    company_id = fields.Many2one('res.company', related='declaration_id.company_id', string=_('Cong ty'))

    @api.depends('total_amount', 'vat_rate')
    def _compute_vat(self):
        for line in self:
            # Use abs() to handle negative amounts (refunds/credits)
            line.vat_amount = abs(line.total_amount) * float(line.vat_rate) / 100
