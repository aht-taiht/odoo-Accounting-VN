from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCoreTranslations(TransactionCase):
    """The TT99 menu is in English in the store and in Vietnamese, with accents, for Vietnamese users."""

    MENUS = {
        'menu_tt99_bao_cao_tai_chinh': ('Financial Statements', 'Báo cáo tài chính'),
        'menu_tt99_bao_cao_thue': ('Tax Reports', 'Báo cáo thuế'),
        'menu_tt99_chung_tu_ke_toan': ('Accounting Documents', 'Chứng từ kế toán'),
        'menu_tt99_so_ke_toan': ('Accounting Ledgers', 'Sổ kế toán'),
    }

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('vi_VN')
        cls.env['ir.module.module']._load_module_terms(['l10n_vn_tt99_core'], ['vi_VN'])

    def test_menu_headers(self):
        for xmlid, (english, vietnamese) in self.MENUS.items():
            menu = self.env.ref(f'l10n_vn_tt99_core.{xmlid}')
            self.assertEqual(menu.with_context(lang='en_US').name, english, xmlid)
            self.assertEqual(menu.with_context(lang='vi_VN').name, vietnamese, xmlid)
