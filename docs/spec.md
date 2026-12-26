# How this repo is built

Odoo 20.0 Community, plus one addon of our own, `addons/take_ownership/`, for the Take Ownership shop
([specs/take-ownership.md](specs/take-ownership.md)).

The map for agents changing this repo. Version and floors (Python 3.12, PostgreSQL 16) are in `odoo/release.py`. Area detail lives in
[docs/specs/](#index). This is not older Odoo: check source before relying on memory.

## Repository layout

| Path | Holds |
|---|---|
| `odoo-bin` | Command line entry point; subcommands are in `odoo/cli/` |
| `odoo/orm/` | The ORM. `odoo/models/__init__.py`, `odoo/fields/__init__.py`, `odoo/api/__init__.py` only re-export it |
| `odoo/http/` | WSGI layer, routing, dispatchers, sessions (`odoo/http/router.py`) |
| `odoo/modules/` | Manifest parsing, dependency graph, loading, migrations (`odoo/modules/loading.py`) |
| `odoo/tools/` | Config, XML/CSV data import (`odoo/tools/convert.py`), SQL wrapper, view inheritance |
| `odoo/tests/` | Test framework (`odoo/tests/common.py`) |
| `odoo/addons/` | `base` (`odoo/addons/base/`) and the `test_*` modules |
| `addons/` | All other modules; `web` is at `addons/web/` |
| `addons/take_ownership/` | Our addon: grades, battery health, the back-office brand, sample devices. Other new code goes in `addons/<our_addon>/...` |

Import from `odoo.api`, `odoo.fields`, `odoo.models`, not from `odoo.orm` (`odoo/orm/__init__.py`). There is no osv package: domain handling is
`odoo/orm/domains.py`.

## Modules

A module is a directory with `__manifest__.py`, a Python dict literal (`odoo/modules/module.py`, `Manifest`).

### Manifest keys

Defaults are in `_DEFAULT_MANIFEST` and validation in `_load_manifest`, both in `odoo/modules/module.py`.

- Identity: `name`, `author`, `license` (the last two warn when missing), `summary`, `description`, `category`, `version`, `sequence`, `application`,
  `installable` (`odoo/modules/module.py`).
- `version` is normalised to `20.0.x.y[.z]`; an explicit other series makes the module not installable (`odoo/modules/module.py`, `adapt_version`,
  `check_version`).
- `depends` defaults to `['base']`. `auto_install` is `True` (all depends) or a subset list of `depends` (`odoo/modules/module.py`).
- Content: `data`, `demo`, `assets`, `external_dependencies` (`python`, `bin`) (`odoo/modules/module.py`).
- Hooks: `pre_init_hook`, `post_init_hook`, `uninstall_hook`, `post_load` name functions in the module's `__init__.py` (`odoo/modules/loading.py`,
  `odoo/modules/module.py`). A real example: `post_init` in `odoo/addons/base/__manifest__.py`.

### Dependency graph, loading, install and upgrade

- Order is `(phase, depth, name)`; depth is the longest path to `base`; `base` loads first (`odoo/modules/module_graph.py`, `ModuleGraph`).
- `load_modules` marks modules with `button_install` / `button_upgrade`, then `load_module_graph` handles each (`odoo/modules/loading.py`).
- Per module on install: `pre_init_hook`, register models, create schema, `data`, `demo`, `post` migrations, translations, `post_init_hook`, commit
  (`odoo/modules/loading.py`, `load_module_graph`).
- On upgrade: `pre` migration scripts, schema, `data`, `post` migrations, view validation; `end` scripts run after all modules. Scripts define
  `migrate(cr, version)` in `migrations/<version>/` (`odoo/modules/migration.py`, `MigrationManager`).
- A Python or XML change to an installed module needs an upgrade (`-u`) or the `module upgrade` subcommand; `--reinit` is also available
  (`odoo/tools/config.py`, `odoo/cli/module.py`).

### Data files and noupdate

- Files load in manifest `data` order, so define an XML id before referencing it, for example groups before the `ir.access.csv` that names them
  (`odoo/modules/loading.py`, `load_data`).
- Accepted: `.xml`, `.csv`, `.sql`; a CSV file's name is the model (`ir.access.csv`) (`odoo/tools/convert.py`, `convert_file`, `convert_csv_import`).
- XML tags: `record`, `menuitem`, `template`, `asset`, `delete`, `function` (`odoo/tools/convert.py`, `xml_import`).
- `<odoo noupdate="1">` records are not overwritten on upgrade; if deleted they are recreated unless `forcecreate="0"` (`odoo/tools/convert.py`,
  `_tag_record`).
- Records of an upgraded module that vanished from its data are deleted unless noupdate (`odoo/addons/base/models/ir_model.py`, `_process_end`).
- Writing another module's record uses its full id `module.name`; a missing one raises (`odoo/tools/convert.py`, `_tag_record`). Example that disables
  access records: `addons/website_sale/security/ir_access.xml`.

### Demo data

- Demo is off unless `--with-demo` (`odoo/tools/config.py`), and loads with `noupdate` (`odoo/modules/loading.py`, `load_data`).
- The flag is needed for each install, even on a database that already has demo data. `-u` reloads demo only for a module that was
  installed with it (`odoo/modules/loading.py`, `load_module_graph`). Our sample devices are demo data
  (`addons/take_ownership/demo/product_demo.xml`).
- A module gets demo only if all its dependencies have it; a demo failure is logged and the module installs without it
  (`odoo/modules/module_graph.py`, `demo_installable`; `odoo/modules/loading.py`, `load_demo`).

## The ORM

| Concern | File |
|---|---|
| `BaseModel`, `Model`, `AbstractModel`, CRUD, access checks | `odoo/orm/models.py` |
| `TransientModel` / `CachedModel` (stable cached fields) | `odoo/orm/models_transient.py`, `odoo/orm/models_cached.py` |
| `Registry` (one per database) | `odoo/orm/registry.py` |
| Building registry classes from definitions, inheritance | `odoo/orm/model_classes.py` |
| `Environment`, `Transaction`, record cache | `odoo/orm/environments.py` |
| `Field` base; subclasses in `fields_*.py` | `odoo/orm/fields.py` |
| `@api` decorators | `odoo/orm/decorators.py` |
| Domains; x2many `Command` | `odoo/orm/domains.py`, `odoo/orm/commands.py` |
| Table constraints and indexes | `odoo/orm/table_objects.py` |

### Environment and recordsets

- `self.env` carries cursor, user, context and superuser flag; `env['model']`, `env.ref(xmlid)`, `env.company`, `env.companies`, `env._(...)`
  (`odoo/orm/environments.py`).
- A record is a recordset of length one. Use `ensure_one`, `browse`, `filtered`, `mapped`, `sorted`, `grouped`, `filtered_domain`; change the
  environment with `sudo`, `with_user`, `with_company`, `with_context` (`odoo/orm/models.py`).

### Fields

- Types: `Id`, `Json`, `Boolean`, `Integer`, `Float`, `Monetary`, `Char`, `Text`, `Html`, `Selection`, `Date`, `Datetime`, `Many2one`, `One2many`,
  `Many2many`, `Many2oneReference`, `Reference`, `Properties`, `PropertiesDefinition`, `Binary`, `Image` (`odoo/fields/__init__.py`).
- Useful parameters: `compute`, `store`, `precompute`, `recursive`, `inverse`, `search`, `related`, `compute_sql` (needs explicit `compute_sudo`),
  `company_dependent`, `groups`, `index`, `aggregator` (`odoo/orm/fields.py`).
- `@api.depends` accepts dotted paths; `@api.depends_context` for context-dependent computes; `@api.onchange` is form-only behaviour
  (`odoo/orm/decorators.py`).

### Constraints and indexes

- `@api.constrains` takes simple field names only and runs only when one is in `create`/`write` (`odoo/orm/decorators.py`).
- SQL objects are class attributes starting with `_`: `models.Constraint`, `models.Index`, `models.UniqueIndex` (`odoo/orm/table_objects.py`; example
  `_combination_unique` in `addons/product/models/product_product.py`).
- `_sql_constraints` is no longer supported, only warned about (`odoo/orm/model_classes.py`).
- To block deletion use `@api.ondelete(at_uninstall=False)`, not an `unlink` override (`odoo/orm/decorators.py`).

### Three kinds of inheritance

| Kind | Declaration | Effect |
|---|---|---|
| Extension | `_inherit = 'x'` (no `_name`) | Adds fields/methods to `x` in place |
| Prototype (classical) | `_name = 'y'`, `_inherit = 'x'` or a list | New model copying `x`; a list is also how mixins are added |
| Delegation | `_inherits = {'x': 'x_id'}` | Child has its own table and a required link; parent fields show through |

- A string `_inherit` without `_name` sets `_name` to it (`odoo/orm/models.py`, `MetaModel`).
- `product.product` delegates to `product.template` and mixes in `mail.thread` (`addons/product/models/product_product.py`). A field added to the
  template is readable on variants.
- Delegation parents also restrict access (`_check_inherits_access`) (`odoo/orm/models.py`, `_access_domain`).

### CRUD, domains, cache, SQL

- `create` receives a list; decorate overrides with `@api.model_create_multi` (`odoo/orm/decorators.py`). Also `write`, `unlink`, `read`, `search`,
  `search_fetch`, `search_count`, `_read_group`, `read_group` (`odoo/orm/models.py`). The web client uses `formatted_read_group`
  (`addons/web/models/models.py`).
- Display name: override `_compute_display_name`; search by name via `_rec_names_search` / `_search_display_name`. There is no `name_get`
  (`odoo/orm/models.py`).
- x2many writes use `Command.create`, `update`, `delete`, `unlink`, `link`, `clear`, `set` (`odoo/orm/commands.py`).
- Domains are lists or `Domain` objects; combine with `Domain.AND`, `Domain.OR`, `&`, `|`, `~`. Operators include `any`, `not any`, `=like`
  (`odoo/orm/domains.py`).
- Writes are deferred: `flush_model` / `env.flush_all` before raw SQL, `invalidate_model` after raw writes (`odoo/orm/models.py`,
  `odoo/orm/environments.py`).
- Raw SQL: compose with `SQL` and `SQL.identifier` (`odoo/tools/sql.py`), run with `env.execute_query` or `execute_query_dict`, which flush the fields
  listed in the query's metadata (`odoo/orm/environments.py`).
- Cached methods use `@api.ormcache` with a named cache (`odoo/orm/cache.py`).

## Views and inheritance

- Views are `ir.ui.view` records. Types: `list`, `form`, `graph`, `pivot`, `calendar`, `kanban`, `search`, `card`, `qweb`. There is no `tree` type
  (`odoo/addons/base/models/ir_ui_view.py`).
- Modifiers are Python expressions: `invisible="..."`, `column_invisible="..."` in lists. `attrs` and `states` are rejected
  (`odoo/addons/base/models/ir_ui_view.py`, `_check_xml`).
- Kanban cards are a `t-name="card"` template (`addons/product/views/product_views.xml`), or a separate `card` view referenced by `card_id`
  (`addons/maintenance/views/maintenance_views.xml`).

### Extension specs

- `<xpath expr="..." position="...">`, or a shorthand element: `<field name="x" position="after">` matches by name; other tags match on all their
  attributes. Only the first match is used (`odoo/tools/template_inheritance.py`, `locate_node`).
- Positions: `inside` (default), `before`, `after`, `replace` (`mode="outer"` or `"inner"`, `$0` keeps the original), `attributes`
  (`add`/`remove`/`separator`), `move` for a child spec (`odoo/tools/template_inheritance.py`, `apply_inheritance_specs`).
- Python-expression attributes such as `invisible` need `separator="and"` or `"or"` with `add`/`remove` (`odoo/tools/template_inheritance.py`).

### Primary vs extension, combination, validation

- Setting `inherit_id` gives `mode='extension'` by default: it changes the parent for everyone. `mode='primary'` makes a separate view built from the
  parent's combined arch (`odoo/addons/base/models/ir_ui_view.py`, field `mode`).
- Order among extensions follows `priority` (default 16); `active` toggles an extension (`odoo/addons/base/models/ir_ui_view.py`).
- Server entry points: `get_views`, `get_view`, `_get_view`, `_get_view_cache_key` (override the last two together when an arch depends on extra
  state) (`odoo/addons/base/models/ir_ui_view.py`).
- Saving a view resolves inheritance, checks fields and schema, and re-checks sibling primary views, so a bad xpath fails the install
  (`odoo/addons/base/models/ir_ui_view.py`, `_check_xml`; schemas in `odoo/addons/base/rng/`).

## Assets

Bundles are declared under the manifest's `assets` key; the core ones are in `addons/web/__manifest__.py`.

| Bundle | Use |
|---|---|
| `web.assets_backend`, `web.assets_backend_lazy` | Back office |
| `web.assets_web`, `web.assets_web_dark` | What the web client loads, light and dark |
| `web.assets_frontend`, `web.assets_frontend_lazy` | Website and portal pages |
| `web._assets_primary_variables`, `web._assets_secondary_variables` | SCSS variables (theming) |
| `web.report_assets_common` | PDF reports |
| `web.assets_tests` | Tours |
| `web.assets_unit_tests` | Hoot tests |

- Directives: a plain path appends; tuples `prepend`, `include` (another bundle), `remove`, and `before`, `after`, `replace` (with a target). Globs
  are allowed (`odoo/addons/base/models/ir_asset.py`).
- Manifests apply in module dependency order. `ir.asset` records with sequence below 16 apply before them, others after
  (`odoo/addons/base/models/ir_asset.py`, `_fill_asset_paths`).
- SCSS is compiled server side into bundle attachments, with `rtlcss` for right-to-left (`odoo/addons/base/models/assetsbundle.py`).
- Override a variable defined with `!default` by placing your file earlier with `prepend` or `before`; details in
  [specs/web-client.md](specs/web-client.md) (`addons/web/__manifest__.py`). Our brand does this in the back-office bundles only
  (`addons/take_ownership/__manifest__.py`).
- `*.dark.scss` files are removed from light bundles (`addons/web/__manifest__.py`).

## Security

**20.0 replaced `ir.model.access.csv` and `ir.rule` with one model, `ir.access`** (`odoo/addons/base/models/ir_access.py`). Modules ship
`addons/<our_addon>/security/ir.access.csv` (for example `addons/sale/security/ir.access.csv`).

```
id,name,model_id,group_id/id,operation,domain
```

- `operation` is a subset of the letters `crud` in that order (`r`, `ru`, `cru`, `crud`); `u` is write, `d` is unlink
  (`odoo/addons/base/models/ir_access.py`, `CRUD_SELECTION`).
- With a group: a **permission**. Without a group: a **restriction**. Result for a user is `OR(permissions of their groups) AND AND(restrictions)`;
  with no permission, access is denied (`odoo/orm/models.py`, `_access_domain`).
- Domains can use `user`, `company_id`, `company_ids`, `time` (`odoo/addons/base/models/ir_access.py`, `_eval_context`), and the `access` operator, as
  in `[('move_id', 'access', 'read')]` (`addons/sale/security/ir.access.csv`).
- Multi-company rules are restrictions, such as `product_comp_rule` (`addons/product/security/ir.access.csv`).
- To relax or tighten another module's entry, override the record by full id from your XML, for example `active` set to False
  (`addons/website_sale/security/ir_access.xml`).
- Check with `check_access(op)`, `has_access(op)`, `_filtered_access(op)`; `_check_access` is deprecated in favour of `_access_domain`
  (`odoo/orm/models.py`).

### Groups

- `res.groups` with `implied_ids`; the UI scope is `privilege_id` to `res.groups.privilege` (`odoo/addons/base/models/res_groups.py`; example
  `addons/product/security/product_security.xml`).
- User fields are `group_ids` (explicit) and `all_group_ids` (with implied); test with `env.user.has_group('module.xmlid')`
  (`odoo/addons/base/models/res_users.py`).
- Core groups: `base.group_user`, `base.group_system`, `base.group_portal`, `base.group_public`, `base.group_everyone`
  (`odoo/addons/base/security/base_groups.xml`). The lint requires `group_everyone` in `ir.access.csv` where you would grant `group_public`
  (`odoo/addons/test_lint/tests/test_security_files.py`).

### Fields, sudo, public methods

- Field `groups=` hides a field from other users; `NO_ACCESS` blocks it for all but superuser (`odoo/orm/models.py`, `_has_field_access`).
- `sudo()` skips access checks but keeps the user id (`odoo/orm/models.py`, `has_access`, `sudo`). Keep it narrow and never pass caller-chosen models,
  fields or domains into it.
- Every method not starting with `_` and not decorated `@api.private` is callable over RPC by any logged-in user (portal included), with no model
  access check beforehand, so check access inside it (`odoo/orm/models.py`, `get_public_method`; `odoo/service/model.py`, `call_kw`;
  `addons/web/controllers/dataset.py`, `auth="user"`).

## HTTP and controllers

- Subclass `odoo.http.Controller` and decorate with `@http.route`; re-decorate overrides (arguments may be omitted) (`odoo/http/routing_map.py`,
  `route`).
- `type`: `http` (default), `jsonrpc` (`json` is a deprecated alias), `json2` (`odoo/http/routing_map.py`, `odoo/http/dispatcher.py`).
- `auth`: `user`, `public`, `none`, `bearer` (needs `bearer_scope`). CSRF is on for `http`, off for `jsonrpc`. `readonly=True` uses a read-only cursor
  when available (`odoo/http/routing_map.py`).
- `request.env` is the entry to the ORM; auth methods are `_auth_method_*` on `ir.http` (`odoo/addons/base/models/ir_http.py`).
- The web client calls models through `/web/dataset/call_kw` (`addons/web/controllers/dataset.py`); external API routes are in
  `addons/rpc/controllers/json2.py` and `addons/rpc/controllers/xmlrpc.py`.
- Mark read-only public model methods `@api.readonly` (`odoo/orm/decorators.py`).

## Tests

- Python tests live in `addons/<our_addon>/tests/`, files named `test_*.py`, imported from its `__init__.py` (`odoo/tests/loader.py`).
- Base classes: `TransactionCase` (rolled back), `HttpCase` (real HTTP and headless Chrome) (`odoo/tests/common.py`). `Form` emulates form views
  (`odoo/tests/form.py`).
- Default tags are `standard` and **`post_install`**; use `@tagged('at_install', '-post_install')` to run during module loading
  (`odoo/tests/common.py`, `BaseCase.__init_subclass__`, `tagged`).
- `--test-tags` spec: `[-][tag][/module][:class][.method]` (not a path); it enables tests and stops after init (`odoo/tools/config.py`). `at_install`
  runs per module while loading, `post_install` after (`odoo/modules/loading.py`, `odoo/service/server.py`).
- Helpers: `new_test_user`, `users`, `warmup`, `freeze_time`, `assertQueryCount`, `url_open`, `authenticate`, `make_jsonrpc_request`
  (`odoo/tests/common.py`).
- Tours: steps in `registry.category("web_tour.tours")` JS (`addons/website_sale/static/tests/tours/`), shipped in `web.assets_tests`, started by
  `HttpCase.start_tour` (`odoo/tests/common.py`).
- Hoot (JS unit tests): files under `addons/<our_addon>/static/tests/` in `web.assets_unit_tests`, run in the browser at `/web/tests`
  (`addons/web/controllers/webclient.py`) or from Python by `WebSuite`, tag `hoot` (`addons/web/tests/test_js.py`).
- Lint-style checks are tests too (`odoo/addons/test_lint/tests/`).

## Web client overview

- A single-page app in Owl **3.0 alpha**, not Owl 2 (`addons/web/static/lib/owl/owl.js`). Some Owl 2 APIs come from a compatibility layer
  (`addons/web/static/src/owl2/`).
- Modules are ES modules loaded by `addons/web/static/src/module_loader.js`, imported as `@web/...`.
- Extension is by registries: `registry.category("views")`, `"fields"`, `"services"` and others (`addons/web/static/src/core/registry.js`;
  `addons/web/static/src/views/form/form_view.js`, `addons/web/static/src/views/fields/boolean/boolean_field.js`).
- `orm` and `action` are now Owl plugins (`ORM`, `ActionPlugin`) with service wrappers still registered (`addons/web/static/src/core/orm_plugin.js`,
  `addons/web/static/src/webclient/actions/action_plugin.js`).
- Views are in `addons/web/static/src/views/`, the shell in `addons/web/static/src/webclient/`.
- Website pages do not run the web client; they use `Interaction` classes (`addons/web/static/src/public/interaction.js`).

## Index

- [specs/take-ownership.md](specs/take-ownership.md): our addon, with grades, battery health, the brand and sample devices.
- [specs/modules.md](specs/modules.md): every module and what it does.
- [specs/products.md](specs/products.md): products, variants, attributes.
- [specs/sales.md](specs/sales.md): quotations and sales orders.
- [specs/invoicing.md](specs/invoicing.md): invoices and payments.
- [specs/inventory.md](specs/inventory.md): stock, moves, warehouses.
- [specs/web-shop.md](specs/web-shop.md): the website shop.
- [specs/web-client.md](specs/web-client.md): web client, assets and theming.
