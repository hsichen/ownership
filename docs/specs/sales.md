# Sales

Quotations, sales orders, invoicing from orders, and the Sales app. Overview: [../spec.md](../spec.md).
Changes go in `addons/<our_addon>/...`, never in the modules below.

## Scope and modules

- `addons/sale/` (`addons/sale/__manifest__.py`): models, views, menus, reports, portal. Depends on `sales_team`, `account_payment`, `utm`.
- `addons/sale_management/` (`addons/sale_management/__manifest__.py`): the installable "Sales" app. Adds quotation templates (`sale.order.template`), optional lines and `digest`.
- The menu root `sale.sale_menu_root` is declared `active="False"` in `addons/sale/views/sale_menus.xml`; `sale_management` activates it (`addons/sale_management/views/sale_management_menus.xml`, hooks in `addons/sale_management/__init__.py`).
- `addons/website_sale/__manifest__.py` depends on `sale`, not on `sale_management`. Do not assume the Sales menus or templates exist on a shop-only database; declare the dependency you need.

| Bridge module (manifest) | What it adds |
|---|---|
| `addons/sale_stock/__manifest__.py` | Deliveries from orders (`sale` + `stock_account`, auto-install). |
| `addons/sale_loyalty/__manifest__.py` | Discounts and loyalty programs on orders. |
| `addons/sale_loyalty_delivery/__manifest__.py` | Free-shipping rewards. |
| `addons/sale_margin/__manifest__.py` | Margins on orders. |
| `addons/sale_product_matrix/__manifest__.py` | Grid entry of variants. |
| `addons/sale_pdf_quote_builder/__manifest__.py` | PDF quotation builder. |
| `addons/sale_crm/__manifest__.py` | Opportunity to quotation. |
| `addons/sale_purchase/__manifest__.py` | Service outsourcing through purchases. |
| `addons/sale_mrp/__manifest__.py` | Sales and manufacturing. |
| `addons/sale_project/__manifest__.py` | Task and project generation (with `addons/sale_service/__manifest__.py`). |
| `addons/sale_timesheet/__manifest__.py` | Invoicing from timesheets. |
| `addons/sale_expense/__manifest__.py` | Re-invoicing expenses. |
| `addons/sale_edi_ubl/__manifest__.py` | Import of UBL electronic orders. |
| `addons/sale_sms/__manifest__.py` | SMS integration. |
| `addons/sale_gelato/__manifest__.py` | Print-on-demand through Gelato. |

## Main models

| Model | File | Holds |
|---|---|---|
| `sale.order` | `addons/sale/models/sale_order.py` | Header. Mixins include `portal.mixin`, `product.catalog.mixin`, `mail.activity.mixin`, `utm.mixin`. |
| `sale.order.line` | `addons/sale/models/sale_order_line.py` | `product_id`, `product_uom_qty`, `product_uom_id`, `tax_ids`, `price_unit`, `discount`, `name`, `label`, `display_type` (`line_section`, `line_subsection`, `line_note`), `is_downpayment`, `linked_line_id`, `combo_item_id`. |
| `product.template` (extension) | `addons/sale/models/product_template.py` | `invoice_policy`, `sale_delay`, `optional_product_ids`, `sale_line_warn_msg`, `reinvoice_policy`, `sales_count`. |
| `product.product` (extension) | `addons/sale/models/product_product.py` | `sales_count`, `previously_bought_by_customer`, `action_view_sales`. |
| `sale.advance.payment.inv` | `addons/sale/wizard/sale_make_invoice_advance.py` | "Create invoice" wizard: `delivered`, `percentage`, `fixed`. |
| `sale.report` | `addons/sale/report/sale_report.py` | SQL analysis model; `_get_done_states` returns `["sale"]`. |
| `sale.order.template`, `sale.order.template.line` | `addons/sale_management/models/sale_order_template.py`, `addons/sale_management/models/sale_order_template_line.py` | Quotation templates. |

Settings live in `addons/sale/wizard/res_config_settings.py` (under `wizard/`, not `models/`).

## States and flow

`sale.order.state` is `draft` (Quotation), `sent`, `sale` (Sales Order), `cancel`: `SALE_ORDER_STATE` in `addons/sale/models/sale_order.py`. There is no `done`; locking is the boolean `locked`. `invoice_status` is `no`, `to invoice`, `invoiced`, `upselling` (`INVOICE_STATUS`, same file).

All methods below are in `addons/sale/models/sale_order.py` unless another file is named.

1. Create: `create` takes `name` from the `sale.order` sequence.
2. Send: `action_quotation_send` opens `mail.compose.message` with `_find_mail_template`; `action_quotation_sent` only marks a draft as `sent`.
3. Confirm: `action_confirm` -> `_confirmation_error_message` -> line `_validate_analytic_distribution` -> `write(_prepare_confirmation_values())` (`state`, `date_order`) -> `_action_confirm` (empty hook; `sale_stock` and others extend it) -> `action_lock` if `_should_be_locked` -> `_send_order_confirmation_mail` only with context `send_email`.
4. `sale_management` also overrides `action_confirm` and `_get_confirmation_template` to use the template's mail (`addons/sale_management/models/sale_order.py`).
5. Invoice from the backend: button `create_invoice` in `sale.view_order_form` -> action `sale.action_view_sale_advance_payment_inv` -> `create_invoices` -> wizard `_create_invoices` (`addons/sale/wizard/sale_make_invoice_advance.py`).
6. Regular invoice: `sale.order._create_invoices(final, grouped)` -> `_prepare_invoice` -> `_get_invoiceable_lines` -> line `_prepare_invoice_lines_vals_list` / `_prepare_invoice_line` (`addons/sale/models/sale_order_line.py`) -> `_create_account_invoices` (sudo).
7. Down payment: the same wizard builds lines with `account.tax._prepare_down_payment_lines` and `_create_down_payment_lines_from_base_lines`.
8. Cancel and reset: `action_cancel` (refused when `locked`; cancels draft invoices), `action_draft` (from `cancel` or `sent`, clears the signature).
9. Stop invoicing: `action_close_invoicing` / `action_reopen_order` toggle `invoicing_closed`.

Online path:

- Signature: route `/my/orders/<int:order_id>/accept` (`addons/sale/controllers/portal.py`) -> `_validate_order` -> `action_confirm` with `send_email`, unless payment is still required (`_has_to_be_paid`).
- Payment: `_post_process` -> `_check_amount_and_confirm_order` -> `action_confirm`; if `company.sale_automatic_invoice`, `_invoice_sale_orders` (`addons/sale/models/payment_transaction.py`).

Line quantities: `qty_to_invoice` follows `invoice_policy` (`order` uses ordered quantity, `delivery` uses `qty_delivered`; an overage with `invoice_overages` on the order also uses `qty_delivered`), in `_compute_qty_to_invoice` of `addons/sale/models/sale_order_line.py`.

## Price and tax computation

All in `addons/sale/models/sale_order_line.py` unless noted.

- Taxes: `_compute_tax_ids` takes `product_id.taxes_id` for the company, then `fiscal_position.map_tax`. Productless lines get `company.account_sale_tax_id`; combo lines get none.
- Price: `_compute_pricelist_item_id` -> `_compute_price_unit` -> `_reset_price_unit` -> `_get_display_price` -> `_get_pricelist_price`, then adapted to the order's `document_tax_mode`.
- A manual price is detected by `price_unit` differing from `technical_price_unit`; it is kept unless context `force_price_recomputation` is set. Invoiced, down payment and global discount lines are skipped.
- `_compute_discount` fills `discount` from the pricelist rule only when the discount feature is enabled.
- Amounts: `_prepare_base_line_for_taxes_computation` feeds `account.tax`; `_compute_amount` sets `price_subtotal`, `price_total`, `price_tax`.
- Order totals: `_compute_amounts` and `_compute_tax_totals` in `addons/sale/models/sale_order.py` use `account.tax._get_tax_totals_summary`, including early payment discount lines. Do not sum lines by hand.
- "Update prices" and "update taxes" use `_recompute_prices` / `_recompute_taxes` (`addons/sale/models/sale_order.py`).
- A new per-line price factor belongs in an override of `_get_display_price` or `_get_pricelist_price`; extra description text in `_get_sale_order_line_multiline_description_sale`.

## Sales app: menus and product views

Sales > Products > Products:

- Menu `sale.menu_product_template_action` under `sale.product_menu_catalog` (`addons/sale/views/sale_menus.xml`).
- Action `sale.product_template_action` (`addons/sale/views/product_views.xml`), `res_model` `product.template`, `path` `products`, context `search_default_filter_to_sell`.

| Mode | View used by that action | File |
|---|---|---|
| kanban | no `view_id`: default `product.template` kanban, `product.product_template_kanban_view` | `addons/product/views/product_template_views.xml` |
| list | `account.product_template_list_view_sellable_inherit` -> `product.product_template_list_view_sellable` -> `product.product_template_tree_view` | `addons/account/views/product_view.xml`, `addons/product/views/product_template_views.xml` |
| form | no `view_id`: `product.product_template_only_form_view` (priority 8), child of `product.product_template_form_view` | `addons/product/views/product_template_views.xml`, `addons/product/views/product_views.xml` |
| search | `product.product_template_search_view` | `addons/product/views/product_views.xml` |

- `take_ownership` adds the grade and battery health to these product views (`addons/take_ownership/views/product_views.xml`). Orders, their PDF, the portal and the product catalog below don't show them ([take-ownership.md](take-ownership.md)).
- Trap: `product.product_template_action` (`addons/product/views/product_template_views.xml`) has the same short id but is a different action.
- Views that `sale` adds on products: `product_template_form_view` (xpath on `page[@name='sales']`, `group[@name='sale']`), `product_template_view_form`, `product_template_form_view_sale`, `product_template_form_view_sale_order_button` (`addons/sale/views/product_views.xml`, `addons/sale/views/product_template_views.xml`).
- Other menus: `sale.menu_sale_quotations` -> `sale.action_quotations_with_onboarding` (`path` `sales`); `sale.menu_sale_order` -> `sale.action_orders` (`path` `orders`), both in `addons/sale/views/sale_order_views.xml`.
- Quotation Templates: `sale_management.sale_order_template_menu` -> `sale_order_template_action` (`addons/sale_management/views/sale_management_menus.xml`).

## Product catalog (from an order)

- The "Catalog" button in the order lines calls `sale.order.line.action_add_from_catalog` (`addons/sale/models/sale_order_line.py`), which sets `child_field="order_line"` and calls the mixin.
- The mixin returns an action on `product.product` (not `product.template`) with kanban `product.product_view_kanban_catalog` and search `product.product_view_search_catalog`: `addons/product/models/product_catalog_mixin.py`.
- `sale` inherits both views (`product_view_kanban_catalog`, `product_view_search_catalog` in `addons/sale/views/product_views.xml`). Kanban anchors: `div[@name='o_kanban_price']`, `t[@t-name='card']` (`addons/product/views/product_views.xml`).
- JS view `product_kanban_catalog`: `addons/product/static/src/product_catalog/kanban_view.js`.
- RPC routes `/product/catalog/order_lines_info` and `/product/catalog/update_order_line_info`: `addons/product/controllers/catalog.py`.
- Hooks to override: `_get_product_catalog_domain` (adds `sale_ok`), `_get_product_catalog_product_data` (`addons/sale/models/sale_order.py`); line `_get_product_catalog_lines_data` (`addons/sale/models/sale_order_line.py`).

## Order views and extension points

| XML id | File | Notes |
|---|---|---|
| `sale.view_order_form` | `addons/sale/views/sale_order_views.xml` | `js_class="sale_order_form"`. Anchors: `div[@name='button_box']`, `group[@name='partner_details']`, `group[@name='order_details']`, `page[@name='order_lines']`, `list[@name='sol_list']`, `page[@name='other_information']`. Lines use widget `sol_o2m`. |
| `sale.sale_order_tree` | `addons/sale/views/sale_order_views.xml` | Base list; `view_order_tree` and `view_quotation_tree` are primary children. |
| `sale.view_sale_order_kanban` | `addons/sale/views/sale_order_views.xml` | Base kanban. |
| `sale.sale_order_list_with_dashboard`, `sale.sale_order_kanban_with_dashboard` | `addons/sale/views/sale_order_views.xml` | Used by both the Quotations and Orders menus through `ir.actions.act_window.view` records; these override the action's `view_id`. |
| `sale.view_sales_order_filter` | `addons/sale/views/sale_order_views.xml` | Base search. |
| `sale_management.sale_order_form_quote` | `addons/sale_management/views/sale_order_views.xml` | Adds `sale_order_template_id`, `is_optional`. |

Backend JS for order lines (product field, configurators) is in `addons/sale/static/src/js/`; bundles are listed in `addons/sale/__manifest__.py`.

## PDF report and portal

- Actions `sale.action_report_saleorder` and `sale.action_report_pro_forma_invoice` (group `sale.group_proforma_sales`): `addons/sale/report/ir_actions_report.xml`.
- Templates: `sale.report_saleorder` -> `sale.report_saleorder_raw` -> `sale.report_saleorder_document` (the body), in `addons/sale/report/ir_actions_report_templates.xml`. Line cell anchors such as `td[@name='td_product_name']`; `div[@id='informations']`.
- Rows come from `_get_order_lines_to_report` (`addons/sale/models/sale_order.py`).
- EDI attachments are added to the PDF in `addons/sale/models/ir_actions_report.py`.
- Portal pages `/my/quotes`, `/my/orders`, `/my/orders/<int:order_id>`: `addons/sale/controllers/portal.py`.
- Portal templates: `sale.sale_order_portal_template` and `sale.sale_order_portal_content` (`addons/sale/views/sale_portal_templates.xml`). The content template has its own line table (`sales_order_table`), separate from the PDF: a change to line display needs both.
- Optional-line quantity edits use route `/my/orders/<int:order_id>/update_line_dict` (`addons/sale_management/controllers/portal.py`).
- Portal JS is in `addons/sale/static/src/interactions/`.

## Security

| Group | Effect on orders | File |
|---|---|---|
| `sales_team.group_sale_salesman` | Own or unassigned orders (create, read, update); own or unassigned lines (also delete). | `addons/sale/security/ir.access.csv` |
| `sales_team.group_sale_salesman_all_leads` | All orders. | `addons/sale/security/ir.access.csv` |
| `sales_team.group_sale_manager` | Full CRUD on orders; templates and pricelists. | `addons/sale/security/ir.access.csv`, `addons/sale_management/security/ir.access.csv` |
| `account.group_account_invoice` | Read and update orders. | `addons/sale/security/ir.access.csv` |
| `base.group_portal` | Read own company's orders. | `addons/sale/security/ir.access.csv` |

- The three sales groups are defined in `addons/sales_team/security/`.
- Feature groups: `sale.group_auto_done_setting`, `sale.group_discount_per_so_line`, `sale.group_warning_sale`, `sale.group_proforma_sales`, `sale.group_services_and_material` (`addons/sale/security/res_groups.xml`).
- Access rights and record rules are one file, `ir.access.csv`, with columns `group_id`, `operation`, `domain` (`addons/sale/security/ir.access.csv`). Do not write `ir.model.access.csv` or `ir.rule` from memory.

## Tests

- Python: `addons/sale/tests/`, `addons/sale_management/tests/`. Most classes are tagged `post_install`, `-at_install`.
- Bases: `SaleCommon`, `TestSaleCommon(AccountTestInvoicingCommon)`, `TestTaxCommonSale` in `addons/sale/tests/common.py`; `SaleManagementCommon` in `addons/sale_management/tests/common.py`.
- Trap: `addons/sale/tests/test_common.py` defines another class also named `TestSaleCommon`. Import from `addons/sale/tests/common.py`.
- Useful files: `addons/sale/tests/test_sale_order.py`, `addons/sale/tests/test_sale_to_invoice.py`, `addons/sale/tests/test_access_rights.py`, `addons/sale/tests/test_product_catalog.py`.
- Tours: `addons/sale/static/tests/tours/`, `addons/sale_management/static/tests/tours/`, started from `addons/sale/tests/test_sale_order_ui.py` and `addons/sale_management/tests/test_sale_ui.py`.
- JS unit tests: `addons/sale/static/tests/`, helpers in `addons/sale/static/tests/sale_test_helpers.js`.

## Traps

- Line fields are `tax_ids`, `product_uom_id`, `product_uom_qty` (`addons/sale/models/sale_order_line.py`).
- `write` blocks product changes when not `product_updatable`, type changes of `display_type`, and protected fields on `locked` orders (`_get_protected_fields`); lines of confirmed orders cannot be deleted, except sections, notes, uninvoiced down payments and an unused expense line removed from the services view (`_check_line_unlink`): `addons/sale/models/sale_order_line.py`.
- Changing `pricelist_id` on a confirmed order raises; only draft or cancelled orders can be deleted (`addons/sale/models/sale_order.py`).
- Section and note lines must have no product, price or quantity (SQL `models.Constraint` in `addons/sale/models/sale_order_line.py`). Skip them when iterating (`_get_priced_lines` in `addons/sale/models/sale_order.py`).
- Actions order their views with `view_ids` and `view_id` together (`_compute_views` in `odoo/addons/base/models/ir_actions.py`); check which view really loads before inheriting.
- Config values are read with `get_bool` / `get_int` (`addons/sale/models/sale_order.py`).
