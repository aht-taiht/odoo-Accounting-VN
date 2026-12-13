from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Trước 19.0.1.0.4 bảng lương và biên bản TSCĐ không có công ty; -u điền công ty chính cho mọi phiếu cũ.
    Chuyển từng phiếu sang công ty của phòng ban / nhân viên / tài sản, sau cùng là của người lập."""
    env = api.Environment(cr, SUPERUSER_ID, {'active_test': False})
    for sheet in env['l10n_vn_tt99.payroll_sheet'].search([]):
        company = (sheet.department_id.company_id
                   or sheet.line_ids.employee_id.company_id[:1]
                   or sheet.prepared_by.company_id)
        if company and company != sheet.company_id:
            sheet.company_id = company
    for doc in env['l10n_vn_tt99.fixed_asset_handover'].search([]):
        company = doc.asset_id.company_id or doc.handover_to.company_id or doc.prepared_by.company_id
        if company and company != doc.company_id:
            doc.company_id = company
    for doc in env['l10n_vn_tt99.fixed_asset_liquidation'].search([]):
        company = doc.asset_id.company_id or doc.prepared_by.company_id
        if company and company != doc.company_id:
            doc.company_id = company
