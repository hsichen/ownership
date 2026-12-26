# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': "Take Ownership",
    'summary': "Condition grades and battery health for refurbished devices, and the back-office brand",
    'category': 'Sales/Sales',
    'version': '1.0',
    'depends': ['product', 'sale', 'delivery', 'website_sale'],
    'data': [
        'views/product_category_views.xml',
        'views/product_page_templates.xml',
        'views/product_views.xml',
    ],
    'demo': [
        'demo/product_demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            ('before', 'web/static/src/scss/primary_variables.scss', 'take_ownership/static/src/scss/brand.variables.scss'),
            'take_ownership/static/src/scss/fonts.scss',
            'take_ownership/static/src/scss/backend.scss',
            'take_ownership/static/src/condition_grade_badge/**/*',
        ],
        'web.assets_backend_lazy': [
            ('before', 'web/static/src/scss/primary_variables.scss', 'take_ownership/static/src/scss/brand.variables.scss'),
        ],
        # The badge colors only: the shop keeps its own theme
        'web.assets_frontend': [
            'take_ownership/static/src/condition_grade_badge/condition_grade_badge.scss',
        ],
        'web.assets_unit_tests': [
            'take_ownership/static/tests/**/*.test.js',
        ],
    },
    'author': "Take Ownership",
    'license': 'LGPL-3',
}
