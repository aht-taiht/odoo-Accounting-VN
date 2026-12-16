from odoo.exceptions import AccessError, UserError

MANAGER_GROUP = 'account.group_account_manager'


def is_manager(env):
    return env.su or env.user.has_group(MANAGER_GROUP)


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
        raise UserError(env._("The number sequence %(code)s is missing.", code=code))
    template.copy({'company_id': company.id, 'number_next': 1})
    return Sequence.next_by_code(code)


def forbid_renumbering(records, vals, field):
    """A number given by the sequence stays: only an accounting advisor corrects it."""
    if field not in vals or is_manager(records.env):
        return
    if any(record[field] and record[field] != vals[field] for record in records):
        raise AccessError(records.env._("Only an accounting advisor can change the number of a document."))
