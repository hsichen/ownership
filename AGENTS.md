# AGENTS.md

This repo is Odoo 20.0 Community (`odoo/release.py`) plus the changes for Take Ownership, a shop that sells refurbished
laptops, phones and tablets (`README.md`).

It is far too big to read in full. Start with [docs/spec.md](docs/spec.md) for how Odoo is built, then open the area
file you need:

| Area | File |
|---|---|
| Our addon: condition grades, battery health, the back-office brand, sample devices | [docs/specs/take-ownership.md](docs/specs/take-ownership.md) |
| Every module in `addons/`, one line each (long: search it, don't read it) | [docs/specs/modules.md](docs/specs/modules.md) |
| Products, variants, categories, pricelists | [docs/specs/products.md](docs/specs/products.md) |
| Quotations and sales orders | [docs/specs/sales.md](docs/specs/sales.md) |
| Invoices, payments, taxes | [docs/specs/invoicing.md](docs/specs/invoicing.md) |
| Stock, transfers, serial numbers | [docs/specs/inventory.md](docs/specs/inventory.md) |
| The web shop | [docs/specs/web-shop.md](docs/specs/web-shop.md) |
| Back-office web client and theming | [docs/specs/web-client.md](docs/specs/web-client.md) |

## Rules

- **Odoo's own modules stay unchanged.** Don't edit, move or reformat anything Odoo ships in `addons/` or `odoo/`. Our
  changes go in our own addons, each a new folder: `addons/<our_addon>/`. Extend models with `_inherit`, views with
  `inherit_id`, and JavaScript with `patch()`; [docs/spec.md](docs/spec.md) shows how.
- **Trust the source over memory.** Much of what you know about Odoo is out of date here: see
  [the list of mistakes](#mistakes-an-agent-trained-on-older-odoo-makes). Before you use an API, find a current use of
  it in `addons/`.
- **Follow the house rules.** `.claude/skills/odoo-guidelines/SKILL.md` covers Python, XML, security and tests;
  `.claude/skills/odoo-web-guidelines/SKILL.md` covers JavaScript, Owl and SCSS; `.claude/skills/odoo-security/SKILL.md`
  covers security audits; `.claude/skills/brand/SKILL.md` has the shop's colors, fonts and tone, for any UI work.
- **Search with `git grep`.** It skips untracked files and is much faster here than a recursive `grep`. Leave out
  translations and bundled libraries: `git grep -n "text" -- addons/sale ':!*/i18n/*' ':!*/static/lib/*'`.

## Set up

Follow "Set up Odoo" in `README.md`. It needs git, uv and PostgreSQL 16 or later. In short, from the repo root:

```
uv venv --python 3.12
uv pip install -r requirements.txt
uv run python odoo-bin -c odoo.conf -i website_sale --with-demo --stop-after-init
```

- `odoo.conf` is in the repo root and git ignores it (`.gitignore`). It names the database (`ownership`), the database
  user (`odoo`) and the data folder (`.odoo-data`). `README.md` has its contents.
- The last command creates the database and installs the web shop with demo data. Run it only once. Without
  `--with-demo`, a new database gets no demo data (`odoo/tools/config.py`).

## Run

Start the server as a background task with your own background-task feature, not with `&` or `nohup`:

```
uv run python odoo-bin -c odoo.conf
```

- It's ready when http://localhost:8069/web/health returns 200 (`addons/web/controllers/home.py`), usually within
  seconds. The back office is at http://localhost:8069/odoo and the shop at http://localhost:8069/shop. Sign in with
  `admin` as both the email and the password (`README.md`).
- **Stop it by stopping that background task.** Don't use `pkill` or `killall`: they can stop a server the user
  started. If port 8069 is taken, the user probably has a server running, so ask them or use `-p 8070`.
- The server doesn't pick up changed Python or XML by itself. After a change, stop it, update the addon, then start it
  again. `--dev` can reload code and read views from the files while you work (`odoo/tools/config.py`).

## What's installed

The setup command installs only what `website_sale` pulls in (`addons/website_sale/__manifest__.py`). That includes
`sale`, `account`, `product` and `website`, but **not** `stock` or `sale_management`. The user may have installed more
since, so check the database (this only reads it):

```
psql -U odoo ownership -c "select name from ir_module_module where state = 'installed' order by name"
```

An addon that uses `stock` or `sale_management` must list it in `depends`, even if it's already installed. Without
`sale_management` the Sales app has no top-level menu (`addons/sale/views/sale_menus.xml`,
`addons/sale_management/views/sale_management_menus.xml`).

## Create an addon

Copy the layout of a small current module rather than running `odoo-bin scaffold`. The scaffold's template is out of
date: it still writes an `ir.model.access.csv`, for a model that no longer exists
(`odoo/cli/templates/default/security/ir.model.access.csv.template`). Use `addons/<our_addon>/security/ir.access.csv`, as in
`addons/product/security/ir.access.csv`.

## Update

After changing an addon's Python fields, XML, CSV or manifest, load the change into the database:

```
uv run python odoo-bin -c odoo.conf -i <our_addon> --stop-after-init    # the first time
uv run python odoo-bin -c odoo.conf -u <our_addon> --stop-after-init    # after each change
```

- Stop the server first, so that it doesn't keep running the old code.
- Read the log as well as the exit code: look for `WARNING` and `ERROR` lines. One warning is normal here:
  `markdown2 is not installed` (`addons/mail/controllers/attachment.py`).
- Records inside `noupdate="1"` are not changed by `-u` (`odoo/tools/convert.py`).

## Test

Use a separate test database, so that a failed run can't leave the shop's data in a bad state. Create it once, and drop
it when you're done:

```
uv run python odoo-bin -c odoo.conf -d ownership_test -p 8070 -i website_sale,<our_addon> --with-demo --stop-after-init
uv run python odoo-bin db -c odoo.conf drop ownership_test
```

Run tests with `--test-tags`, which also stops the server at the end (`odoo/tools/config.py`):

```
# Our addon, after a change
uv run python odoo-bin -c odoo.conf -d ownership_test -p 8070 -u <our_addon> --test-tags /<our_addon>

# One class in one of Odoo's modules
uv run python odoo-bin -c odoo.conf -d ownership_test -p 8070 --test-tags /product:TestVariants

# Browser tests: JavaScript unit tests (here filtered to one suite), tours and page tests
uv run --with websocket-client python odoo-bin -c odoo.conf -d ownership_test -p 8070 --test-tags '/web:WebSuite.test_unit_desktop[@web/core/domain]'
```

- **Zero tests is not a pass.** If the tags match nothing, the exit code is still 0. Look for the last line that says
  `0 failed, 0 error(s) of N tests` and check that N is what you expect (`odoo/tests/result.py`).
- **Browser tests skip themselves without `websocket-client`, and the run still looks like a pass.** The package isn't in
  `requirements.txt`, so add `--with websocket-client` as above, which leaves `.venv` as it is. They also need Google
  Chrome. Search the log for `skipped`: skipped tests count as run in the last line (`odoo/tests/common.py`).
- **Test files must be imported** in `addons/<our_addon>/tests/__init__.py`, or they never run
  (`addons/product/tests/__init__.py` is an example).
- **Leave our tests as `post_install`, which is the default** (`odoo/tests/common.py`). They run once every module is
  loaded.
- **Some of Odoo's own `at_install` tests fail on this database, and that isn't your bug.** They run while modules are
  still loading (`odoo/modules/loading.py`), before the modules that depend on theirs. For example,
  `TestProductPricelist` in `addons/product/tests/test_product_pricelist.py` fails here with a null value in
  `autopost_bills`, a column that belongs to `addons/account/models/partner.py`. To look for regressions, run the
  `post_install` tests: `--test-tags post_install/product`. One of those also fails on unchanged code:
  `test_import_create_product_demo_xls` in `addons/product/tests/test_import_files.py`. If another Odoo test fails, run
  it without your addon before you decide whose bug it is.
- Never skip, delete or loosen a test to make it pass.

## Keep these documents true

Every claim in these files cites the file that proves it. When you change the documentation, run:

```
python3 docs/scripts/check_paths.py      # every cited path exists
python3 docs/scripts/list_modules.py     # after adding a module or changing a manifest: rewrites modules.md
```

Write paths from the repo root in `code style`, and write things that don't exist yet with a placeholder, as in
`addons/<our_addon>/models/`.

## Mistakes an agent trained on older Odoo makes

This is Odoo 20.0. The "If you do it" column tells you how you find out: **silent** (no failure, wrong behaviour), **warns** (log or console only), **raises** (fails loudly). Check server logs and the browser console after every change. `odoo/upgrade_code/` holds scripts for many of these renames, a good place to look when an old name is missing.

### Python and ORM

| Old habit | 20.0 | If you do it | Proof |
|---|---|---|---|
| `_sql_constraints = [...]` | Class attributes `_name = models.Constraint(...)`, `models.Index`, `models.UniqueIndex`; the attribute name starts with `_` | silent apart from a warning: no constraint is created | `odoo/orm/model_classes.py`, `odoo/orm/table_objects.py`, `addons/product/models/product_tag.py` (`_name_uniq`) |
| `def name_get(self)` | Override `_compute_display_name` | silent at runtime: never called (only the `test_lint` check flags it) | `odoo/orm/models.py`, `odoo/addons/test_lint/tests/test_model_attributes.py`, `addons/product/models/product_attribute_custom_value.py` |
| `def _name_search(...)`; `name_search(args=...)` | `_search_display_name(operator, value)` or `_rec_names_search`; the keyword is `domain=` | override is silent; `args=` raises | `odoo/orm/models.py` (`_search_display_name`, `name_search`) |
| `read_group(domain, fields, groupby, lazy=...)` returning dicts | `_read_group` (records) or `read_group` (ids), both `(domain, groupby, aggregates)` returning tuples; `formatted_read_group` for dicts | `lazy=` raises; positionally, old `fields` is read as `groupby` and old `groupby` as `aggregates` | `odoo/orm/models.py`, `addons/web/models/models.py` (`formatted_read_group`) |
| `from odoo.osv import expression`, `expression.AND/OR` | `from odoo.fields import Domain`; `Domain.AND([...])`, `&`, `\|` | raises `ImportError` | `odoo/fields/__init__.py`, `odoo/orm/domains.py`, `addons/product/models/product_pricelist.py` |
| `group_operator='sum'` on a field | `aggregator='sum'` | warns "unknown parameter", aggregation not applied as asked | `odoo/orm/fields.py`, `addons/sale/report/sale_report.py` |
| `states={...}` on a field | Put `readonly`/`invisible` expressions in the view | warns "unknown parameter", ignored | `odoo/orm/fields.py` (`setup`) |
| `def create(self, vals)` treating `vals` as one dict | `@api.model_create_multi` and `vals_list` | raises once a list arrives: `@api.model def create` is wrapped to receive one, ORM data loading passes one, and over RPC an undecorated override has the values taken as record ids | `odoo/orm/decorators.py` (`model`, `model_create_multi`), `odoo/service/model.py` (`call_kw`) |
| `@api.returns`, `@api.multi`, `@api.one` | Remove them | raises `AttributeError` | `odoo/api/__init__.py` |
| `_check_recursion()` (True means OK) | `_has_cycle()` (True means there **is** a cycle: invert the test) | old name raises; renaming without inverting is silent | `odoo/orm/models.py`, `odoo/addons/base/models/ir_ui_view.py` (`_check_000_inheritance`) |
| `toggle_active()` | `action_archive()` / `action_unarchive()` | raises | `odoo/orm/models.py` |
| `fields_view_get` | `get_view` | an override is silently never called | `odoo/addons/base/models/ir_ui_view.py` (`get_view`) |
| `ir.config_parameter` `get_param`/`set_param` | Typed `get_str`, `get_bool`, `get_int`, `get_float`, `set_str`, `set_bool`, ... | raises `AttributeError` | `odoo/addons/base/models/ir_config_parameter.py`, `addons/sale/models/sale_order.py` |
| `self._cr`, `self._uid`, `self._context` | `self.env.cr`, `self.env.uid`, `self.env.context` | warns deprecated on models; on `request`, `_cr` is a silent alias and `_uid`/`_context` do not exist | `odoo/orm/models.py`, `odoo/http/requestlib.py` |
| `_('...')` in model code | `self.env._('...')` (the old import still exists) | works | `odoo/orm/environments.py`, `addons/product/controllers/pricelist_report.py` |
| `@route(type='json')` | `type='jsonrpc'` | warns, aliased | `odoo/http/routing_map.py`, `addons/website_sale/controllers/cart.py` |

### Security

| Old habit | 20.0 | If you do it | Proof |
|---|---|---|---|
| `ir.model.access.csv` plus `ir.rule` records | One model `ir.access`, file `ir.access.csv`: `id,name,model_id,group_id/id,operation,domain`, operation a subset of `crud` | raises on load (no such model) | `odoo/addons/base/models/ir_access.py`, `addons/product/security/ir.access.csv`, `odoo/upgrade_code/19.4-00-ir-access.py` |
| Empty group on an access row means "everyone" | A row **without** a group is a *restriction* (narrows access, grants nothing). A row with a group is a *permission*. Use `base.group_everyone` to grant to all | silent: users get no access | `odoo/addons/base/models/ir_access.py` (`_compute_kind`), `addons/website_sale/security/ir.access.csv` |
| Granting to `base.group_public` to mean "anyone" | `base.group_everyone` | lint test fails | `odoo/addons/test_lint/tests/test_security_files.py`, `odoo/addons/base/security/base_groups.xml` |
| `check_access_rights` / `check_access_rule` | `check_access(operation)` / `has_access(operation)` | raises `AttributeError` | `odoo/orm/models.py`, `addons/product/controllers/product_document.py` |
| `res.users.groups_id`; `res.groups.users`; `groups_id` on views, menus, actions | `group_ids`; `user_ids`; `group_ids` | raises invalid field | `odoo/addons/base/models/res_users.py`, `odoo/addons/base/models/res_groups.py`, `odoo/addons/base/models/ir_ui_view.py` |
| `res.groups.category_id` | `privilege_id` to a `res.groups.privilege`, which has the `category_id` | raises invalid field | `odoo/addons/base/models/res_groups_privilege.py`, `addons/sales_team/security/sales_team_security.xml` |

### Views and XML

| Old habit | 20.0 | If you do it | Proof |
|---|---|---|---|
| `attrs="{...}"`, `states="..."` | `invisible=`, `readonly=`, `required=`, `column_invisible=` Python expressions | raises on view validation | `odoo/addons/base/models/ir_ui_view.py` (`_check_xml`, `VIEW_MODIFIERS`) |
| `<tree>`, `view_mode="tree,form"`, `//tree` xpath | `<list>`, `list,form`, `//list` | `<tree>` raises; `view_mode="tree,form"` is accepted on install, so check that the action opens | `odoo/addons/base/models/ir_ui_view.py` (`type` selection), `odoo/upgrade_code/17.5-01-tree-to-list.py` |
| Kanban `<t t-name="kanban-box">` | `<t t-name="card">` (xpath on `kanban-box` finds nothing) | installs without a warning, then raises in the browser: "Missing 'card' template" | `addons/web/static/src/views/card/card_arch_parser.js`, `addons/product/views/product_views.xml` (`product_kanban_view`) |
| `<div class="oe_chatter">` with follower/message fields | `<chatter/>` | silent: no chatter | `addons/mail/static/src/chatter/web/form_compiler.js`, `addons/sale/views/sale_order_views.xml` |
| `<i class="fa fa-user"/>`, `oi-<name>` classes | `<i class="oi" data-icon="person"/>` (Material Symbols) | silent: blank icon; lint test fails | `odoo/addons/test_lint/tests/test_icons.py`, `odoo/upgrade_code/19.5-00-material-symbols-icons.py`, `addons/product/views/product_document_views.xml` |
| `t-esc` / `t-raw` in server QWeb (reports, website) | `t-out` (wrap trusted HTML in `Markup`) | silent apart from "Unknown directives" warning: **nothing is rendered** | `odoo/addons/base/models/ir_qweb.py` (`_directives_eval_order`, `_compile_static_node`) |
| `start_month`/`end_month`/`start_year`/`end_year` on date filters | `<filter name="..." date="field"/>` | raises (rejected by RNG) | `odoo/upgrade_code/20.0-00-search-date-filters.py`, `odoo/addons/base/rng/search_view.rng`, `addons/sale/views/sale_order_views.xml` |
| `context_today()` arithmetic in filter domains | Relative strings: `[('date', '>=', 'today -365d')]` | works (old form still evaluates); relative strings are preferred | `odoo/upgrade_code/18.5-00-domain-dynamic-dates.py`, `addons/account/views/account_analytic_line_views.xml` |

### JavaScript, Owl and SCSS

The bundled Owl is **3.0.0 alpha** (`addons/web/static/lib/owl/owl.js`), not Owl 2. `addons/web/static/src/owl2/` is a temporary bridge for unmigrated code; do not write new code against it.

| Old habit | 20.0 | If you do it | Proof |
|---|---|---|---|
| `static props = {...}`, `static defaultProps` | `props = useProps({ name: t.string().optional() })` | raises in the component constructor | `addons/web/static/src/owl2/owl3_compatibility_layer.js`, `addons/web/static/src/views/fields/char/char_field.js` |
| `useState({...})`, `reactive()` | `proxy({...})` or `signal(value)` | raises: not exported | `addons/web/static/lib/owl/owl.d.ts`, `addons/product/static/src/js/pricelist_report/product_pricelist_report.js` |
| `useRef("input")` + `t-ref="input"`, `.el` | `input = signal.ref()`, `t-ref="this.input"`, read `this.input()`; no `t-ref` on components | raises | `addons/web/static/src/views/fields/char/char_field.js`, `addons/web/static/lib/owl/owl.js` |
| Bare names in templates: `t-if="props.readonly"`, `t-on-click="onClick"` | `this.props.readonly`, `this.onClick` | silent for values (the name resolves to undefined); a `t-on-*` handler raises "Invalid handler expression" when the event fires | `addons/web/static/src/views/fields/char/char_field.xml`, `addons/web/static/lib/owl/owl.js` (`ctx = { this: ... }`) |
| `useEffect(fn, () => [deps])` | `useEffect(fn)` tracks the reactive values it reads; `useOnChange` for explicit dependencies | silent: the second argument is ignored | `addons/web/static/lib/owl/owl.js`, `addons/web/static/lib/owl/owl.d.ts` |
| `<t t-slot="default"/>` | `<t t-call-slot="default"/>` (`t-set-slot` is unchanged) | slot is not rendered | `addons/web/static/lib/owl/owl.js`, `addons/web/static/src/core/action_swiper/action_swiper.xml` |
| `t-model="state.x"` | `t-model` takes a signal (an expression with a `set` method); for a `proxy` property use `t-model.proxy="this.state.x"` | raises | `addons/web/static/lib/owl/owl.js`, `addons/web/static/src/owl2/owl3_compatibility_layer.js` |
| `t-esc` in Owl templates | `t-out`; in view archs (kanban/card) `t-esc` is forbidden | warns in components; raises in archs | `addons/web/static/lib/owl/owl.js`, `odoo/addons/base/models/ir_ui_view.py` |
| `publicWidget.Widget.extend` | `class X extends Interaction`, registered in `public.interactions` | raises: module absent | `addons/web/static/src/public/interaction.js`, `addons/website_sale/static/src/interactions/range_filter.js` |
| `useService("rpc")` | `import { rpc } from "@web/core/network/rpc"` | raises "Service rpc is not available" | `addons/web/static/src/core/network/rpc.js`, `addons/web/static/src/core/utils/hooks.js` |
| `/** @odoo-module **/`, `odoo.define(...)` | Plain ES modules: anything under `static/src` or `static/tests` is transpiled | header is redundant; `odoo.define` is for vendored code only | `odoo/tools/js_transpiler.py` (`is_odoo_module`) |

### Data, manifest and CLI

| Old habit | 20.0 | If you do it | Proof |
|---|---|---|---|
| Demo data installed unless `--without-demo` | No demo data by default; pass `--with-demo` | silent: empty database | `odoo/tools/config.py` |
| `ir.cron` with `numbercall`, `doall` | Omit them | raises invalid field | `odoo/addons/base/models/ir_cron.py`, `addons/sale/data/ir_cron.xml` |
| `type="base64"` with `file=` in data XML | `type="bytes"` | warns deprecated | `odoo/tools/convert.py`, `odoo/upgrade_code/19.3-00-base64-in-xml.py` |

### Tests

| Old habit | 20.0 | If you do it | Proof |
|---|---|---|---|
| Untagged tests run `at_install` | Default tags are `standard` and `post_install`; use `@tagged('at_install', '-post_install')` to change | silent: different run phase | `odoo/tests/common.py` (`__init_subclass__`, `tagged`) |
| `SavepointCase` | `TransactionCase` | raises `ImportError` | `odoo/tests/common.py` |
| QUnit, `web.qunit_suite_tests` | Hoot (`import { expect, test } from "@odoo/hoot"`), bundle `web.assets_unit_tests` | tests in the old bundle never run | `addons/product/static/tests/product_pricelist_report.test.js`, `addons/product/__manifest__.py` |

### Renamed or removed models and fields

A wrong name in Python, XML or CSV normally raises; in a `vals.get()` or a JS string it can stay silent.

| Old | 20.0 | Proof |
|---|---|---|
| `product.template.detailed_type`, `type='product'` | `type` (`consu`, `service`, `combo`) plus boolean `is_storable` for tracked stock | `addons/product/models/product_template.py`, `addons/stock/models/stock_move.py` |
| `uom.category` | `uom.uom` tree: `relative_uom_id`, `relative_factor` | `addons/uom/models/uom_uom.py` |
| `product.packaging`, `uom_po_id` | `uom_ids` on the product (packagings are units); per-packaging barcodes in `product.uom` | `addons/product/models/product_template.py`, `addons/product/models/product_uom.py` |
| `sale.order.line.product_uom`, `tax_id` | `product_uom_id`, `tax_ids` | `addons/sale/models/sale_order_line.py` |
| `purchase.order.line.product_uom`, `stock.move.product_uom` | `uom_id` | `addons/purchase/models/purchase_order_line.py`, `addons/stock/models/stock_move.py` |
| `stock.valuation.layer` | Value fields on `stock.move`; manual revaluations in `product.value` | `addons/stock_account/models/stock_move.py`, `addons/stock_account/models/product_value.py` |
| `stock.quant.package` | `stock.package` | `addons/stock/models/stock_package.py` |
| `procurement.group` | `stock.reference` (`reference_ids` on moves) | `addons/stock/models/stock_reference.py`, `addons/stock/models/stock_move.py` |
| `res.partner.mobile` | `phone` | `odoo/addons/base/models/res_partner.py` |
