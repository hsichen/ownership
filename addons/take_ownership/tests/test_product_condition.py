# Part of Odoo. See LICENSE file for full copyright and licensing details.

from psycopg2.errors import CheckViolation

from odoo.tests import Form
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestProductCondition(BaseCommon):
    _test_user_groups = ('product.group_product_manager',)
    _test_user_name = "Test Product Manager"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.phone_category = cls.env['product.category'].create({
            'name': "Test Phones",
            'tracks_battery_health': True,
        })
        cls.phone = cls.env['product.template'].create({
            'name': "Test Phone",
            'type': 'consu',
            'categ_id': cls.phone_category.id,
            'condition_grade': 'b',
            'battery_health': 87,
        })

    def test_goods_need_a_grade_on_the_form(self):
        form = Form(self.env['product.template'])
        form.name = "Phone from the form"
        with self.assertRaisesRegex(AssertionError, 'condition_grade'):
            form.save()
        form.condition_grade = 'b'
        self.assertEqual(form.save().condition_grade, 'b')

    def test_service_needs_no_grade(self):
        form = Form(self.env['product.template'])
        form.name = "Repair"
        form.type = 'service'
        self.assertFalse(form.save().condition_grade)

    def test_goods_can_be_created_ungraded(self):
        product = self.env['product.template'].create({'name': "Imported", 'type': 'consu'})
        self.assertFalse(product.condition_grade)

    def test_switching_to_service_clears_grade(self):
        self.phone.condition_grade = 'a'
        self.phone.type = 'service'
        self.assertFalse(self.phone.condition_grade)

    def test_battery_health_range(self):
        for accepted in (0, 100):
            self.phone.battery_health = accepted
            self.phone.flush_recordset()
        for refused in (-1, 101):
            with (
                self.subTest(battery_health=refused),
                mute_logger('odoo.sql_db'),
                self.assertRaises(CheckViolation),
                self.env.cr.savepoint(),
            ):
                self.phone.battery_health = refused
                self.phone.flush_recordset()

    def test_variant_reads_template_values(self):
        variant = self.phone.product_variant_id
        self.assertEqual(variant.condition_grade, 'b')
        self.assertEqual(variant.battery_health, 87)
        self.assertTrue(variant.tracks_battery_health)

    def test_group_by_grade(self):
        products = self.phone + self.env['product.template'].create([
            {'name': f"Test Phone {grade}", 'condition_grade': grade}
            for grade in ('a', 'c', 'parts')
        ])
        groups = self.env['product.template']._read_group(
            [('id', 'in', products.ids)], ['condition_grade'], ['__count'],
        )
        self.assertEqual(dict(groups), {'a': 1, 'b': 1, 'c': 1, 'parts': 1})

    def test_grouping_does_not_sum_battery_health(self):
        self.assertNotIn('aggregator', self.phone.fields_get(['battery_health'])['battery_health'])
