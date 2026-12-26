# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.tests import HttpCase, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged('post_install', '-at_install')
class TestProductPage(HttpCase, BaseCommon):
    """The visitor is never signed in: no test calls `authenticate`."""

    _test_user_groups = ('product.group_product_manager',)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        phones, accessories = cls.env['product.category'].create([
            {'name': "Test Phones", 'tracks_battery_health': True},
            {'name': "Test Accessories"},
        ])
        cls.phone, cls.accessory, cls.ungraded = cls.env['product.template'].create([{
            'name': "Test Phone",
            'categ_id': phones.id,
            'condition_grade': 'b',
            'battery_health': 87,
            'list_price': 100,
            'website_published': True,
        }, {
            'name': "Test Charger",
            'categ_id': accessories.id,
            'condition_grade': 'a',
            'battery_health': 50,
            'list_price': 10,
            'website_published': True,
        }, {
            'name': "Test Imported Phone",
            'categ_id': phones.id,
            'list_price': 100,
            'website_published': True,
        }])

    def _get_page(self, product):
        response = self.url_open(product.website_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn(product.name, response.text)
        return response.text

    def test_phone_shows_grade_and_battery_health(self):
        page = self._get_page(self.phone)
        self.assertIn('o_take_ownership_grade_b', page)
        self.assertIn("B (light wear)", page)
        self.assertIn("Battery health", page)
        self.assertIn("87%", page)

    def test_accessory_shows_grade_only(self):
        page = self._get_page(self.accessory)
        self.assertIn("A (like new)", page)
        self.assertNotIn("Battery health", page)

    def test_ungraded_product_shows_neither(self):
        page = self._get_page(self.ungraded)
        self.assertNotIn('o_take_ownership_grade', page)
        self.assertNotIn("Battery health", page)

    def test_product_switched_to_service_shows_neither(self):
        self.phone.type = 'service'
        page = self._get_page(self.phone)
        self.assertNotIn('o_take_ownership_grade', page)
        self.assertNotIn("Battery health", page)

    def test_badge_has_the_brand_colors(self):
        """The website styles badges with `!important`, which can hide our colors."""
        self.browser_js(self.phone.website_url, """
            const style = getComputedStyle(document.querySelector(".o_take_ownership_grade_b"));
            const colors = `${style.backgroundColor} ${style.color}`;
            if (colors === "rgb(255, 193, 69) rgb(7, 59, 76)") {
                console.log("test successful");
            } else {
                console.error(`Unexpected badge colors: ${colors}`);
            }
        """)
