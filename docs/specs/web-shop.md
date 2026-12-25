# Web shop (`website_sale`)

## Scope and modules

- The shop is `addons/website_sale/`; its depends list is in `addons/website_sale/__manifest__.py` (`website`, `sale`, `website_payment`, `website_mail`, `portal_rating`, `digest`, `delivery`, `html_builder`).
- From `website` it relies on: publishing and multi-website mixins (`addons/website/models/mixins.py`), per-website views (`addons/website/models/ir_ui_view.py`), public user and current website (`addons/website/models/ir_http.py`), the current website as `self.env.website` (`odoo/orm/environments.py`, `Environment.website`).
- From `portal` it relies on: `CustomerPortal` address forms and `_document_check_access` (`addons/portal/controllers/portal.py`). `WebsiteSale` subclasses the payment portal (`addons/payment/controllers/portal.py`, `PaymentPortal`), which subclasses `CustomerPortal`.

| Bridge module | What it adds | File |
| --- | --- | --- |
| `take_ownership` | Our addon: grade and battery health on the product page ([take-ownership.md](take-ownership.md)) | `addons/take_ownership/__manifest__.py` |
| `website_sale_collect` | Click and collect (not auto-installed) | `addons/website_sale_collect/__manifest__.py` |
| `website_sale_gelato` | Gelato bridge | `addons/website_sale_gelato/__manifest__.py` |
| `website_sale_loyalty` | Coupons, promotions, gift cards | `addons/website_sale_loyalty/__manifest__.py` |
| `website_sale_mass_mailing` | Newsletter sign-up at checkout | `addons/website_sale_mass_mailing/__manifest__.py` |
| `website_sale_mrp` | Kit availability | `addons/website_sale_mrp/__manifest__.py` |
| `website_sale_project` | Bridge with `project` | `addons/website_sale_project/__manifest__.py` |
| `website_sale_slides` | Sell courses (not auto-installed) | `addons/website_sale_slides/__manifest__.py` |
| `website_sale_stock` | Inventory-based availability | `addons/website_sale_stock/__manifest__.py` |

## Main models

| Model | File | What matters here |
| --- | --- | --- |
| `product.template` | `addons/website_sale/models/product_template.py` | `is_published`, `website_sequence`, `public_categ_ids`, `website_ribbon_id`, `description_ecommerce`, `website_description`, `alternative_product_ids`; combination info; shop search |
| `product.product` | `addons/website_sale/models/product_product.py` | variant `website_url` (query string per attribute value), `_is_add_to_cart_allowed` |
| `product.public.category` | `addons/website_sale/models/product_public_category.py` | web shop categories, separate from internal `product.category`; tree with `parent_id`, `parent_path` |
| `website` | `addons/website_sale/models/website.py` | cart, pricelist, fiscal position, `sale_product_domain`, shop layout settings |
| `sale.order`, `sale.order.line` | `addons/website_sale/models/sale_order.py`, `addons/website_sale/models/sale_order_line.py` | the cart: `website_id`, `_cart_add`, `_cart_update_line_quantity` |
| `website.checkout.step` | `addons/website_sale/models/website_checkout_step.py` | checkout order and per-step validation, per website |
| `product.ribbon`, `product.image`, `product.wishlist`, `product.feed` | `addons/website_sale/models/` | badges, extra media, wishlist, merchant feed |

- Public categories: a product can be in several (`public_categ_ids`). A category's `is_published` is computed from `has_published_products`, so it is not set by hand; `not_in_shop` is inherited from the parent and hides products from the unfiltered shop page (`addons/website_sale/models/product_public_category.py`, `addons/website_sale/controllers/main.py`, `shop`).

## Routes and controllers

| Route | Method | File |
| --- | --- | --- |
| `/shop`, `/shop/page/<page>`, `/shop/category/...` | `WebsiteSale.shop` | `addons/website_sale/controllers/main.py` |
| `/shop/reload` (jsonrpc) | `shop_reload` | `addons/website_sale/controllers/main.py` |
| `/shop/<product>` (also with a category or `product/` prefix, 301-redirected) | `product`, `_prepare_product_values` | `addons/website_sale/controllers/main.py` |
| `/website_sale/get_combination_info`, `/website_sale/get_attribute_images` | `WebsiteSaleVariantController` | `addons/website_sale/controllers/variant.py` |
| `/shop/cart`, `/shop/cart/add`, `/shop/cart/quick_add`, `/shop/cart/update` | `Cart` | `addons/website_sale/controllers/cart.py` |
| `/shop/address`, `/shop/address/submit`, `/shop/checkout`, `/shop/extra_info` | `WebsiteSale` | `addons/website_sale/controllers/main.py` |
| `/shop/delivery_methods`, `/shop/set_delivery_method` | `Delivery` | `addons/website_sale/controllers/delivery.py` |
| `/shop/payment`, `/shop/payment/validate`, `/shop/confirmation` | `WebsiteSale` | `addons/website_sale/controllers/main.py` |
| `/shop/payment/transaction/<order_id>` | `shop_payment_transaction` | `addons/website_sale/controllers/payment.py` |
| `/shop/change_pricelist/<id>`, `/shop/pricelist` (promo code) | `pricelist_change`, `pricelist` | `addons/website_sale/controllers/main.py` |
| `/shop/wishlist`, `/shop/compare` | wishlist, comparison | `addons/website_sale/controllers/wishlist.py`, `addons/website_sale/controllers/comparison.py` |

- To override a route, subclass the controller and redecorate with `@route()` without arguments, as `addons/website_sale/controllers/sale.py` does with `portal_order_page`.
- `/shop` accepts `_` prefixed query keys but drops them; attribute filters are query parameters handled by `_get_attribute_value_params` (`addons/website_sale/controllers/main.py`).

## Key flows

- Shop listing: `shop` -> `_get_search_options` -> `_shop_lookup_products` -> `website._search_with_fuzzy("product_template")` -> `product.template._search_get_detail`; prices come from `_get_sales_prices` (`addons/website_sale/controllers/main.py`, `addons/website_sale/models/product_template.py`).
- Shop filtering has two domain builders, `WebsiteSale._get_shop_domain` and `product.template._search_get_detail`; a new filter normally has to be in both, plus `_shop_get_query_url_kwargs` to survive in links (`addons/website_sale/controllers/main.py`, `addons/website_sale/models/product_template.py`). Free-text search fields are `_get_website_sale_search_fields`.
- Product page: `product` -> `_prepare_product_values` -> `_get_combination_info` -> render `website_sale.product` (`addons/website_sale/controllers/main.py`).
- Add to cart: interaction `AddToCart` -> `cart` service -> `/shop/cart/add` -> `website._create_cart` if needed -> `sale.order._cart_add` (`addons/website_sale/static/src/interactions/add_to_cart.js`, `addons/website_sale/static/src/js/cart_service.js`, `addons/website_sale/controllers/cart.py`, `addons/website_sale/models/sale_order.py`).

### Variant change on the product page

1. `ProductPage.onChangeVariant` (selector `.o_wsale_product_page`) fires on change in `.o_wsale_product_page_variants`, updates the URL query string, then calls `_getCombinationInfo` (`addons/website_sale/static/src/interactions/product_page.js`).
2. RPC `/website_sale/get_combination_info`, then `/website_sale/get_attribute_images` (`addons/website_sale/static/src/interactions/product_page.js`).
3. Server: `get_combination_info_website` -> `product.template._get_combination_info` -> `_get_additional_combination_info`; it pops recordset values and, only when the variant changed, adds rendered `carousel`, `documents`, `product_tags` and `packaging_selector` HTML (`addons/website_sale/controllers/variant.py`, `addons/website_sale/models/product_template.py`).
4. Client: `_onChangeCombination` writes prices and availability into the DOM; `_checkExclusions` greys out impossible values from `data-attribute-exclusions` (`addons/website_sale/static/src/interactions/product_page.js`, `addons/website_sale/templates/product_page_templates.xml`).

The grade and battery health are the same for every variant, so `take_ownership` renders them in QWeb with no JavaScript (`addons/take_ownership/views/product_page_templates.xml`). To show data that differs between variants:

- Override `_get_additional_combination_info`, add JSON-serialisable keys, and call `super` (`addons/website_sale/models/product_template.py`; example override `addons/website_sale_collect/models/product_template.py`).
- Render the initial value in QWeb from `combination_info` or `product_variant`, both set by `_prepare_product_values` (`addons/website_sale/controllers/main.py`).
- Update the DOM with `patch(ProductPage.prototype, ...)` overriding `_onChangeCombination` and calling `super` (example `addons/website_sale_collect/static/src/interactions/product_page.js`).

## Views and extension points

Shop grid:

| Template | Holds | Anchors | File |
| --- | --- | --- | --- |
| `website_sale.products` | whole `/shop` page | `//aside[@id='products_grid_before']` (sidebar), `//div[@id='products_grid']`, `//section[@id='o_wsale_products_grid']` | `addons/website_sale/templates/shop_page_templates.xml` |
| `website_sale.products_item` | one product tile | `//div[hasclass('o_wsale_product_information')]`, `//div[hasclass('o_wsale_product_sub')]` | `addons/website_sale/templates/product_tile_templates.xml` |
| `website_sale.product_title_and_details` | tile name, description, rating | `//h6[hasclass('o_wsale_products_item_title')]`, `//div[hasclass('o_wsale_product_information_text')]` | `addons/website_sale/templates/product_tile_templates.xml` |
| `website_sale.shop_product_buttons` | tile actions | `//t[@name='buttons_container']` | `addons/website_sale/templates/product_tile_templates.xml` |

Product page:

| Template | Anchors | File |
| --- | --- | --- |
| `website_sale.product` | `//section[@id='product_detail']`, `//div[@id='product_details']`, `//t[@name='variant_info']`, `//div[@id='o_wsale_product_cta_section']`, `//div[@id='product_full_description']` | `addons/website_sale/templates/product_page_templates.xml` |
| `website_sale.product_title` | `//h1`; `take_ownership` adds the grade and battery health after it | `addons/website_sale/templates/product_page_templates.xml` |
| `website_sale.product_price` | `//div[@name='product_price']` | `addons/website_sale/templates/product_page_templates.xml` |
| `website_sale.cta_wrapper` | `//div[@id='add_to_cart_wrap']` | `addons/website_sale/templates/product_page_templates.xml` |
| `website_sale.variants` | `//li[@name='variant_attribute']` | `addons/website_sale/templates/product_page_templates.xml` |
| `website_sale.product_accordion` | `//div[@id='more_information_accordion_item']` | `addons/website_sale/templates/product_page_templates.xml` |
| `website_sale.specifications_table` (XML `id="specifications_table"`) | `//table` | `addons/website_sale/templates/product_page_templates.xml` |

- The tile is shared by the shop, wishlist and snippets, and receives `product` (template) and `product_variant` (`addons/website_sale/templates/product_tile_templates.xml`).
- Many options are inheriting views toggled with `active`, and code checks them with `is_view_active` (for example `website_sale.filter_products_price`, inactive by default; `website_sale.filter_products_tags`, active) (`addons/website_sale/templates/shop_page_templates.xml`). `website_sale.cta_wrapper_boxed` replaces where the price renders (`addons/website_sale/templates/product_page_templates.xml`).
- The product page already has an attribute "Specifications" section after `product_full_description` (`addons/website_sale/templates/product_page_templates.xml`, `product_attributes_body`). The condition grade is a field, not an attribute, so it doesn't appear in that table, in variant selectors or in the shop's filters (`addons/take_ownership/models/product_template.py`).

### Copy-on-write website views

- Writing a generic view (no `website_id`) with `website_id` in the context does not change it: it copies the view (same `key`, website set) and writes the copy, including its inheriting views. `no_cow=True` disables this (`addons/website/models/ir_ui_view.py`, `IrUiView.write`).
- Rendering on a website prefers the website-specific view over the generic one with the same `key`, even when the specific one is inactive (`addons/website/models/ir_ui_view.py`, `_get_inheriting_views`, `filter_duplicate`).
- On module update, new generic child views are also copied under existing specific parents, and data updates are replayed onto copies (`addons/website/models/ir_ui_view.py`, `_create_all_specific_views`, `_load_records_write_on_cow`; `addons/website/models/ir_module_module.py`).
- Resolve a view for the current website with `website.viewref`, not `env.ref` (`addons/website/models/website.py`). So a change that shows on a fresh database may not show where a site editor already customised the page.

## Cart, pricelists, publishing

- The cart is a draft `sale.order` with `website_id`. `request.cart`, `request.pricelist` and `request.fiscal_position` are lazy, sudoed records set per frontend request (`addons/website_sale/models/ir_http.py`, `_frontend_pre_dispatch`).
- The session key `sale_order_id` holds the cart id. A cart is dropped from the session if it is no longer draft, has a pending, authorized or done transaction, or belongs to another website, unless partially paid; a logged-in user gets an abandoned cart back (`addons/website_sale/models/website.py`, `_get_and_cache_current_cart`, `sale_reset`).
- `_create_cart` creates the order as superuser with `partner_id` of the current user (the public partner for visitors), `pricelist_id`, `team_id`, `website_id` (`addons/website_sale/models/website.py`, `_prepare_sale_order_values`).
- Checkout steps in order: cart, address, delivery (`/shop/checkout`), extra info, payment, confirmation (`addons/website_sale/data/website_checkout_step_data.xml`); the controllers from address to payment validation call `validate_checkout_progress` (`addons/website_sale/controllers/main.py`, `addons/website_sale/models/website_checkout_step.py`).
- Pricelist: skipped entirely unless the group `product.group_product_pricelist` is enabled; otherwise session cache, then cart, then what `get_pricelist_available` allows (website, GeoIP country, partner pricelist) (`addons/website_sale/models/website.py`, `_get_and_cache_current_pricelist`).
- `website.pricelist_id` is computed from the request and its inverse writes the session (`addons/website_sale/models/website.py`). Switching pricelist recomputes cart prices (`addons/website_sale/controllers/main.py`, `_apply_pricelist`).
- Publishing: `website_published` on a multi-website record means `is_published` and (`website_id` empty or current website); `website_id` restricts a record to one site (`addons/website/models/mixins.py`, `website.published.multi.mixin`). Changing publication requires `can_publish`, which by default checks write access.
- `product.template.is_published` is a stored, writable compute that auto-unpublishes out-of-stock storable products (unless they allow out-of-stock orders) when the group `website_sale.group_unpublish_out_of_stock` is enabled (`addons/website_sale/models/product_template.py`, `_compute_is_published`).
- Listing domain: `sale_ok`, the website, the company, and for non-internal users `is_published` plus an allowed `service_tracking` (`addons/website_sale/models/website.py`, `sale_product_domain`).

## Security and public access

- Shop routes are mostly `auth="public"` (`addons/website_sale/controllers/`); visitors run as the website's `user_id` (`addons/website/models/ir_http.py`, `_auth_method_public`). `website.ecommerce_access = "logged_in"` closes the shop to them: check `has_ecommerce_access` in new shop routes (`addons/website_sale/models/website.py`).
- 20.0 uses `ir.access` (file `ir.access.csv`) instead of separate ACLs and record rules. A row with a group is a permission (OR-ed), a row without a group is a restriction (`odoo/addons/base/models/ir_access.py`).
- Public read on `product.template` is limited to `website_published` and `sale_ok`. The `product.product` row has no domain, but `product.product` delegates to the template, so the template's access domain applies to variants too (`addons/website_sale/security/ir.access.csv`, `odoo/orm/models.py`, `_access_domain`, `_check_inherits_access`). Attributes and attribute values are readable by everyone (`addons/website_sale/security/ir.access.csv`). A new model shown in the shop needs its own `base.group_everyone` read row or a deliberate `sudo()`.
- `website_sale` deactivates the `product` company restrictions on pricelists and redefines them with the website's company (`addons/website_sale/security/ir_access.xml`, `addons/website_sale/security/ir.access.csv`).
- Feature groups (not security roles), such as `group_product_price_comparison`, are in `addons/website_sale/security/res_groups.xml`.

## Frontend framework and assets

- Public pages use interactions: subclass `Interaction`, set `static selector` and `dynamicContent`, register in `registry.category('public.interactions')` (`addons/web/static/src/public/interaction.js`, `addons/website_sale/static/src/interactions/product_page.js`). They are not backend Owl views; Owl is used for dialogs and notifications (`addons/website_sale/static/src/js/`). Use this pattern, not the older `publicWidget`.
- `web.assets_frontend`: shop interactions, SCSS, cart service, and shared configurator files from `sale` (`addons/website_sale/__manifest__.py`, `assets`). A new shop JS or SCSS file belongs in this bundle. `take_ownership` adds only its grade badge styles: the shop's theme is Odoo's (`addons/take_ownership/__manifest__.py`).
- Other bundles in the same manifest: `web._assets_primary_variables`, `web.assets_backend`, `website.website_builder_assets`, `web.assets_tests`, `web.assets_unit_tests`, `web.assets_unit_tests_setup` (`addons/website_sale/__manifest__.py`).

## Tests

- Python tests are in `addons/website_sale/tests/`, mostly tagged `post_install`, `-at_install`. Shared base `WebsiteSaleCommon` and a `MockRequest` that sets `request.cart`, `request.pricelist` and `request.fiscal_position` are in `addons/website_sale/tests/common.py`; test products must be `website_published`.
- Tours are in `addons/website_sale/static/tests/tours/`, registered in `web_tour.tours` and run from Python with `start_tour` (`addons/website_sale/tests/test_sale_process.py`). Reusable steps: `addons/website_sale/static/src/js/tours/tour_utils.js`.
- JS unit tests use Hoot (`addons/website_sale/static/tests/interactions/popup.test.js`).
- Run with `--test-enable --test-tags /website_sale` (`odoo/tools/config.py`).
- Query counts for shop pages and combination info are asserted in `addons/website_sale/tests/test_performance.py`; extra per-tile fields or queries can break them.

## Traps

- Use `request.cart`; `sale_get_order` and `_cart_update` from older versions are gone (`addons/website_sale/models/website.py`, `addons/website_sale/models/sale_order.py`).
- The update route is `/shop/cart/update` (jsonrpc), and add is `/shop/cart/add` (`addons/website_sale/controllers/cart.py`).
- `_get_combination_info` lives on `product.template`; the server only adds the minimum quantity, combo and stock keys when the context has `website_sale_product_page`, so tile and cart callers do not get them (`addons/website_sale/models/product_template.py`).
- Stock availability keys (`free_qty`, `is_sold_out`) are computed in `website_sale` itself for `is_storable` products (`addons/website_sale/models/product_template.py`).
- `request.cart` and `request.pricelist` are sudoed: do not expose other fields from them to visitors unchecked (`addons/website_sale/models/ir_http.py`).
- Many template ids carry the module prefix in the XML (`id="website_sale.products_item"`), some do not (`id="specifications_table"`, `id="product_attributes_body"`); either way, inherit from `addons/<our_addon>/...` with the full `website_sale.` id (`addons/website_sale/templates/product_tile_templates.xml`, `addons/website_sale/templates/product_page_templates.xml`).
