# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.tests import TransactionCase

DEVICES = {
    'macbook_air_m1': ('laptops', 'a', 94, 649),
    'thinkpad_t14': ('laptops', 'b', 86, 429),
    'dell_xps_13': ('laptops', 'parts', 41, 149),
    'iphone_13_pro': ('phones', 'a', 91, 499),
    'pixel_6': ('phones', 'c', 78, 179),
    'fairphone_4': ('phones', 'b', 88, 289),
    'ipad_10_2': ('tablets', 'b', 89, 219),
    'galaxy_tab_s8_ultra': ('tablets', 'a', 97, 599),
    'usb_c_charger_20w': ('accessories', 'a', 0, 12),
    'airpods_pro_2': ('accessories', 'b', 0, 129),
}
ODOO_MODULES = ('product', 'sale', 'delivery', 'website_sale')


class TestSampleData(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env.ref('base.module_take_ownership').demo:
            cls.skipTest(cls, "take_ownership was installed without demo data")

    def test_devices(self):
        for name, (category, grade, battery_health, price) in DEVICES.items():
            with self.subTest(device=name):
                device = self.env.ref(f'take_ownership.product_template_{name}')
                self.assertTrue(device.active)
                self.assertTrue(device.is_published)
                self.assertTrue(device.image_1920)
                self.assertEqual(device.condition_grade, grade)
                self.assertEqual(device.battery_health, battery_health)
                self.assertEqual(device.tracks_battery_health, category != 'accessories')
                self.assertEqual(device.list_price, price)
                self.assertEqual(
                    device.categ_id, self.env.ref(f'take_ownership.product_category_{category}'))
                self.assertEqual(
                    device.public_categ_ids,
                    self.env.ref(f'take_ownership.product_public_category_{category}'),
                )

    def test_odoo_demo_products_are_archived(self):
        kept = (
            self.env.ref('delivery.product_product_delivery').product_tmpl_id
            + self.env.ref('website_sale.product_donation')
        )
        self.assertEqual(kept.mapped('active'), [True, True])
        product_ids = self.env['ir.model.data'].search([
            ('module', 'in', ODOO_MODULES),
            ('model', '=', 'product.template'),
        ]).mapped('res_id')
        active_products = self.env['product.template'].search([('id', 'in', product_ids)])
        self.assertEqual(active_products, kept)

    def test_only_standard_delivery_is_active(self):
        self.assertTrue(self.env.ref('delivery.free_delivery_carrier').active)
        self.assertFalse(self.env.ref('delivery.delivery_carrier').active)
        self.assertFalse(self.env.ref('delivery.delivery_local_delivery').active)
