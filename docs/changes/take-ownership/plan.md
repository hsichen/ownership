# Take Ownership Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (or superpowers:subagent-driven-development if chosen) to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One new addon that adds condition grades and battery health to products, shows them in the back office and the shop, brands the back office, and ships ten sample devices.

**Architecture:** Two plain fields on `product.template`, which variants inherit, and a flag on `product.category` that says which categories have batteries. A small badge widget supplies the grade colors. The brand is SCSS variables loaded before Odoo's own, in the back-office bundles only. Sample devices are demo data.

**Tech Stack:** Odoo 20.0 Community, Python 3.12, Owl 3 alpha, SCSS, Hoot.

**Spec:** [intent.md](intent.md) for what and why, and [docs/specs/take-ownership.md](../../specs/take-ownership.md) for the finished behavior

## Global constraints

- All code goes in `addons/take_ownership/`. No file that Odoo ships changes.
- Follow `AGENTS.md`, the `odoo-guidelines` and `odoo-web-guidelines` skills, and the `brand` skill. Reuse the parent's XML id on inheriting views, and anchor on names.
- `depends`: `product`, `sale`, `delivery`, `website_sale`. License `LGPL-3`, `application` false.
- Grades are stored as `a`, `b`, `c`, `parts` and labelled `A (like new)`, `B (light wear)`, `C (visible wear)`, `Parts (for repair)`.
- Light mode only. The shop's theme, PDFs and point of sale must look the same as before. Orders and invoices get the back-office brand like every other screen, but no grades.
- No commits unless the user asks.

## Decisions

| Question | Decision | Why |
|---|---|---|
| Where the data lives | Fields on `product.template` | One grade per product was agreed. Product attributes would create variants. Serial numbers are out of scope. |
| Which products show battery health | A `tracks_battery_health` checkbox on the product category, off by default | Accessories never show an empty bar, and staff can turn it on for a new category without code. |
| No battery reading | Stored as 0. The list and the shop show nothing. The form shows an editable bar at 0%. | Odoo integers have no blank value in the web client. |
| Grade colors | A Sea Green, B Marigold and C Coral with Midnight text. Parts Cerulean with white text. | This is the brand's order for four items. |
| Badge | Our own widget, extending Odoo's `badge` | Odoo's has no Coral, and its numbered palette is pastel. |
| Where the brand loads | `before` Odoo's `primary_variables.scss`, inside `web.assets_backend` and `web.assets_backend_lazy` | The shared `web._assets_primary_variables` bundle also feeds the shop, PDFs and the point of sale. |
| Small green text and links | `#047857` | Sea Green is too light for small text. This is 5.5:1 on white and 4.9:1 on the page background. |

## Review focus

1. **A plain `-i take_ownership` installs without the sample devices.** Demo data loads only with `--with-demo`, even on a database that already has demo data. Task 5 and Task 6 use the flag and check for the devices.
2. **A graded product switched to a service** should lose its grade. Tested in Task 1.
3. **Battery health above 100 or below 0**, from an import, should be refused. Tested in Task 1.
4. **A visitor who isn't signed in** should see the grade and battery health without an access error. Tested in Task 3.
5. **A product with no grade or no battery reading** should show no badge or battery line, in the back office and the shop. Tested in Tasks 2 and 3.

## Files

All paths are under `addons/take_ownership/`.

| File | Holds |
|---|---|
| `__manifest__.py`, `__init__.py`, `models/__init__.py` | Manifest, assets, imports |
| `models/product_category.py`, `models/product_template.py` | Fields and rules |
| `views/product_category_views.xml`, `views/product_views.xml` | Back-office views |
| `views/product_page_templates.xml` | Shop product page |
| `static/src/condition_grade_badge/` | `condition_grade_badge.js`, and `condition_grade_badge.scss` (shared with the shop) |
| `static/src/scss/` | `brand.variables.scss`, `fonts.scss`, `backend.scss` |
| `static/fonts/` | Instrument Sans and JetBrains Mono as `.woff2`, each with its OFL license |
| `static/img/devices/` | The ten photos and `CREDITS.md` |
| `demo/product_demo.xml` | Categories, devices, archiving |
| `tests/`, `static/tests/` | Python and Hoot tests |

No new model means no `security/` folder.

## Test commands

Create the test database once, after Task 1 has an installable addon:

```
uv run python odoo-bin -c odoo.conf -d ownership_test -p 8070 -i website_sale,take_ownership --with-demo --stop-after-init
```

- **PY**: `uv run --with websocket-client python odoo-bin -c odoo.conf -d ownership_test -p 8070 -u take_ownership --test-tags /take_ownership`
- **JS**: `uv run --with websocket-client python odoo-bin -c odoo.conf -d ownership_test -p 8070 --test-tags '/take_ownership:WebSuite'`. Don't add `-u take_ownership`: with it, only that addon's own test files load, and `WebSuite` is in `web`, so no tests run.

A pass means `0 failed, 0 error(s) of N tests` with the expected N, no `skipped`, and no new `WARNING` or `ERROR` lines.

---

### Task 1: Grades and battery health on products

**Produces:** `product.category.tracks_battery_health` (Boolean). On `product.template`: `condition_grade` (Selection), `battery_health` (Integer) and `tracks_battery_health` (Boolean, related to `categ_id.tracks_battery_health`).

- [x] **Step 1: Write failing tests** in `tests/test_product_condition.py`, on `BaseCommon`. In `setUpClass`, create a category with battery tracking on and a goods product in it.
  - `test_goods_need_a_grade_on_the_form`: saving `Form(self.env['product.template'])` with only a name raises `AssertionError`. With `condition_grade = 'b'` it saves.
  - `test_service_needs_no_grade`: a form with `type = 'service'` saves, and `condition_grade` is `False`.
  - `test_goods_can_be_created_ungraded`: `create({'name': 'Imported', 'type': 'consu'})` works, and the grade is `False`.
  - `test_switching_to_service_clears_grade`: write `condition_grade` `'a'`, then `type` `'service'`. The grade is `False`.
  - `test_battery_health_range`: 0 and 100 are accepted. -1 and 101 each raise `psycopg2.errors.CheckViolation`, under `mute_logger('odoo.sql_db')`.
  - `test_variant_reads_template_values`: `product_variant_id.condition_grade` equals the template's.
  - `test_group_by_grade`: `_read_group([('id', 'in', ids)], ['condition_grade'], ['__count'])` counts one product per grade.
- [x] **Step 2: Implement the models.**
  - `condition_grade` is a stored, editable compute on `type`. It clears for anything but `consu` and otherwise keeps its value. No default, and no `required` on the field, so imports still work.
  - `_battery_health_range = models.Constraint('CHECK (battery_health BETWEEN 0 AND 100)', ...)`, with the message "Battery health must be between 0 and 100."
- [x] **Step 3: Add the form and search views.**
  - `product.product_category_form_view`: the checkbox in `group[@name='first']`, labelled "Tracks battery health".
  - `product.product_template_form_view`, which covers the template and variant forms. After `type`: the grade with `required="type == 'consu'"` and `invisible="type != 'consu'"`, then `battery_health` with `widget="progressbar"`, shown when `type == 'consu' and tracks_battery_health`.
  - `product.product_template_search_view`, which also reaches the variant search. Filters `grade_a`, `grade_b`, `grade_c` and `grade_parts` in one block, and a group-by named `group_by_condition_grade`.
- [x] **Step 4: Create the test database and run PY.** Expected: 7 tests pass.

### Task 2: Badge and bar in forms, lists and kanban cards

**Produces:** field widget `condition_grade_badge`, and CSS classes `o_take_ownership_grade` and `o_take_ownership_grade_<value>`.

- [x] **Step 1: Write failing Hoot tests** in `static/tests/condition_grade_badge.test.js`, using `mountView` and a mocked model:
  - A list with grades `a`, `b`, `c`, `parts` and `false` shows four badges, each with its own class and label. The fifth row has none.
  - A kanban card shows the badge.
- [x] **Step 2: Implement `ConditionGradeBadge extends BadgeField`**, overriding `badgeClass` to return the two classes. Register it by spreading `badgeField`, with `supportedTypes: ["selection"]`. Put the literal brand colors in the SCSS file.
- [x] **Step 3: Add the views.**
  - Form: the badge in `div[@name='options']`, hidden when there's no grade. The editable field from Task 1 stays.
  - `product.product_template_tree_view` and `product.product_product_tree_view`: grade badge and `battery_health` progress bar after `name`, both `optional="show"`. The bar is read-only and hidden when it's 0 or its category doesn't track batteries. Add `tracks_battery_health` with `column_invisible="True"`.
  - `product.product_template_kanban_view` and `product.product_kanban_view`: the badge at the end of `//t[@t-name='card']/main`. Don't anchor on `div[@name='on_hand_qty_kanban']`, which `stock` replaces.
- [x] **Step 4: Run JS, then PY.** Expected: both pass, with no skipped browser tests.

### Task 3: Grade and battery health on the shop's product page

- [x] **Step 1: Write failing tests** in `tests/test_product_page.py`, on `HttpCase` with no login and published products:
  - A graded phone at 87% returns 200 and contains `o_take_ownership_grade_b`, `B (light wear)`, `Battery health` and `87%`.
  - A graded accessory shows the grade and no `Battery health`.
  - An ungraded product returns 200 with neither.
- [x] **Step 2: Implement.** Inherit `website_sale.product_title` and add one block straight after its `h1`. That template renders whether or not the product can be bought. Battery health is text, not a bar.
- [x] **Step 3: Add** the badge SCSS to `web.assets_frontend`. Nothing else goes in that bundle.
- [x] **Step 4: Run PY.** Expected: 10 tests pass.

### Task 4: Back-office brand

- [x] **Step 1: Write a failing test** in `tests/test_brand_assets.py` using `ir.asset._get_asset_paths`. `brand.variables.scss` comes before `web/static/src/scss/primary_variables.scss` in `web.assets_backend` and `web.assets_backend_lazy`, and is absent from `web.assets_frontend` and `web.report_assets_common`.
- [x] **Step 2: Add the fonts.** Download the upright variable TTFs and `OFL.txt` for `instrumentsans` and `jetbrainsmono` from the `google/fonts` repository. Convert them with `uvx --from 'fonttools[woff]' fonttools ttLib.woff2 compress`. Instrument Serif is left out: the back office has no tagline or quote.
- [x] **Step 3: Write `brand.variables.scss`**, all `!default` and with literal values:
  - `$o-brand-primary` and `$o-success` `#06D6A0`, `$o-warning` `#FFC145`, `$o-info` `#118AB2`, `$o-danger` `#EF476F`
  - `$o-brand-odoo` and `$o-navbar-background` `#073B4C`, navbar entries `#CDD8DB`, white on hover
  - Main text and headings `#073B4C`, `$o-main-link-color` and `$o-action` `#047857`
  - `$o-webclient-background-color` `#F0F4F5`, `$o-view-background-color` `#FFFFFF`
  - The full `"primary"` entry of `$o-btns-bs-override`, with Midnight text in every state
  - Darkened `$o-theme-text-colors` for success and warning, at least 4.5:1 on white
  - Instrument Sans for body and headings, JetBrains Mono for monospace
- [x] **Step 4: Write `backend.scss`** for what variables can't do: rounded form sheets with no outline, and JetBrains Mono for number cells in lists and the battery figure.
- [x] **Step 5: Run PY** (11 tests pass), then look in the browser on port 8070: apps menu, product kanban, list and form, a quotation, settings, and a graph view. Check primary buttons, links, badges, selected rows and focus. Compare `/shop` and a quotation PDF with a database that doesn't have the addon. They should match. (Done by comparing the built stylesheets, because wkhtmltopdf isn't installed here: the PDF ones are identical, and the shop's differs only by the badge rules.)

### Task 5: Sample devices

- [x] **Step 1: Write a failing test** in `tests/test_sample_data.py`. It skips only when the module's `demo` flag is off.
  - All ten devices are active and published, with a photo, a grade, a price, and an internal and a shop category.
  - The eight laptops, phones and tablets have battery health above 0. The two accessories have 0.
  - No active product comes from the demo data of `product`, `sale`, `delivery` or `website_sale`.
  - Standard delivery and Donation are active.
- [x] **Step 2: Copy** the photos and `CREDITS.md` from `docs/photos/` to `static/img/devices/`.
- [x] **Step 3: Write `demo/product_demo.xml`.** Internal and shop categories named Laptops, Phones, Tablets and Accessories, with battery tracking on for the first three. Prices are in US dollars, the company's currency.

| Device | Category | Grade | Battery | Price |
|---|---|---|---|---|
| MacBook Air (M1) | Laptops | A | 94% | $649 |
| Lenovo ThinkPad T14 | Laptops | B | 86% | $429 |
| Dell XPS 13 (9350) | Laptops | Parts | 41% | $149 |
| iPhone 13 Pro | Phones | A | 91% | $499 |
| Google Pixel 6 | Phones | C | 78% | $179 |
| Fairphone 4 | Phones | B | 88% | $289 |
| iPad 10.2-inch | Tablets | B | 89% | $219 |
| Samsung Galaxy Tab S8 Ultra | Tablets | A | 97% | $599 |
| Baseus 20 W USB-C charger | Accessories | A | none | $12 |
| AirPods Pro (2nd generation) | Accessories | B | none | $129 |

- [x] **Step 4: Archive Odoo's demo products** in the same file.
  - Archive the delivery methods `delivery.delivery_carrier` (The Poste) and `delivery.delivery_local_delivery` first.
  - Then write `active` false on each demo product template by its XML id. That's the 38 active products in the shop's database other than Standard delivery and Donation. Set the field rather than calling `action_archive()`, which refuses products that are in a combo.
  - Add `forcecreate="0"`, so a demo product someone already deleted doesn't stop the sample data from loading.
- [x] **Step 5: Recreate the test database** with `--with-demo`, because `-u` doesn't add demo data to an addon installed without it. Run PY. Expected: all pass, and no `demo data failed to install` in the log.

### Task 6: Regression check and install on the shop's database

- [x] **Step 1: Compare Odoo's own tests.** In a database without demo data (`ownership_base`), run `--test-tags post_install/product,post_install/website_sale` with `--with websocket-client`, first without the addon and then with it. Any new failure needs an explanation. Some of Odoo's tests save an ungraded product through the form (for example in `addons/product/tests/test_variants.py`) and may fail because of the agreed rule. List those for the user. Don't edit the tests or loosen the rule.
- [x] **Step 2: Finish the docs.** The spec is already written as if this were merged. Correct anything the build changed, then run `python3 docs/scripts/list_modules.py` to add the addon to `docs/specs/modules.md`, and `python3 docs/scripts/check_paths.py`, which must report no missing paths.
- [x] **Step 3: Back up the shop's database** with `pg_dump -Fc` to a file outside the repo. If the user has a server running, ask before going on.
- [x] **Step 4: Install:** `uv run python odoo-bin -c odoo.conf -i take_ownership --with-demo --stop-after-init`
- [x] **Step 5: Check the success criteria in the browser**, with screenshots: product form, list and kanban, filter and group by grade, `/shop`, one phone's page and one accessory's page while signed out, and checkout up to the delivery step.
- [x] **Step 6: Drop** `ownership_test` and `ownership_base`. Report what ran, with test counts, and anything that failed.

## Known limits

- The small "create product" dialog on order lines uses a separate form, so it can still create goods without a grade.
- Donation and Standard delivery can appear in back-office product lists.
- The sign-in page and the website editor's side panel keep Odoo's colors, because they use other bundles.
- Six of the ten photos are CC BY-SA, which requires visible credit where they're shown. The credits file ships with the photos, but the shop page doesn't show it. That matters if these photos are ever used on a public site.
