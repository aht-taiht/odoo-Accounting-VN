from odoo import _
from odoo.exceptions import UserError


def next_document_number(env, code, company):
    """Next number of the TT99 voucher sequence `code` for `company`.

    The module ships one sequence per voucher type, owned by the company active at install time; another
    company gets its own copy, starting at 1, the first time it numbers that voucher type.
    """
    Sequence = env['ir.sequence'].sudo().with_company(company)
    number = Sequence.next_by_code(code)
    if number:
        return number
    template = Sequence.search([('code', '=', code)], order='id', limit=1)
    if not template:
        raise UserError(_("Thiếu dãy số chứng từ %(code)s.", code=code))
    template.copy({'company_id': company.id, 'number_next': 1})
    return Sequence.next_by_code(code)
