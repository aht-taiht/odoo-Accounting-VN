from odoo import SUPERUSER_ID, api

# Tên nhóm mặc định trước 19.0.1.0.3 (không dấu). Dữ liệu noupdate nên -u không tự đổi tên.
RENAMED = {
    'tag_cash': ('Tien mat', 'Tiền mặt'),
    'tag_bank': ('Tien gui ngan hang', 'Tiền gửi ngân hàng'),
    'tag_ar': ('Phai thu khach hang', 'Phải thu khách hàng'),
    'tag_ap': ('Phai tra nha cung cap', 'Phải trả nhà cung cấp'),
    'tag_inventory': ('Hang ton kho', 'Hàng tồn kho'),
    'tag_expense': ('Chi phi / Gia von', 'Chi phí / Giá vốn'),
    'tag_tax': ('Thue', 'Thuế'),
    'tag_equity': ('Von / Quy', 'Vốn / Quỹ'),
}


def migrate(cr, version):
    """Thêm dấu cho tên nhóm đối ứng mặc định; tên người dùng đã đổi tay thì giữ nguyên."""
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    for xmlid, (old, new) in RENAMED.items():
        tag = env.ref(f'l10n_vn_tt99_counterpart.{xmlid}', raise_if_not_found=False)
        if tag and tag.name == old:
            tag.name = new
