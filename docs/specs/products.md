# Products (`product`, `uom`)

Map for agents adding or changing anything on products. Up: [../spec.md](../spec.md).

## Scope and modules

- `addons/product/` (depends `base`, `mail`, `uom`): templates, variants, attributes, categories, tags, pricelists, combos, vendor prices, documents, labels, product catalog (`addons/product/__manifest__.py`).
- `addons/uom/` (depends `base`): units of measure, `uom.uom` (`addons/uom/models/uom_uom.py`).

- `addons/take_ownership/`: our addon. Adds `condition_grade` and `battery_health` to products, and archives the demo products below ([take-ownership.md](take-ownership.md)).

Other `product_*` and `*_product*` modules, one line each:

| Module | What it does | Manifest |
|---|---|---|
| `event_product` | Links events and products (auto-install) | `addons/event_product/__manifest__.py` |
| `product_email_template` | Email template per product, sent on invoice confirmation | `addons/product_email_template/__manifest__.py` |
| `product_expiry` | Expiry dates on products and lots (on `stock`) | `addons/product_expiry/__manifest__.py` |
| `mrp_product_expiry` | Expiry in manufacturing (auto-install) | `addons/mrp_product_expiry/__manifest__.py` |
| `sale_stock_product_expiry` | Sale line forecast ignores stock about to expire (auto-install) | `addons/sale_stock_product_expiry/__manifest__.py` |
| `product_margin` | Margin reporting from invoices | `addons/product_margin/__manifest__.py` |
| `product_matrix` | Technical variant grid widget | `addons/product_matrix/__manifest__.py` |
| `sale_product_matrix` | Variant grid entry on sales orders | `addons/sale_product_matrix/__manifest__.py` |
| `purchase_product_matrix` | Variant grid entry on purchase orders | `addons/purchase_product_matrix/__manifest__.py` |
| `test_sale_product_configurators` | Tests for the sale product configurator | `addons/test_sale_product_configurators/__manifest__.py` |

## Main models

| Model | File | Holds |
|---|---|---|
| `product.template` | `addons/product/models/product_template.py` | The catalog product: name, type, category, price, tags, attribute lines; `mail.thread`, `image.mixin` |
| `product.product` | `addons/product/models/product_product.py` | The variant that is sold and stocked; `_inherits` the template |
| `product.attribute` / `product.attribute.value` | `addons/product/models/product_attribute.py`, `addons/product/models/product_attribute_value.py` | Global attributes and their values |
| `product.template.attribute.line` (PTAL) | `addons/product/models/product_template_attribute_line.py` | One attribute and its chosen values on one template |
| `product.template.attribute.value` (PTAV) | `addons/product/models/product_template_attribute_value.py` | Per-template value: `price_extra`, exclusions, `ptav_active` |
| `product.category` | `addons/product/models/product_category.py` | Internal tree (`parent_id`, `_parent_store`), `product_properties_definition` |
| `product.tag` | `addons/product/models/product_tag.py` | `color` (a hex Char), `image`, `visible_to_customers` |
| `product.pricelist` / `product.pricelist.item` | `addons/product/models/product_pricelist.py`, `addons/product/models/product_pricelist_item.py` | Price rules |
| `product.uom` | `addons/product/models/product_uom.py` | Barcode per (variant, unit) |
| `product.supplierinfo`, `product.combo`, `product.document` | `addons/product/models/product_supplierinfo.py`, `addons/product/models/product_combo.py`, `addons/product/models/product_document.py` | Vendor prices, combo choices, attached files |
| `uom.uom` | `addons/uom/models/uom_uom.py` | Units chained by `relative_uom_id` and `relative_factor`; `factor` is computed |

## Template vs variant

`product.product` declares `_inherits = {'product.template': 'product_tmpl_id'}` (`addons/product/models/product_product.py`). Every template field it does not redeclare is readable and writable on the variant, stored once on the template. Writing it through one variant changes it for all siblings. A plain field added to `product.template` therefore needs nothing on the variant side.

Fields that `product.product` declares itself are its own (`addons/product/models/product_product.py`, `addons/product/models/product_template.py`):

| Field | Relationship to the template |
|---|---|
| `default_code`, `barcode` | Template stored compute mirrors the single variant; with several variants the template value is not synced |
| `standard_price` | `company_dependent` on the variant; template computes it, only for one variant |
| `volume`, `weight` | Stored on the variant; template shows the common value, writing the template writes all variants |
| `qty_available` | Stored `company_dependent` on the variant in `product`; `stock` makes it non-stored, computed from quants (`addons/stock/models/product.py`). Template sums variants; its inverse writes only with one variant, but with `stock` it writes to `product_variant_id` (the first variant) |
| `virtual_available`, `incoming_qty`, `outgoing_qty`, `free_qty` | Computed on the variant, summed on the template |
| `active` | Separate; archiving a template archives its variants |
| `is_favorite` | Variant field is `related` to the template, stored |
| `base_unit_count`, `base_unit_id` | Own on the variant; template mirrors the single variant |
| `lst_price` (variant only) | Stored, computed `list_price + price_extra`, has an inverse |
| `image_1920` to `image_128` | Variant computes: `image_variant_*` if set, else the template image |
| `additional_product_tag_ids`, `all_product_tag_ids` | Variant-only tags; "all" is the union with `product_tag_ids` |

- To make a new field behave like `default_code` (stored on the variant, shown on a single-variant template), use `_compute_template_field_from_variant_field` and `_set_product_variant_field`, and add the name to `_get_related_fields_variant_template` so `create()` passes it to the first variant (`addons/product/models/product_template.py`).
- `condition_grade` and `battery_health` are plain template fields: the same model in two grades is two products (`addons/take_ownership/models/product_template.py`).
- A value that differs between physical units of one variant does not belong on either model; per-unit records are lots/serials, `stock.lot` (`addons/stock/models/stock_lot.py`).

## Attributes and variant creation

- `product.attribute.create_variant`: `always` (all combinations up front), `dynamic` (on demand), `no_variant`. It cannot be changed once the attribute is used on a product (`write` in `addons/product/models/product_attribute.py`).
- `display_type`: `radio`, `pills`, `select`, `color`, `multi`, `image`, `range` (`addons/product/models/product_attribute.py`).
- Flow: template `create`/`write` of `attribute_line_ids` calls `_create_variant_ids`, which creates, reactivates, or `_unlink_or_archive`s variants; the limit on new variants per template is system parameter `product.dynamic_variant_limit`, default 1000 (`addons/product/models/product_template.py`).
- A variant's combination is `product_template_attribute_value_ids`; a unique index allows one active variant per combination (`_combination_unique` in `addons/product/models/product_product.py`).
- On-demand creation: `_create_product_variant`, `_get_variant_for_combination` (`addons/product/models/product_template.py`).
- Shipped (non-demo) attributes include `product.pa_brand` and `product.pa_color` (`addons/product/data/product_attribute_data.xml`).

## Categories vs web shop categories

- `product.category` (`categ_id`, one per template) is the internal one: properties, pricelist rules, accounting and stock settings (`addons/product/models/product_category.py`, `addons/account/views/product_view.xml`, `addons/stock/views/product_views.xml`).
- `product.public.category` (`public_categ_ids`, many2many on the template) is the shop navigation tree and exists only with `website_sale` (`addons/website_sale/models/product_public_category.py`, `addons/website_sale/models/product_template.py`).
- `tracks_battery_health` on the internal category decides whether its products show battery health (`addons/take_ownership/models/product_category.py`).

## Pricelists and prices

- Price chain: `_get_product_price` → `_compute_price_rule` → `_get_applicable_rules` → `_resolve_applicable_rule_and_price` (`addons/product/models/product_pricelist.py`) → `_compute_price` / `_compute_base_price` (`addons/product/models/product_pricelist_item.py`) → `_price_compute` (`addons/product/models/product_template.py`).
- Rule fields: `applied_on` (computed), `base` (`list_price`, `standard_price`, `pricelist`), `compute_price` (`discount`, `markup`, `fixed`); precedence follows `_order = "applied_on, min_quantity desc, categ_id desc, id desc"` (`addons/product/models/product_pricelist_item.py`).

## Images

- Template images come from `image.mixin` (`odoo/addons/base/models/image_mixin.py`); variant fallback is `_compute_image_1920` and `_set_template_field` (`addons/product/models/product_product.py`).
- Extra shop media: `product_template_image_ids` on the template and the computed `variant_image_ids` on the variant (`addons/website_sale/models/product_template.py`, `addons/website_sale/models/product_product.py`, `addons/website_sale/models/product_image.py`).

## Views and extension points

### Forms (the main trap)

| XML id | Model, kind | Reaches |
|---|---|---|
| `product.product_template_form_view` | template, primary base (`addons/product/views/product_views.xml`) | Parent of the two below: put shared fields here |
| `product.product_template_only_form_view` | template, primary child, priority 8 (`addons/product/views/product_template_views.xml`) | The default template form only |
| `product.product_normal_form_view` | variant, primary child, priority 7 (`addons/product/views/product_views.xml`) | The variant form only |
| `product.product_product_view_form_normalized` | variant, standalone primary (`addons/product/views/product_views.xml`) | Small quick-create dialog; inherits nothing above |
| `point_of_sale.product_template_view_form_normalized_pos` | template, standalone primary (`addons/point_of_sale/views/product_view.xml`) | POS new/edit dialog |

Anchors in `product.product_template_form_view` (`addons/product/views/product_views.xml`):

- `//div[@name='button_box']`, `//span[@id='button_website']`, `//div[@name='options']`
- `//page[@name='general_information']`, `//group[@name='group_general']`, `//group[@name='group_standard_price']`, `//field[@name='categ_id']`, `//field[@name='product_tag_ids']`, `//group[@name='internal_notes']`
- `//page[@name='sales']`, `//page[@name='sales_price']`, `//page[@name='purchase']`, `//page[@name='inventory']`, `//group[@name='group_lots_and_weight']`
- Avoid `//field[@name='uom_id']` and `//field[@name='qty_available']`: each occurs more than once.
- `default_code` and `barcode` are not in the base form; each child adds them after `categ_id` (`addons/product/views/product_views.xml`, `addons/product/views/product_template_views.xml`).
- `//page[@name='variants']` exists only in `product.product_template_only_form_view` (`addons/product/views/product_template_views.xml`).

Other modules' changes to these forms:

- `take_ownership` adds the grade, required on goods, and battery health to the base form (`addons/take_ownership/views/product_views.xml`).
- The `sales` and `purchase` pages start with `invisible="1 or ..."`; `sale` removes the `1` for Sales, and `purchase` edits the Purchase page (`addons/sale/views/product_views.xml`, `addons/purchase/views/product_views.xml`).
- With `stock` installed, `div[@name='tracking_and_qty_no_stock']` (and `product_template_qty_field` inside it) is replaced by `qty_available_with_stock`; do not anchor on the old ones (`product_template_form_view_stock` in `addons/stock/views/product_views.xml`).
- `website_sale` adds `page[@name='website_sale']` to the base form, then replaces that whole page on the variant form. Fields injected into it from a template extension vanish from the variant form (`addons/website_sale/views/product_views.xml`).
- Stat buttons are added separately to the template and variant forms (`addons/sale/views/product_views.xml`, `addons/purchase/views/product_views.xml`).

### Lists

| XML id | File | Notes and anchors |
|---|---|---|
| `product.product_template_tree_view` | `addons/product/views/product_template_views.xml` | Base template list. Anchors: fields `name`, `default_code`, `product_tag_ids`, `list_price`, `standard_price`, `categ_id`, `uom_id` |
| `product.product_template_list_view_sellable`, `product.product_template_list_view_purchasable` | `addons/product/views/product_template_views.xml` | Primary children; receive the base list and its extensions |
| `account.product_template_list_view_sellable_inherit`, `account.product_template_list_view_purchasable_inherit` | `addons/account/views/product_view.xml` | Extensions of the two above (tax columns) |
| `point_of_sale.product_template_tree_view_point_of_sale` | `addons/point_of_sale/views/product_view.xml` | Primary child |
| `website_sale.product_template_view_tree_website_sale` | `addons/website_sale/views/product_views.xml` | Primary child of extension `website_sale.product_template_view_tree`; adds web columns |
| `product.product_product_tree_view` | `addons/product/views/product_views.xml` | Variant list, separate from the template list. Anchors: `default_code`, `name`, `product_template_variant_value_ids`, `lst_price`, `barcode`, `weight` |
| `stock.product_product_stock_tree` | `addons/stock/views/product_views.xml` | Standalone variant stock list |
| `product.product_view_list_qty`, `product.product_template_view_tree_tag` | `addons/product/views/product_views.xml` | Standalone: quantity popup, list inside the tag form |

`take_ownership` adds the grade and battery health to the template and variant lists, and the grade to both kanbans and the search (`addons/take_ownership/views/product_views.xml`).

`sale`, `purchase`, `stock`, `stock_account`, `website_sale` extend the base template list; `sale`, `purchase`, `stock`, `website_sale` extend the variant list (`addons/sale/views/product_views.xml`, `addons/purchase/views/product_views.xml`, `addons/stock/views/product_views.xml`, `addons/stock_account/views/product_views.xml`, `addons/website_sale/views/product_views.xml`). `sale.product_template_sale_tree_view` declares `model` `product.product` while inheriting the template list; do not copy that (`addons/sale/views/product_views.xml`).

### Kanban

| XML id | File | Notes and anchors |
|---|---|---|
| `product.product_template_kanban_view` | `addons/product/views/product_template_views.xml` | `//t[@t-name='card']/main`, `//t[@t-name='card']/aside`, `//field[@name='product_properties']` |
| `website_sale.product_template_view_kanban_website_sale` | `addons/website_sale/views/product_views.xml` | Primary child; only changes `default_order` |
| `product.product_kanban_view` | `addons/product/views/product_views.xml` | Variant cards; `//div[@name='on_hand_qty_kanban']`, field `product_template_variant_value_ids` |
| `hr_expense.product_product_expense_kanban_view` | `addons/hr_expense/views/product_product_views.xml` | Primary child of the variant kanban |
| `product.product_view_kanban_catalog` | `addons/product/views/product_views.xml` | "Catalog" picker on orders (`js_class="product_kanban_catalog"`); `//div[@name='o_kanban_price']` |

- `stock` replaces `div[@name='on_hand_qty_kanban']` on the template kanban with an unnamed div, so that anchor is gone there (`product_template_kanban_stock_view` in `addons/stock/views/product_views.xml`).
- The catalog is opened by `action_add_from_catalog` (`addons/product/models/product_catalog_mixin.py`); `sale` and `stock` extend its kanban, `purchase` makes a primary copy (`product_view_kanban_catalog_purchase_only`) (`addons/sale/views/product_views.xml`, `addons/stock/views/product_views.xml`, `addons/purchase/views/product_views.xml`).

### Search

| XML id | File | Notes |
|---|---|---|
| `product.product_template_search_view` | `addons/product/views/product_views.xml` | Base. Fields `name`, `categ_id`, `product_tag_ids`, `attribute_line_ids`; filters `goods`, `services`, `combo`, `favorites`, `filter_to_sell`, `filter_to_purchase`, `inactive`, `group_by_type`, `group_by_categ_id` |
| `product.product_search_form_view` | `addons/product/views/product_views.xml` | Variant search, a primary child of the template search |
| `product.product_view_search_catalog` | `addons/product/views/product_views.xml` | Separate catalog search with `searchpanel`; filters `favorites`, `services`, `goods` |
| `stock.product_template_search_form_view_stock`, `stock.stock_product_search_form_view`, `stock.product_search_form_view_stock_report` | `addons/stock/views/product_views.xml` | Primary children used by stock screens |
| `mrp.mrp_product_template_search_view` | `addons/mrp/views/product_views.xml` | Primary child |
| `sale_timesheet.product_template_view_search_sale_timesheet` | `addons/sale_timesheet/views/product_views.xml` | Primary child |

- An extension of the template search also reaches the variant search, so every field it uses must resolve on `product.product` too (delegated fields do) (`addons/product/views/product_views.xml`).
- The variant search replaces `name`, `product_tag_ids` and `attribute_line_ids`; the replaced `attribute_line_ids` no longer exists for later anchors in variant-side children (`addons/product/views/product_views.xml`).
- `purchase`, `repair`, `sale`, `mrp` extend or clone the catalog search (`addons/purchase/views/product_views.xml`, `addons/repair/views/product_views.xml`, `addons/sale/views/product_views.xml`, `addons/mrp/views/product_views.xml`).

### Where product lists are opened

| Menu / entry | Action | List and search | File |
|---|---|---|---|
| Sales > Products | `sale.product_template_action` | sellable list; base search | `addons/sale/views/product_views.xml` |
| Invoicing customers / vendors | `account.product_product_action_sellable`, `account.product_product_action_purchasable` | sellable / purchasable list | `addons/account/views/product_view.xml` |
| Purchase | `purchase.product_normal_action_puchased` | purchasable list; base search | `addons/purchase/views/purchase_views.xml` |
| Inventory, Repairs | `stock.product_template_action_product` | default list; stock search | `addons/stock/views/product_views.xml`, `addons/repair/views/repair_views.xml` |
| Inventory > Stock | `stock.action_product_stock_view` | `stock.product_product_stock_tree`, variant | `addons/stock/views/product_views.xml`, `addons/mrp/views/product_views.xml` |
| Manufacturing | `mrp.product_template_action` | default list; mrp search | `addons/mrp/views/product_views.xml` |
| Website eCommerce | `website_sale.product_template_action_website` | web list and kanban via `list_view_ref`, `kanban_view_ref` context | `addons/website_sale/views/product_views.xml` |
| Point of Sale | `point_of_sale.product_template_action_pos_product` | POS list via `list_view_ref` | `addons/point_of_sale/views/product_view.xml` |
| Variants stat button | `product.product_variant_action` | variant list and search | `addons/product/views/product_views.xml` |

`product.product_template_action` and `product.product_template_action_all` are the base module's own actions (`addons/product/views/product_template_views.xml`, `addons/product/views/product_views.xml`).

### Web shop (QWeb, not `ir.ui.view` forms)

- Product page: `website_sale.product` (`#product_details`, `#o_wsale_product_details_content`) and `website_sale.product_title` (`addons/website_sale/templates/product_page_templates.xml`).
- Shop grid card: `website_sale.products_item` (`.o_wsale_product_information`), which calls `website_sale.product_title_and_details` (`.o_wsale_products_item_title`) (`addons/website_sale/templates/product_tile_templates.xml`).
- Variant selection on the page is driven by `_get_combination_info` (`addons/website_sale/models/product_template.py`); variant-dependent values must be handled there, not only in the template.

### Checklist for a new template field

Edit from our addon by inheriting, never in place. `condition_grade` is a worked example, though it leaves out the catalog picker and the shop grid (`addons/take_ownership/views/product_views.xml`):

1. Form: `product.product_template_form_view` covers template and variant (`addons/product/views/product_views.xml`).
2. Lists: `product.product_template_tree_view` and `product.product_product_tree_view` (`addons/product/views/product_template_views.xml`, `addons/product/views/product_views.xml`).
3. Kanbans: `product.product_template_kanban_view`, `product.product_kanban_view`, optionally `product.product_view_kanban_catalog` (`addons/product/views/product_template_views.xml`, `addons/product/views/product_views.xml`).
4. Search: `product.product_template_search_view`, plus `product.product_view_search_catalog` (`addons/product/views/product_views.xml`).
5. Shop: `website_sale.product` and `website_sale.products_item`; add `website_sale` to `depends` (`addons/website_sale/templates/product_page_templates.xml`, `addons/website_sale/templates/product_tile_templates.xml`).

## Security

- Groups: `product.group_product_manager` (create/edit), `product.group_product_variant`, `product.group_product_pricelist`, `product.group_show_uom_price` (`addons/product/security/product_security.xml`); `uom.group_uom` (`addons/uom/security/uom_security.xml`).
- Access and record rules are both rows of `ir.access.csv` (`operation` such as `r`, `crud`, plus `domain`): internal users read products, managers write; company rules are rows without a group (`addons/product/security/ir.access.csv`, `addons/uom/security/ir.access.csv`).
- `standard_price` is restricted to `base.group_user` at field level (`addons/product/models/product_template.py`).

## Demo data

- With `take_ownership` installed with demo data, all the products below are archived and ten sample devices take their place (`addons/take_ownership/demo/product_demo.xml`). Tests and code that look them up by XML id still find them, inactive.
- Loaded from the manifest `demo` key: `addons/product/data/product_demo.xml`, `addons/product/data/product_attribute_demo.xml`, `addons/product/data/product_category_demo.xml`, `addons/product/data/product_supplierinfo_demo.xml`, `addons/product/data/product_document_demo.xml`.
- The demo file turns on `product.group_product_variant` for internal users (`addons/product/data/product_demo.xml`). Shop categories such as `website_sale.public_category_desks` are in `addons/website_sale/data/demo.xml`.

All ids below take the `product.` prefix (`addons/product/data/product_demo.xml`):

| Kind | XML ids |
|---|---|
| Explicit templates | `product_product_4_product_template` (Customizable Desk), `product_product_11_product_template` (Conference Chair), `product_template_acoustic_bloc_screens`, `product_template_dining_table` |
| Templates aliased by script | `product_template_5`, `product_template_8`, `product_template_13`, `sofa_product_template`, `desk_organizer_product_template` |
| Variant aliases added by script | `product_product_4e`, `product_product_4f`, `product_product_25` (the last from `_demo_configure_variants` in `addons/product/models/product_template.py`) |
| Services, expenses, delivery | `product_product_1`, `product_product_2`, `expense_product`, `expense_hotel`, `product_delivery_01`, `product_delivery_02`, `product_order_01`, `product_product_local_delivery`, `product_product_furniture` |
| Variants of the multi-variant ones | `product_product_4`, `product_product_4b`, `product_product_4c`, `product_product_8`, `product_product_8_glass`, `product_product_8_metal`, `product_product_11`, `product_product_11b`, `consu_delivery_01`, `consu_delivery_01_velvet`, `consu_delivery_01_leather`, `product_product_acoustic_bloc_screens_black`, `product_product_acoustic_bloc_screens_white` |
| Other goods | `product_product_3`, `product_product_5`, `product_product_6`, `product_product_7`, `product_product_9`, `product_product_10`, `product_product_12`, `product_product_13`, `product_product_16`, `product_product_20`, `product_product_22`, `product_product_24`, `product_product_27`, `consu_delivery_02`, `consu_delivery_03`, `desk_organizer`, `desk_pad`, `monitor_stand`, `office_combo` |

A `product.product` record loaded from XML without `product_tmpl_id` also gets a template id `<xmlid>_product_template` (`_load_records` in `odoo/orm/models.py`).

## Tests

- `addons/product/tests/` and `addons/uom/tests/`. Base classes `ProductCommon`, `ProductVariantsCommon` (`addons/product/tests/common.py`), `UomCommon` (`addons/uom/tests/common.py`).
- `ProductCommon` archives all pricelists; call `_enable_pricelists` or `_enable_variants` when needed (`addons/product/tests/common.py`).
- Most classes are tagged `post_install`, `-at_install`, for example `addons/product/tests/test_variants.py`.

## Traps (older Odoo habits)

- There is no `detailed_type`: `type` is `consu`, `service`, `combo`, and stock tracking is the boolean `is_storable` (`addons/product/models/product_template.py`).
- Packaging is units: `uom_ids` on the template, `extra_uom_ids` on the variant, barcodes in `product.uom` (`addons/product/models/product_template.py`, `addons/product/models/product_uom.py`).
- Units have no category model; they form a tree through `relative_uom_id` (`addons/uom/models/uom_uom.py`).
- Uniqueness uses `models.UniqueIndex`, and security uses `ir.access.csv` (`addons/product/models/product_product.py`, `addons/product/security/ir.access.csv`).
- `qty_available` depends on what is installed: a stored company-dependent Float with `product` alone (`addons/product/models/product_product.py`), a non-stored compute with `stock` (`addons/stock/models/product.py`).
