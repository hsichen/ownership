# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.tests import TransactionCase

BRAND_VARIABLES = '/take_ownership/static/src/scss/brand.variables.scss'
ODOO_VARIABLES = '/web/static/src/scss/primary_variables.scss'


class TestBrandAssets(TransactionCase):

    def _get_paths(self, bundle):
        return [path for path, *_ in self.env['ir.asset']._get_asset_paths(bundle, {})]

    def test_brand_loads_before_odoo_variables_in_the_back_office(self):
        for bundle in ('web.assets_backend', 'web.assets_backend_lazy'):
            with self.subTest(bundle=bundle):
                paths = self._get_paths(bundle)
                self.assertIn(BRAND_VARIABLES, paths)
                self.assertLess(paths.index(BRAND_VARIABLES), paths.index(ODOO_VARIABLES))

    def test_brand_stays_out_of_the_shop_and_pdfs(self):
        for bundle in ('web.assets_frontend', 'web.report_assets_common'):
            with self.subTest(bundle=bundle):
                paths = self._get_paths(bundle)
                self.assertIn(ODOO_VARIABLES, paths)
                self.assertNotIn(BRAND_VARIABLES, paths)
