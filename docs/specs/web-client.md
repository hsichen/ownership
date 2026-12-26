# Web client and theming

The back-office single-page app in `addons/web/`, with `addons/bus/` pushing live notifications to it (`BusPlugin`,
`addons/bus/static/src/services/bus_plugin.js`). Module list: [modules.md](modules.md).

## Traps first

- Owl is **3.0.0-alpha**, not Owl 2 (`var version` in `addons/web/static/lib/owl/owl.js`). Read
  `addons/web/static/lib/owl/owl.d.ts` when unsure.
- Template expressions need `this.` (`this.props.name`), because the render context holds only `this` and template
  locals (`addons/web/static/lib/owl/owl.js`; example `addons/web/static/src/views/fields/badge/badge_field.xml`).
- `static props` and `static defaultProps` throw. Use `useProps` (`addons/web/static/src/owl2/owl3_compatibility_layer.js`).
- There is no `useState`, `useRef` or `useSubEnv` import habit to copy: use `proxy`, `signal`, `signal.ref()`
  (`addons/web/static/src/views/fields/progress_bar/progress_bar_field.js`).
- Services are Owl `Plugin` classes (`addons/web/static/src/core/services.js`).
- Kanban cards use `<t t-name="card">`, and field widget keys are prefixed `card.`, not `kanban.`
  (`addons/web/static/src/views/card/card_arch_parser.js`).
- `env.debug` and `env.isSmall` throw (`makeEnv` in `addons/web/static/src/env.js`).
- Dark mode is wired but off (see Dark mode).

## Boot sequence

1. `web.webclient_bootstrap` in `addons/web/views/webclient_templates.xml` writes `odoo.__session_info__`, starts
   loading menus and calls `web.assets_web` (JS, and CSS for the light scheme) and `web.assets_web_print`.
2. `addons/web/static/src/module_loader.js` provides `odoo.define` / `odoo.loader`. A missing dependency is reported
   in the browser console, usually meaning the file is in the wrong bundle.
3. `addons/web/static/src/main.js` calls `startWebClient(WebClient)` (`addons/web/static/src/start.js`).
4. `mountComponent` (`addons/web/static/src/env.js`) builds the Owl `App` with `plugins: services`, waits for them,
   then mounts.
5. `LegacyServiceStarterPlugin` (`addons/web/static/src/core/legacy_service_starter.js`) also starts the older
   `registry.category("services")` entries (`{start, dependencies}`) into `env.services`.
6. `WebClient` (`addons/web/static/src/webclient/webclient.js`) renders `NavBar`, `ActionContainer` and
   `MainComponentsContainer`, then loads the action from the URL or the first app.

## Services and registries

- In a component, `useService("orm")`, `useService("action")`, `useService("dialog")`, `useService("notification")`
  still work (`useService` in `addons/web/static/src/core/utils/hooks.js`). Plugins use `usePlugin(ORM)`
  (`addons/web/static/src/core/orm_plugin.js`).
- New global service: `class X extends Plugin` then `services.add(X)`
  (`addons/web/static/src/core/notifications/notification_plugin.js`).
- `registry.category(name).add(key, value, { sequence, force })`; a duplicate key without `force` throws
  (`addons/web/static/src/core/registry.js`).
- Common categories: `fields`, `views`, `view_widgets`, `actions`, `formatters`, `systray`, `main_components`
  (`addons/web/static/src/views/fields/field.js`, `addons/web/static/src/views/view.js`,
  `addons/web/static/src/views/widgets/widget.js`, `addons/web/static/src/core/main_components_container.js`,
  `addons/web/static/src/webclient/actions/action_plugin.js`).

## Owl as used here

| Need | Spelling | Seen in |
|---|---|---|
| Props | `props = useProps({ ...standardFieldProps, x: t.string().optional(default) })` | `addons/web/static/src/views/fields/badge/badge_field.js` |
| Object state | `this.state = proxy({...})` | `addons/web/static/src/views/fields/priority/priority_field.js` |
| Value state | `key = signal(1)`, read `this.key()`, write `this.key.set(2)` | `addons/web/static/src/views/card/card.js` |
| Element ref | `root = signal.ref()`, `t-ref="this.root"`, read `this.root()` | `addons/web/static/src/views/fields/progress_bar/progress_bar_field.xml` |
| Effects | `useEffect(fn)` (tracks what it reads), `useOnChange(deps, cb)` | `addons/web/static/lib/owl/owl.d.ts` |
| Plugins | `usePlugin(SomePlugin)` | `addons/web/static/src/webclient/webclient.js` |
| Global events | `useBus(this.env.bus, ...)`, `useListener(window, ...)` | `addons/web/static/src/webclient/webclient.js` |
| Two-way binding | `t-model="this.aSignal"`, or `t-model.proxy="this.state.value"` | `addons/web/static/src/core/time_picker/time_picker.xml` |
| Output | `t-out` (`t-esc` is deprecated) | `addons/web/static/lib/owl/owl.js` |
| Slots | `t-call-slot`, `t-set-slot` | `addons/web/static/lib/owl/owl.js` |

The compatibility layer keeps `useLayoutEffect`, `onWillRender`, `useEnv`, `useSubEnv`, `render` (importable from
`@web/owl2/utils`) and `t-custom-portal`. It is marked temporary (`addons/web/static/src/owl2/owl3_compatibility_layer.js`,
`addons/web/static/src/owl2/utils.js`).

## Views and arch

| View | Arch parser | Renderer / compiler |
|---|---|---|
| form | `addons/web/static/src/views/form/form_arch_parser.js` | `addons/web/static/src/views/form/form_compiler.js` |
| list | `addons/web/static/src/views/list/list_arch_parser.js` | `addons/web/static/src/views/list/list_renderer.js` |
| kanban | `addons/web/static/src/views/kanban/kanban_arch_parser.js` | `addons/web/static/src/views/card/card_compiler.js` |
| search | `addons/web/static/src/search/search_arch_parser.js` | `addons/web/static/src/search/search_model.js` |

- Calendar, graph and pivot also register in `views` (`addons/web/static/src/views/calendar/calendar_view.js`,
  `addons/web/static/src/views/graph/graph_view.js`, `addons/web/static/src/views/pivot/pivot_view.js`).
- `js_class="x"` in an arch selects `registry.category("views")` entry `x`; build it by spreading a base view such as
  `listView` (`addons/web/static/src/views/view.js`,
  `addons/stock/static/src/views/list/stock_add_package_list_view.js`).
- Lists also accept `<column>` grouping several fields in one column (`addons/web/static/src/views/list/list_arch_parser.js`).
- Kanban root attributes include `highlight_color`, `default_group_by`, `quick_create`, `<progressbar field colors sum_field>`
  (`addons/web/static/src/views/kanban/kanban_arch_parser.js`). Real card arch: `product_template_kanban_view` in
  `addons/product/views/product_template_views.xml`.

## Field widgets

Lookup order for `widget="x"`: `<js_class>.x`, `<viewType>.x`, `x`; view types are `form`, `list` and `card`
(`getFieldFromRegistry` in `addons/web/static/src/views/fields/field.js`). An unknown widget only logs a warning.

| Widget | Types | Options / attributes | File |
|---|---|---|---|
| `badge` | selection, many2one, char | `color_field` (integer), `decoration-*` | `addons/web/static/src/views/fields/badge/badge_field.js` |
| `condition_grade_badge` | selection | none; brand colors for each grade | `addons/take_ownership/static/src/condition_grade_badge/condition_grade_badge.js` |
| `progressbar` | integer, float | `max_value` (field name), `title` attr, `decoration-*` | `addons/web/static/src/views/fields/progress_bar/progress_bar_field.js` |
| `percentpie` | float, integer | none | `addons/web/static/src/views/fields/percent_pie/percent_pie_field.js` |
| `percentage` | integer, float | `digits`, `no_symbol` | `addons/web/static/src/views/fields/percentage/percentage_field.js` |
| `selection` | selection, many2one | `placeholder_field` | `addons/web/static/src/views/fields/selection/selection_field.js` |
| `badges_selection` | selection | `badge_limit`, `icon_mapping`, `default_icon` | `addons/web/static/src/views/fields/badges_selection/badges_selection_field.js` |
| `priority` | selection | none (stars) | `addons/web/static/src/views/fields/priority/priority_field.js` |
| `state_selection` | selection | `hide_label` | `addons/web/static/src/views/fields/state_selection/state_selection_field.js` |
| `statusbar` | many2one, selection | `clickable`, `fold_field`, `statusbar_visible` attr | `addons/web/static/src/views/fields/statusbar/statusbar_field.js` |
| `many2many_tags` | many2many, one2many | `color_field`, `no_create`, `on_tag_click` | `addons/web/static/src/views/fields/many2many_tags/many2many_tags_field.js` |
| `boolean_toggle` | boolean | none | `addons/web/static/src/views/fields/boolean_toggle/boolean_toggle_field.js` |

Ribbon is a view widget, `<widget name="web_ribbon" title="..." bg_color="text-bg-danger"/>`
(`addons/web/static/src/views/widgets/ribbon/ribbon.js`).

### Colour and decoration

- `badge`: with `color_field`, the class is `o_badge_color_<N>` and decorations are ignored. Otherwise the first true
  `decoration-X="expr"` gives `text-bg-X`; default and `muted` give `text-bg-300`
  (`addons/web/static/src/views/fields/badge/badge_field.js`).
- Palette index N is 0 to 11, from `$o-colors-bg-subtle`, `$o-colors-text-emphasis` and `$o-colors-border`
  (`addons/web/static/src/scss/primary_variables.scss`, `addons/web/static/src/core/badge/badge.scss`).
- `progressbar`: first true decoration gives `bg-X` on the bar. `max_value` is not fetched automatically, so also put
  that field in the view (invisible is fine) or the maximum is 100
  (`addons/web/static/src/views/fields/progress_bar/progress_bar_field.js`).
- On a `<field>`, `decoration-X` gives `text-X` (`bf`, `it` give bold, italic); on `<list>` it styles the whole row
  (`getClassNameFromDecoration` in `addons/web/static/src/views/utils.js`).
- In a kanban card a field **without** `widget` renders as a plain span with no decoration; add `widget="badge"`, or
  use `t-att-class` on your own element (`compileField` in `addons/web/static/src/views/card/card_compiler.js`).

## Extending

JS patch (returns an unpatch function; `super` works) (`addons/web/static/src/core/utils/patch.js`,
example `addons/sale/static/src/js/sale_product_field/sale_product_field.js`):

```js
patch(SomeComponent.prototype, { setup() { super.setup(...arguments); } });
```

New widget: spread an existing descriptor and register a new key, as `booleanToggleField` does
(`addons/web/static/src/views/fields/boolean_toggle/boolean_toggle_field.js`).

Template inheritance, in a static XML file (`addons/web/static/src/core/templates.js`):

```xml
<t t-inherit="web.BadgeField" t-inherit-mode="extension">
    <xpath expr="//span" position="attributes"><attribute name="data-x">1</attribute></xpath>
</t>
```

- `extension` changes the parent everywhere. `primary` (the default) plus `t-name` makes a new copy
  (`odoo/addons/base/models/assetsbundle.py`).
- Positions: `inside`, `after`, `before`, `replace`, `attributes`, and `move` on inner nodes. Use `hasclass('x')`, not
  `contains(@class, ...)` (`addons/web/static/src/core/template_inheritance.js`).

## Asset bundles

Declared in `addons/web/__manifest__.py`. Addon entries are applied in dependency order, with `ir.asset` records
before (sequence below the default) or after (`_fill_asset_paths` in `odoo/addons/base/models/ir_asset.py`).
Directives: append (plain string), `prepend`, `before`, `after`, `replace`, `remove`, `include` (same file).

| Bundle | Use |
|---|---|
| `web.assets_backend` | Back-office JS, XML, SCSS. Add ordinary addon files here |
| `web.assets_web` | `web.assets_backend` plus `main.js` and `start.js`; what the page loads |
| `web.assets_web_dark` | `web.assets_web` plus `*.dark.scss` |
| `web.assets_backend_lazy` | Graph and pivot |
| `web.assets_frontend` | Website, shop, portal, login (also `_minimal`, `_lazy`) |
| `web.report_assets_common` | QWeb reports; includes the primary and secondary variables |
| `web.assets_unit_tests` | Hoot test files |
| `web.assets_tests` | Tours |

SCSS order inside `web.assets_backend` (all in `addons/web/__manifest__.py`):

1. `web._assets_helpers`: Bootstrap functions and mixins, Odoo `functions.scss` and `utils.scss`, then
   `web._assets_primary_variables` (`primary_variables.scss`, web's `*.variables.scss`, then other addons' entries),
   then `web._assets_secondary_variables` (`addons/web/static/src/scss/secondary_variables.scss`).
2. `web._assets_backend_helpers`: `addons/web/static/src/scss/bootstrap_overridden.scss` (maps `$o-*` to Bootstrap).
3. `addons/web/static/src/scss/pre_variables.scss`, then Bootstrap's variables.
4. `web._assets_bootstrap_backend`, then core, then component SCSS.

## Theming

Bootstrap and most Odoo variables are `!default`: **the first definition wins**. A variable file appended to
`web._assets_primary_variables` is too late, because `addons/web/static/src/scss/primary_variables.scss` has already
set the value and derived others (`$o-action`, link colour, button map) from it. Insert before it.

Our brand does this in `addons/take_ownership/__manifest__.py`, in the two back-office bundles:

```python
'assets': {
    'web.assets_backend': [
        ('before', 'web/static/src/scss/primary_variables.scss',
         'take_ownership/static/src/scss/brand.variables.scss'),
    ],
    'web.assets_backend_lazy': [
        ('before', 'web/static/src/scss/primary_variables.scss',
         'take_ownership/static/src/scss/brand.variables.scss'),
    ],
},
```

The same entry in `web._assets_primary_variables` would also change the shop, PDFs and the point of sale. The brand's
values are in [take-ownership.md](take-ownership.md).

Keep that file to variables only, with `!default`. It can use the functions loaded earlier (such as
`o-add-unicode-support-font` in `addons/web/static/src/scss/utils.scss`) but no `$o-*` variable defined later, so
write literal values. List it only with `before`, never also as a plain entry.

| Variable | Controls | Defined in |
|---|---|---|
| `$o-brand-primary` | `$primary`, `$o-action`, links, checks, inputs | `addons/web/static/src/scss/primary_variables.scss` |
| `$o-brand-odoo` | navbar default, mobile search header | same file |
| `$o-success`, `$o-info`, `$o-warning`, `$o-danger` | theme colours | same file |
| `$o-main-text-color`, `$o-main-headings-color`, `$o-main-link-color` | text colours | same file |
| `$o-view-background-color` | panel and view background | same file |
| `$o-webclient-background-color` | page background | `addons/web/static/src/scss/secondary_variables.scss` |
| `$o-font-family-sans-serif`, `$o-headings-font-family`, `$o-font-family-monospace` | body, headings, code | `addons/web/static/src/scss/primary_variables.scss` |
| `$o-border-radius`, `-sm`, `-lg`, `-xl` | rounding | same file |
| `$o-btns-bs-override` | per-button colours | same file |
| `$o-navbar-background`, `$o-navbar-entry-color`, `$o-navbar-entry-color--hover`, `$o-navbar-entry-bg--hover`, `$o-navbar-brand-color`, `$o-navbar-badge-bg` | navbar | `addons/web/static/src/webclient/navbar/navbar.variables.scss` |

- The file above loads before all of these, so it can set the secondary and navbar ones too.
- `$o-font-family-monospace` alone doesn't change the back office: Bootstrap's `$font-family-monospace` isn't mapped to it
  (`addons/web/static/src/scss/bootstrap_overridden.scss`), so set both.
- Text on primary buttons is hard-coded to `$o-white`. For dark text, define the whole `"primary"` entry of
  `$o-btns-bs-override` (background, border, color and their hover, active, disabled forms); the map is merged over
  the defaults key by key at the top level only (`addons/web/static/src/scss/primary_variables.scss`).
- Component rules that variables cannot express go in an ordinary SCSS file in `web.assets_backend`. The navbar also
  reads CSS custom properties such as `--NavBar-entry-color` (`addons/web/static/src/webclient/navbar/navbar.scss`).
- `web._assets_primary_variables` is shared through `web._assets_helpers`, so a change there also reaches reports and
  the frontend bundles (`addons/web/__manifest__.py`). A change in `web.assets_backend` doesn't.
- The frontend does **not** take `$primary` or body font from these: see
  `addons/web/static/src/scss/bootstrap_overridden_frontend.scss`, and website's palette-based
  `addons/website/static/src/scss/bootstrap_overridden.scss`.
- Not driven by SCSS: browser `theme-color` (`addons/web/views/webclient_templates.xml`), PWA manifest colours
  (`addons/web/controllers/webmanifest.py`), chart palettes (`addons/web/static/src/core/colors/colors.js`).

### Local fonts

Odoo declares fonts with plain `@font-face` (`addons/web/static/fonts/fonts.scss`,
`addons/web/static/src/libs/materialsymbols/material_symbols_outlined.css`). For ours: put `.woff2` files in
`addons/<our_addon>/static/fonts/`, write `@font-face` rules with `src: url('/<our_addon>/static/fonts/<file>.woff2')`
in an SCSS file added to `web.assets_backend` (and `web.assets_frontend`, `web.report_assets_common` if needed), and
name the family in the font variables above. The default stack is system fonts (`$o-system-fonts`).

### Dark mode

- The bundle and template switch exist, but `color_scheme()` on `ir.http` returns `"light"`
  (`addons/web/models/ir_http.py`, `addons/web/views/webclient_templates.xml`). No toggle was found in Community.
- `web.assets_web_dark` adds only component `*.dark.scss` files; web defines no dark brand palette, and Bootstrap's
  own dark mode is disabled (`$enable-dark-mode` in `addons/web/static/src/scss/bootstrap_overridden.scss`).
- Enabling it means overriding `color_scheme` and supplying dark values in `web.assets_web_dark`.
- A `static/src/**/*` glob in your addon also picks up `*.dark.scss` into light mode; `remove` them there, as web does
  (`addons/web/__manifest__.py`).

## Tests

- JS unit tests use Hoot (`addons/web/static/lib/hoot/`). Files are `static/tests/**/*.test.js`, listed in your
  manifest under `web.assets_unit_tests` (`addons/web/__manifest__.py`).
- Helpers: `mountView`, `defineModels`, `models`, `fields`, `onRpc` from `@web/../tests/web_test_helpers`
  (`addons/web/static/tests/web_test_helpers.js`, example
  `addons/web/static/tests/views/fields/badge_field.test.js`). The server is mocked.
- Run through Odoo: `WebSuite` (desktop) and `MobileWebSuite` in `addons/web/tests/test_js.py`, tag `hoot`,
  post-install. `--test-tags /<our_addon>:WebSuite` runs only that addon's files (module selection in
  `odoo/tests/tag_selector.py`).
- Or open `/web/tests` while logged in (`unit_tests_suite` in `addons/web/controllers/webclient.py`).
- Browser tests are **skipped, not failed**, without Chrome or `websocket-client` (`odoo/tests/common.py`).
- Do not leave `test.only` or `test.debug`; a suite check fails on them (`addons/web/tests/test_js.py`).
- Tours register in `web_tour.tours` (`addons/sale/static/src/js/tours/sale.js`); test tour files go in
  `web.assets_tests`.
