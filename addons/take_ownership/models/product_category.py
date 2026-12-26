# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = 'product.category'

    tracks_battery_health = fields.Boolean(
        string="Tracks battery health",
        help="Show battery health on the products in this category.",
    )
