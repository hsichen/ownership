# Inventory (stock, stock_account, sale_stock)

Overview: [../spec.md](../spec.md). All modules: [modules.md](modules.md).

## Scope and modules

| Module | What it does |
|---|---|
| `addons/stock/` | Inventory app: moves, transfers, quants, serial numbers, warehouses, rules. Depends on `product` (`addons/stock/__manifest__.py`). |
| `addons/stock_account/` | Valuation and accounting entries; auto-installs with `stock` + `account` (`addons/stock_account/__manifest__.py`). |
| `addons/sale_stock/` | Sales orders create deliveries; depends on `sale`, `stock_account`, auto-installs (`addons/sale_stock/__manifest__.py`). |
| `addons/stock_delivery/` | Shipping carriers on transfers and packages (`addons/stock_delivery/__manifest__.py`). |
| `addons/stock_dropshipping/` | Vendor-to-customer drop shipping (`addons/stock_dropshipping/__manifest__.py`). |
| `addons/stock_fleet/` | Transport management with fleet vehicles (`addons/stock_fleet/__manifest__.py`). |
| `addons/stock_landed_costs/` | Adds landed costs to reception value (`addons/stock_landed_costs/__manifest__.py`). |
| `addons/stock_maintenance/` | Shows lots used in maintenance (`addons/stock_maintenance/__manifest__.py`). |
| `addons/stock_sms/` | SMS when a delivery is done (`addons/stock_sms/__manifest__.py`). |

The web shop's stock behaviour is in a different module, `addons/website_sale_stock/`.

## Main models

| Model | File | Holds |
|---|---|---|
| `stock.move` | `addons/stock/models/stock_move.py` | Demand `product_uom_qty`, reserved/done `quantity`, flag `picked`, unit `uom_id`, `location_id` to `location_dest_id`, chain `move_orig_ids` / `move_dest_ids`. |
| `stock.move.line` | `addons/stock/models/stock_move_line.py` | Detail of a move: `quantity`, `picked`, `lot_id` or `lot_name`, `package_id`, `result_package_id`, `owner_id`. |
| `stock.picking` | `addons/stock/models/stock_picking.py` | Transfer grouping moves; `picking_type_id`, `backorder_id`, `return_id`; `state` computed by `_compute_state`. |
| `stock.picking.type` | `addons/stock/models/stock_picking_type.py` | Operation type: `code` (`incoming`, `outgoing`, `internal`), `reservation_method`, `create_backorder`, `use_create_lots`, `use_existing_lots`. |
| `stock.quant` | `addons/stock/models/stock_quant.py` | Actual stock per product/location/lot/package/owner: `quantity`, `reserved_quantity`, computed `available_quantity`. |
| `stock.lot` | `addons/stock/models/stock_lot.py` | Lot or serial number: `name`, `ref`, `product_id`, `product_qty`, `location_id`, `partner_ids`, `lot_properties`, `note`; has chatter. |
| `stock.location` | `addons/stock/models/stock_location.py` | Tree; `usage` is `supplier`, `view`, `internal`, `customer`, `inventory`, `production` or `transit`. |
| `stock.route` | `addons/stock/models/stock_location.py` | Set of rules; selectable on product, category, warehouse, package type (plus sales line, `sale_selectable` in `addons/sale_stock/models/stock.py`). |
| `stock.rule` | `addons/stock/models/stock_rule.py` | `action` (`pull`, `push`, `pull_push`), `procure_method` (`make_to_stock`, `make_to_order`, `mts_else_mto`), source/destination, `delay`. |
| `stock.warehouse` | `addons/stock/models/stock_warehouse.py` | `lot_stock_id`, `code`, `reception_steps`, `delivery_steps`; creates its picking types and routes. |
| `stock.warehouse.orderpoint` | `addons/stock/models/stock_orderpoint.py` | Reordering rules. |
| `stock.reference` | `addons/stock/models/stock_reference.py` | Links moves of one supply chain; `sale_ids` added in `addons/sale_stock/models/stock_reference.py`. |
| `stock.package` | `addons/stock/models/stock_package.py` | Packages. |
| `stock.picking.batch` | `addons/stock/models/stock_picking_batch.py` | Batch and wave transfers, part of `stock` itself. |
| `stock.putaway.rule`, `product.removal` | `addons/stock/models/product_strategy.py` | Where to store; which quants to take first. |

## Key flows

**Confirm.** `stock.picking.action_confirm` -> `stock.move._action_confirm` (sets `confirmed`/`waiting`, runs `stock.rule.run` for make-to-order, assigns a picking, merges) -> `_action_assign` for eligible moves (`addons/stock/models/stock_picking.py`, `addons/stock/models/stock_move.py`).

**Reserve.** `stock.picking.action_assign` -> `stock.move._action_assign` -> `_update_reserved_quantity` -> creates `stock.move.line` and raises `reserved_quantity` on quants (`addons/stock/models/stock_move.py`).

- Quants are picked by `stock.quant._gather`, ordered by removal strategy (`fifo`, `lifo`, `closest`, `least_packages`) in `addons/stock/models/stock_quant.py`.
- No reservation from `supplier`, `customer`, `inventory`, `production` locations or for non-storable products: `_should_bypass_reservation` in `addons/stock/models/stock_move.py`.
- The daily cron reserves moves whose `reservation_date` has arrived or whose operation type has `reservation_method` `at_confirm` (the other values are `manual`, `by_date`) (`_get_moves_to_assign_domain` in `addons/stock/models/stock_rule.py`, `addons/stock/models/stock_picking_type.py`).

**Validate.** `stock.picking.button_validate` -> `_sanity_check` (lot/serial required) -> `_pre_action_done_hook` (backorder wizard) -> `_action_done` -> `stock.move._action_done` -> `_create_backorder`, `stock.move.line._action_done` (moves quants via `_synchronize_quant`), `_push_apply`, then `_action_assign` on destination moves (`addons/stock/models/stock_picking.py`, `addons/stock/models/stock_move.py`, `addons/stock/models/stock_move_line.py`).

- `button_validate` may return a wizard action instead of `True`; context keys `skip_backorder`, `skip_sanity_check`, `cancel_backorder` control it (`addons/stock/models/stock_picking.py`).
- When nothing is flagged `picked`, `_pre_action_done_hook` marks all moves picked; at done, unpicked move lines of picked moves are deleted and unpicked moves are not done (`addons/stock/models/stock_picking.py`, `addons/stock/models/stock_move.py`).

**Procurement.** `stock.rule.run([Procurement, ...])` -> `_get_rule` -> `_run_pull` (or `_run_<action>` from other modules) creates and confirms moves (`addons/stock/models/stock_rule.py`).

**Scheduler.** Cron `stock.ir_cron_scheduler_action` (`addons/stock/data/stock_sequence_data.xml`) calls `run_scheduler`: reordering rules, reservation, quant cleanup (`addons/stock/models/stock_rule.py`).

**Inventory adjustment.** Set `inventory_quantity` on a quant in `inventory_mode`, then `action_apply_inventory` -> `_apply_inventory`, which creates and validates a move to or from the product's `property_stock_inventory` location (`addons/stock/models/stock_quant.py`).

**Scrap.** A `stock.move` with `is_scrap`, via `action_scrap` / `_action_scrap` (`addons/stock/models/stock_move.py`).

**Sales delivery.** `sale.order._action_confirm` -> `sale.order.line._action_launch_stock_rule` -> `stock.rule.run`; line gets `move_ids` / `sale_line_id`, `qty_delivered_method` `stock_move` (`addons/sale_stock/models/sale_order.py`, `addons/sale_stock/models/sale_order_line.py`, `addons/sale_stock/models/stock.py`).

- Extension hooks: `_prepare_procurement_values`, `_create_procurements`, `_get_qty_procurement` (`addons/sale_stock/models/sale_order_line.py`); `stock.rule._get_custom_move_fields` (`addons/sale_stock/models/stock.py`).

## Serial numbers

- Template `store_by` (`untracked`, `quantity`, `lot`, `serial`) is the UI field; it writes `is_storable` and `tracking` (`addons/stock/models/product.py`).
- `is_storable` is declared in `addons/product/models/product_template.py`; `tracking` is `lot`, `serial` or False (`addons/stock/models/product.py`).
- Lot names are unique per product per company, `_check_unique_lot` (`addons/stock/models/stock_lot.py`). A serial's stock is checked by `stock.quant.check_quantity` (`addons/stock/models/stock_quant.py`).
- On receipt, `lot_name` text becomes a `stock.lot` (`_create_and_assign_production_lot`) if the operation type allows creation (`addons/stock/models/stock_move_line.py`).
- `generate_lot_names` and `_get_next_serial` build series; the product's sequence is `lot_sequence_id` (`addons/stock/models/stock_lot.py`, `addons/stock/models/product.py`).
- Serial-to-customer links: `partner_ids` set on delivery (`addons/stock/models/stock_move_line.py`); `sale_order_ids` and `action_view_so` (`addons/sale_stock/models/stock.py`).
- Grade and battery health are on the product, not the serial number: one product has one grade (`addons/take_ownership/models/product_template.py`). `stock` isn't a dependency of our addon.
- Other per-device data has a natural home on `stock.lot`, via a field in `addons/<our_addon>/...` or per-product Properties `lot_properties_definition` (`addons/stock/models/product.py`, `addons/stock/models/stock_lot.py`). Product-level data belongs on the product instead.

## Product quantities

- `product` declares `qty_available` (stored, company-dependent), `virtual_available`, `incoming_qty`, `outgoing_qty`, `free_qty` (`addons/product/models/product_product.py`); `stock` makes `qty_available` a non-stored compute from quants and overrides `_compute_quantities` (`addons/stock/models/product.py`).
- Computed in `_compute_quantities_dict`: forecast = on hand + incoming - outgoing - expired unreserved; free = on hand - reserved - expired unreserved (`addons/stock/models/product.py`).
- Values depend on context: `warehouse_id`, `location`, `lot_id`, `owner_id`, `package_id`, `from_date`, `to_date` (`addons/stock/models/product.py`).
- Writing `qty_available` (storable goods, value not negative) performs a real inventory adjustment in the first warehouse of the current company; on a template it writes to the first variant (`_inverse_qty_available` in `addons/stock/models/product.py`).
- The forecast report is `action_product_forecast_report` / `action_product_tmpl_forecast_report` (`addons/stock/models/product.py`, `addons/stock/report/stock_forecasted.py`).

## Valuation (stock_account)

There is no `stock.valuation.layer` model in this version's `addons/stock_account/models/`. Value lives on moves; manual changes are `product.value` records.

| Item | Where |
|---|---|
| `stock.move.value`, `is_in`, `is_out`, `is_dropship`, `remaining_qty`, `remaining_value`, `value_manual` | `addons/stock_account/models/stock_move.py` |
| `product.value` (history of cost / move value changes) | `addons/stock_account/models/product_value.py` |
| `product.product.avg_cost`, `total_value` (computed, accept `to_date`); `lot_valuated` | `addons/stock_account/models/product.py` |
| `stock.lot.standard_price`, `avg_cost`, `total_value` | `addons/stock_account/models/stock_lot.py` |
| `stock.quant.value` (stock managers only) | `addons/stock_account/models/stock_quant.py` |
| `stock.location.valuation_account_id`, `is_valued` | `addons/stock_account/models/stock_location.py` |
| `stock.avco.report` (audit) | `addons/stock_account/report/stock_avco_audit_report.py` |

- Settings: company `cost_method`, `inventory_valuation` (`periodic`, `real_time`), `inventory_period` (`addons/account/models/company.py`); category `property_cost_method`, `property_valuation` (`addons/account/models/product.py`). `stock_account` adds `fifo` (`addons/stock_account/models/res_company.py`).
- Product `cost_method` and `valuation` are computed from category, falling back to company (`addons/account/models/product.py`).
- Valued means entering or leaving the company's `internal`/`transit` locations; lines owned by another partner are excluded (`addons/stock_account/models/stock_location.py`, `addons/stock_account/models/stock_move_line.py`).
- At done: `_set_value`, COGS refresh, `_create_account_move`, analytic lines (`_action_done` in `addons/stock_account/models/stock_move.py`).
- Incoming value priority: manual, vendor bill, production, quotation/order, returns, previous company, standard price, plus extras (`_get_value_data` in `addons/stock_account/models/stock_move.py`). Outgoing value is stored negative (`_set_value`, same file).
- A stock move posts a journal entry only if `real_time` AND one of its locations has a `valuation_account_id` (`_should_create_account_move` in `addons/stock_account/models/stock_move.py`).
- Otherwise: COGS lines come from invoice posting (`_create_cogs_lines` in `addons/account/models/account_move.py`); periodic companies post a closing entry with `action_close_stock_valuation` or cron `account.ir_cron_post_stock_valuation` (`addons/account/models/company.py`, `addons/account/data/service_cron.xml`).
- `lot_valuated` gives per-serial cost; enabling it fails while untracked quantity is on hand (`write` in `addons/stock_account/models/product.py`).

## Views and extension points

Product views, all in `addons/stock/views/product_views.xml` unless noted:

| XML id (`stock.` prefix) | Inherits | What it adds / anchors |
|---|---|---|
| `product_template_form_view_stock` | `product.product_template_form_view` | `store_by`, `qty_available`, groups `operations` and `traceability` around `group_lots_and_weight`, descriptions in page `inventory` |
| `product_template_form_view_procurement_button` | `product.product_template_only_form_view` | Stat buttons around button `action_open_documents` |
| `product_form_view_procurement_button` | `product.product_normal_form_view` | Variant stat buttons |
| `view_stock_product_template_tree` | `product.product_template_tree_view` | `qty_available` visibility, `responsible_id` |
| `view_stock_product_tree` | `product.product_product_tree_view` | Group on `qty_available` |
| `product_template_kanban_stock_view` | `product.product_template_kanban_view` | On-hand block |
| `product_view_kanban_catalog` | `product.product_view_kanban_catalog` | Available / on hand under `o_kanban_price` |
| `product_template_search_view_inherit_stock` | `product.product_template_search_view` | Filter `is_storable` |
| `product_template_search_form_view_stock` | same, `mode` primary | `location_id`, `warehouse_id` search fields |
| `product_search_form_view_stock`, `stock_product_search_form_view` | `product.product_search_form_view` | Variant search fields and filters |
| `product_product_stock_tree` | (own list) | Stock report list |

- `stock_account` inherits `stock.product_template_form_view_stock` to put `lot_valuated` before `label[@for='serial_prefix_format']`, and `stock.product_product_stock_tree` for cost columns (`addons/stock_account/views/product_views.xml`).
- `sale_stock` removes `free_qty_no_stock` from `sale.product_template_form_view` (`addons/sale_stock/views/product_views.xml`).
- `stock` deactivates `product.product_view_list_qty` (`addons/stock/views/product_views.xml`).

Other useful ids:

| XML id | File |
|---|---|
| `stock.view_production_lot_form` (groups `main_group`, `inventory_group`), `view_production_lot_tree`, `view_production_lot_kanban`, `search_product_lot_filter` | `addons/stock/views/stock_lot_views.xml` |
| `stock.quant_search_view`, `view_stock_quant_tree_simple`, `view_stock_quant_tree_editable`, `view_stock_quant_tree_inventory_editable` | `addons/stock/views/stock_quant_views.xml` |
| `stock.view_picking_form` (pages `operations`, `extra`, `note`), `vpicktree`, `view_picking_internal_search` | `addons/stock/views/stock_picking_views.xml` |
| `stock.view_stock_move_operations`, `view_move_form` | `addons/stock/views/stock_move_views.xml` |
| `stock.view_location_form` | `addons/stock/views/stock_location_views.xml` |

JS and Owl templates are under `addons/stock/static/src/` in `web.assets_backend`; the forecast graph is lazy-loaded via `web.assets_backend_lazy` (`addons/stock/__manifest__.py`).

## Security

- Groups `stock.group_stock_user` and `stock.group_stock_manager`, under privilege `res_groups_privilege_inventory` (`addons/stock/security/stock_security.xml`).
- Feature-toggle groups include `group_production_lot`, `group_stock_multi_locations`, `group_stock_multi_warehouses`, `group_adv_location`, `group_tracking_lot`, `group_tracking_owner`, `group_lot_on_delivery_slip` (`addons/stock/security/stock_security.xml`). Fields hidden by them look missing when the setting is off.
- `stock_account.group_lot_on_invoice` (`addons/stock_account/security/stock_account_security.xml`).
- ACLs and multi-company record rules share one file format, `ir.access.csv`; a row with no group is a restriction rule (`addons/stock/security/ir.access.csv`, `addons/stock_account/security/ir.access.csv`, `addons/sale_stock/security/ir.access.csv`).
- Any internal user can read quants; stock users have no delete on quants or moves (`addons/stock/security/ir.access.csv`). Portal users read their own transfers (`addons/sale_stock/security/ir.access.csv`).

## Tests

| Where | Base class | Notes |
|---|---|---|
| `addons/stock/tests/` | `TestStockCommon` (`addons/stock/tests/common.py`): own warehouse, `_create_move` | `test_move.py` is tagged `at_install`; serials in `test_stock_lot.py`, `test_generate_serial_numbers.py` |
| `addons/stock_account/tests/` | `TestStockValuationCommon` (`addons/stock_account/tests/common.py`) | Loads `generic_coa` |
| `addons/sale_stock/tests/` | `TestSaleStockCommon` (`addons/sale_stock/tests/common.py`): `_so_deliver` | `test_sale_stock.py` is `post_install` |

Tours are in `addons/stock/static/tests/tours/`, JS unit tests in `addons/stock/static/tests/` (`addons/stock/__manifest__.py`).

## Traps

- Names that differ from older Odoo: `quantity` and `picked` on moves and lines (no `quantity_done` / `qty_done` fields), `uom_id` as the unit, `stock.package`, `stock.reference` for grouping (`addons/stock/models/stock_move.py`, `addons/stock/models/stock_move_line.py`, `addons/stock/models/stock_package.py`, `addons/stock/models/stock_reference.py`).
- Stockable products are `type == 'consu'` with `is_storable`, not a separate type (`addons/stock/models/product.py`).
- Never write `quantity` / `reserved_quantity` on quants; they are readonly and driven by moves or inventory adjustment (`addons/stock/models/stock_quant.py`).
- `stock.picking.state` is computed from its moves (`_compute_state` in `addons/stock/models/stock_picking.py`); move state `confirmed` is labelled "Waiting" and `assigned` "Available" (`addons/stock/models/stock_move.py`).
- `action_confirm` can return a zero-demand wizard; that check is skipped while tests run (`addons/stock/models/stock_picking.py`).
- `stock` replaces `div[@name='on_hand_qty_kanban']` and `div[@name='tracking_and_qty_no_stock']`, so do not anchor on them when `stock` is installed (`addons/stock/views/product_views.xml`).
- Adding a button or field to the template form may need separate inherits for the variant form (`product.product_normal_form_view`), as `stock` does (`addons/stock/views/product_views.xml`).
- Editing a done move line rewrites quants and, with `stock_account`, replays valuation (`addons/stock/models/stock_move_line.py`, `addons/stock_account/models/stock_move_line.py`).
