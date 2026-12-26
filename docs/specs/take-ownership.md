# Take Ownership (`take_ownership`)

The shop's own addon: condition grades and battery health on products, the back-office brand, and sample devices. Up:
[../spec.md](../spec.md). What was asked for and why: [../changes/take-ownership/intent.md](../changes/take-ownership/intent.md).

## Scope

- Everything is in `addons/take_ownership/`. It depends on `product`, `sale`, `delivery` and `website_sale` (`addons/take_ownership/__manifest__.py`).
- It adds no models, so it has no access rows. The new fields follow the access rules of products and product categories (`addons/product/security/ir.access.csv`, `addons/website_sale/security/ir.access.csv`).
- It doesn't touch quotations, orders, invoices, PDFs, the point of sale, the logo or the web shop's theme. Dark mode is off.

## Fields

| Field | Model | Type | File |
|---|---|---|---|
| `condition_grade` | `product.template` | Selection, stored | `addons/take_ownership/models/product_template.py` |
| `battery_health` | `product.template` | Integer, a percentage | `addons/take_ownership/models/product_template.py` |
| `tracks_battery_health` | `product.template` | Boolean, related to the category | `addons/take_ownership/models/product_template.py` |
| `tracks_battery_health` | `product.category` | Boolean, off by default | `addons/take_ownership/models/product_category.py` |

Variants read and write the template's values, because `product.product` delegates to the template (`addons/product/models/product_product.py`).

### Grades

| Value | Label | Badge | Text |
|---|---|---|---|
| `a` | A (like new) | Sea Green `#06D6A0` | Midnight `#073B4C` |
| `b` | B (light wear) | Marigold `#FFC145` | Midnight |
| `c` | C (visible wear) | Coral `#F78C6B` | Midnight |
| `parts` | Parts (for repair) | Cerulean `#118AB2` | White |

### Rules

- **One product, one grade.** The same model in two grades is two products, each with its own page, price, photo, grade and battery health. There is no grade per variant or per serial number.
- **The product form requires a grade on goods** (`type` is `consu`). Services and combos have none, and a product changed to either loses its grade (`addons/take_ownership/models/product_template.py`).
- **Only the form requires it.** Imports, other modules and the small create dialog (`product.product_product_view_form_normalized` in `addons/product/views/product_views.xml`) can create goods without a grade. They show no badge.
- **Battery health belongs to goods in categories that track it.** Laptops, Phones and Tablets do in the sample data, and Accessories doesn't. For a new category, turn on "Tracks battery health" on the category form.
- **Battery health is 0 to 100**, enforced by the database. 0 means no reading: the list and the shop show nothing, and the form shows an empty bar to fill in. Grouped lists don't add it up (`aggregator=None` in `addons/take_ownership/models/product_template.py`).

## Where they show

| Place | Grade | Battery health | Extends |
|---|---|---|---|
| Product form, template and variant | Badge under the name, plus the field to edit | Progress bar, editable | `product.product_template_form_view` |
| Product lists, template and variant | Badge | Progress bar | `product.product_template_tree_view`, `product.product_product_tree_view` |
| Kanban cards, template and variant | Badge | Not shown | `product.product_template_kanban_view`, `product.product_kanban_view` |
| Search | A filter for each grade, and group by grade | Not shown | `product.product_template_search_view` |
| Category form | Not shown | "Tracks battery health" checkbox | `product.product_category_form_view` |
| Web shop product page | Badge under the name | Text, such as "Battery health 87%" | `website_sale.product_title` |

- Back-office views are in `addons/take_ownership/views/product_views.xml` and `addons/take_ownership/views/product_category_views.xml`. The shop page is in `addons/take_ownership/views/product_page_templates.xml`.
- The shop's grid, cart and wishlist, and the "Catalog" picker on orders, don't show grades.
- The badge is the field widget `condition_grade_badge`, which extends Odoo's `badge` (`addons/take_ownership/static/src/condition_grade_badge/condition_grade_badge.js`). Its classes are `o_take_ownership_grade` and `o_take_ownership_grade_<value>`.
- The shop page uses the same classes. `addons/take_ownership/static/src/condition_grade_badge/condition_grade_badge.scss` is the only file this addon adds to `web.assets_frontend`. It sets `--badge-bg` and `--badge-color` as well as the plain colors, because the website styles badges with `!important` rules that read those variables.

## Back-office brand

The source for colors, fonts and tone is `.claude/skills/brand/SKILL.md`.

| Part | Value |
|---|---|
| Navbar | Midnight `#073B4C`, with Sea Mist `#CDD8DB` entries |
| Primary buttons | Sea Green `#06D6A0`, Midnight text |
| Links and small green text | `#047857`, a darker Sea Green |
| Success, warning, information, danger | Sea Green, Marigold, Cerulean, Raspberry `#EF476F` |
| Text and headings | Midnight |
| Page background (also Odoo's `$o-gray-100`), panels | `#F0F4F5`, white. Form sheets are rounded with no outline |
| Body and headings font | Instrument Sans |
| Numbers in lists, battery figure, code | JetBrains Mono |

- Variables are in `addons/take_ownership/static/src/scss/brand.variables.scss`, inserted before Odoo's `addons/web/static/src/scss/primary_variables.scss` in `web.assets_backend` and `web.assets_backend_lazy` only. Keep it out of `web._assets_primary_variables`, which also feeds the shop, PDFs and the point of sale.
- Rules that variables can't express are in `addons/take_ownership/static/src/scss/backend.scss`.
- Fonts are served from `addons/take_ownership/static/fonts/`, each with its license, and declared in `addons/take_ownership/static/src/scss/fonts.scss`. Nothing loads from Google.
- The sign-in page and the website editor's side panel keep Odoo's colors. They are built from other bundles (`addons/web/__manifest__.py`, `addons/website/__manifest__.py`).

## Sample data

Ten devices, in internal and shop categories named Laptops, Phones, Tablets and Accessories (`addons/take_ownership/demo/product_demo.xml`). Photos and their credits are in `addons/take_ownership/static/img/devices/`.

| Device | Category | Grade | Battery | Price (USD) |
|---|---|---|---|---|
| MacBook Air (M1) | Laptops | A | 94% | $649 |
| Lenovo ThinkPad T14 | Laptops | B | 86% | $429 |
| Dell XPS 13 (9350) | Laptops | Parts | 41% | $149 |
| iPhone 13 Pro | Phones | A | 91% | $499 |
| Google Pixel 6 | Phones | C | 78% | $179 |
| Fairphone 4 | Phones | B | 88% | $289 |
| iPad 10.2-inch | Tablets | B | 89% | $219 |
| Samsung Galaxy Tab S8 Ultra | Tablets | A | 97% | $599 |
| Baseus 20 W USB-C charger | Accessories | A | None | $12 |
| AirPods Pro (2nd generation) | Accessories | B | None | $129 |

- **It is demo data, so install with `--with-demo`**: `uv run python odoo-bin -c odoo.conf -i take_ownership --with-demo --stop-after-init`. Without the flag the addon installs with no devices, even on a database that has Odoo's demo data, and a later `-u` doesn't add them (`odoo/modules/loading.py`).
- It archives the demo products of `product`, `sale`, `delivery` and `website_sale`, and the delivery methods The Poste and Local Delivery.
- Standard delivery and Donation stay active. They aren't demo data (`addons/delivery/data/delivery_data.xml`, `addons/website_sale/data/donation_data.xml`), and checkout and the donation block use them. Neither is published in the shop, but both can appear in back-office product lists.

## Tests

- Python, in `addons/take_ownership/tests/`: fields and form rules, the shop page as a visitor who isn't signed in, the badge color there (a browser test, skipped without `websocket-client`), bundle order, and the sample data. The sample data test skips itself when the addon was installed without demo data.
- Hoot, in `addons/take_ownership/static/tests/`: the badge in lists and kanban cards.
- An Odoo test that saves goods through the product form without a grade fails while this addon is installed. That is the form rule working, so run the test without the addon before treating it as a bug. In `product` there are four:
  `test_pricelist_item_creation_from_product_variant_form` (`addons/product/tests/test_pricelist.py`), and
  `test_open_product_form_with_default_uom_id_is_false`, the same name ending in `_and_ir_default`, and
  `test_uom_update_variant` (`addons/product/tests/test_variants.py`).

## Traps

- The grade is on the product form twice, as a badge and as a field. Keep the same `required` on both: the web client
  requires a field if either node does (`addons/web/static/src/model/relational_model/utils.js`), but the Python `Form`
  only if both do (`odoo/tests/form.py`).
- A field added to `product.template` needs its view in both the template and the variant list and kanban. The form and the search reach both by themselves ([products.md](products.md)).
- To show a grade on order lines, invoices or PDFs, start a new change. It was left out on purpose.
- Selling many identical devices under one product needs a grade per serial number, which would live on `stock.lot` ([inventory.md](inventory.md)).
