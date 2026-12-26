# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # Required on the product form only, so that imports and other modules can
    # still create goods without a grade.
    condition_grade = fields.Selection(
        string="Condition grade",
        selection=[
            ('a', "A (like new)"),
            ('b', "B (light wear)"),
            ('c', "C (visible wear)"),
            ('parts', "Parts (for repair)"),
        ],
        compute='_compute_condition_grade',
        store=True,
        readonly=False,
    )
    battery_health = fields.Integer(
        string="Battery health",
        help="Battery capacity left, as a percentage of a new battery. 0 means no reading.",
        aggregator=None,
    )
    tracks_battery_health = fields.Boolean(related='categ_id.tracks_battery_health')

    _battery_health_range = models.Constraint(
        'CHECK (battery_health BETWEEN 0 AND 100)',
        "Battery health must be between 0 and 100.",
    )

    @api.depends('type')
    def _compute_condition_grade(self):
        for template in self:
            template.condition_grade = template.type == 'consu' and template.condition_grade
