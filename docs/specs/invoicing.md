# Invoicing, accounting and payments

How to build on it: [spec overview](../spec.md). Sale order side: [sales.md](sales.md). Edit none of these modules; extend from `addons/<our_addon>/`.

## Scope and modules

| Module | What it is | Manifest |
|---|---|---|
| `account` | "Invoicing": journal entries, invoices, taxes, payments, reconciliation, chart templates | `addons/account/__manifest__.py` |
| `account_payment` | Online payment of invoices; creates `account.payment` from transactions; auto-installs with `account` | `addons/account_payment/__manifest__.py` |
| `payment` | Payment engine (providers, methods, tokens, transactions); does not depend on `account` | `addons/payment/__manifest__.py` |
| `account_edi` | Framework for XML/PDF import and export (`account.edi.format`, `account.edi.document`) | `addons/account_edi/__manifest__.py` |
| `account_edi_ubl_cii` | UBL and CII e-invoice formats; `auto_install` is true | `addons/account_edi_ubl_cii/__manifest__.py` |
| `account_edi_proxy_client` | Client users for the e-invoicing proxy (`account_edi_proxy_client.user`) | `addons/account_edi_proxy_client/__manifest__.py` |

Each provider is its own `payment` extension; `payment_demo` is the fake one for development (`addons/payment_demo/__manifest__.py`).

## Main models

| Model | File | Holds |
|---|---|---|
| `account.move` | `addons/account/models/account_move.py` | Every journal entry, including invoices and bills |
| `account.move.line` | `addons/account/models/account_move_line.py` | Journal items; invoice lines are a subset |
| `account.payment` | `addons/account/models/account_payment.py` | A payment, with an optional journal entry `move_id` |
| `account.partial.reconcile` | `addons/account/models/account_partial_reconcile.py` | One debit/credit match |
| `account.full.reconcile` | `addons/account/models/account_full_reconcile.py` | A fully matched set |
| `account.journal` | `addons/account/models/account_journal.py` | `type`: `sale`, `purchase`, `cash`, `bank`, `credit`, `general` |
| `account.account` | `addons/account/models/account_account.py` | `account_type`, e.g. `asset_receivable`, `liability_payable`, `income` |
| `account.tax`, `account.tax.group`, `account.tax.repartition.line` | `addons/account/models/account_tax.py` | Tax definition and posting distribution |
| `account.fiscal.position` | `addons/account/models/partner.py` | Tax and account mapping |
| `account.payment.term` | `addons/account/models/account_payment_term.py` | Due-date schedule |
| `account.chart.template` | `addons/account/models/chart_template.py` | Abstract loader of localization data |
| `account.move.send` | `addons/account/models/account_move_send.py` | Abstract engine for invoice PDF, e-document and email |

## Move types, lines and states

- `move_type`: `entry`, `out_invoice`, `out_refund`, `in_invoice`, `in_refund`, `out_receipt`, `in_receipt`. Test with `is_invoice()`, `is_sale_document()`, `is_purchase_document()`, `is_inbound()`; receipts are excluded from the first three unless `include_receipts=True` (`addons/account/models/account_move.py`).
- `state`: `draft`, `posted`, `cancel`. `payment_state` (`PAYMENT_STATE_SELECTION`): `not_paid`, `in_payment`, `paid`, `partial`, `reversed`, `blocked`, `invoicing_legacy`. `status_in_payment` is the computed display mix that also has `draft`, `posted`, `sent`, `cancel` (`addons/account/models/account_move.py`).
- `line_ids` is all journal items. `invoice_line_ids` is the same relation filtered to `display_type` in `product`, `line_section`, `line_subsection`, `line_note` (`addons/account/models/account_move.py`).
- Other `display_type` values include `tax`, `payment_term`, `cogs`, `discount`, `rounding`, `epd` and the `non_deductible_*` ones. A line has `name` and also a computed, invertible `label` (product name plus description) which the PDF prints (`addons/account/models/account_move_line.py`, `_compute_label`).
- Tax, payment-term and rounding lines are kept in sync automatically: `create`/`write` run inside `_check_balanced()` and `_sync_dynamic_lines()`. Do not hand-write them; an unbalanced result raises (`addons/account/models/account_move.py`).

## Key flows

### Posting
- `action_post()` may return a wizard action, otherwise calls `_post(soft=False)`. Put posting logic in an override of `_post(soft=True)`; with `soft=True`, future-dated moves are only flagged `auto_post='at_date'` (`addons/account/models/account_move.py`).
- `_post` checks `account.group_account_invoice` (unless superuser), validates, may move `date` past lock dates, writes `state='posted'` and `posted_before`, creates COGS lines and reconciles reversals (`addons/account/models/account_move.py`).
- `button_draft()` refuses hashed (`inalterable_hash`) and exchange-difference entries and detaches the invoice PDF of sale documents; `button_cancel()` goes through draft and removes reconciliations (`addons/account/models/account_move.py`).
- Lock dates on the company: `fiscalyear_lock_date`, `tax_lock_date`, `sale_lock_date`, `purchase_lock_date`, `hard_lock_date` (`addons/account/models/company.py`).
- Credit notes: wizard method `reverse_moves` calls `_reverse_moves` (`addons/account/wizard/account_move_reversal.py`).

### Tax computation
- The engine works on "base line" dicts, not records: `_prepare_base_line_for_taxes_computation` -> `_add_tax_details_in_base_lines` -> `_round_base_lines_tax_details` -> `_get_tax_totals_summary` (totals widget) or `_prepare_tax_lines` (journal items). All are on `account.tax` (`addons/account/models/account_tax.py`).
- Invoice side: `_get_rounded_base_and_tax_lines`, `_compute_tax_totals` (field `tax_totals`), `_sync_tax_lines` (`addons/account/models/account_move.py`).
- `amount_type`: `group`, `fixed`, `percent`, `division` (`addons/account/models/account_tax.py`). `compute_all` still exists there for single-price use.
- JS mirror: `accountTaxHelpers` in `addons/account/static/src/helpers/account_tax.js`, loaded in backend and frontend bundles (`addons/account/__manifest__.py`). Python methods marked "Mirror of the same method in account_tax.js" must be changed in both places; other modules patch the JS, e.g. `addons/account_tax_python/static/src/helpers/account_tax.js`.
- Parity is tested by a browser tour: `TestTaxCommon._run_js_tests` (`addons/account/tests/common.py`), route in `addons/account/controllers/tests_shared_js_python.py`, runner in `addons/account/static/src/components/tests_shared_js_python/tests_shared_js_python.js`.

### Payments and reconciliation
- Register payment: `account.move.action_register_payment` -> `account.move.line.action_register_payment` opens `account.payment.register` -> `action_create_payments` -> `_create_payments` (`_init_payments`, `_post_payments`, `_reconcile_payments`) (`addons/account/wizard/account_payment_register.py`).
- `account.payment.state`: `draft`, `paid`, `reconciled`, `canceled`, `rejected`. There is no `posted` state; `action_post` sets `paid` (`addons/account/models/account_payment.py`).
- A journal entry is generated only when `outstanding_account_id` is set, which comes from `payment_method_line_id.payment_account_id`. Do not assume `payment.move_id` exists (`addons/account/models/account_payment.py`, `_generate_journal_entry`).
- Reconcile with `lines.reconcile()` (runs `_reconcile_plan`); undo with `remove_move_reconcile()` (`addons/account/models/account_move_line.py`).
- Without the accountant app, `_get_invoice_in_payment_state` returns `paid`, so `in_payment` normally does not appear; `_invoice_paid_hook` is the extension point for "invoice became paid" (`addons/account/models/account_move.py`).

### Chart templates and localizations
- Data comes from methods decorated `@template(code, model)` on an `_inherit` of `account.chart.template`, plus CSV files named `<model>-<code>.csv` in the module's `data/template/` folder (`addons/account/models/chart_template.py`).
- Generic chart: code `generic_coa` (`addons/account/models/template_generic_coa.py`, `addons/account/data/template/`).
- US localization: code `us`, `addons/l10n_us_account/models/template_us.py` and `addons/l10n_us_account/data/template/`; it auto-installs with `account` (`addons/l10n_us_account/__manifest__.py`).
- Load path: `try_loading(template_code, company, install_demo)` -> `_load` (administrators only; installs the module if needed) (`addons/account/models/chart_template.py`). Automatic loading on install is driven from `addons/account/models/ir_module.py`.
- Localizations also override the printed report through `_get_name_invoice_report()` (`addons/account/models/account_move.py`).

### Invoice PDF and sending
- Button path: the form's Send button calls `action_send_and_print` (`addons/account/views/account_move_views.xml`; `action_invoice_sent` wraps the same method) -> wizard `account.move.send.wizard` (one move) or `account.move.send.batch.wizard` (`addons/account/models/account_move.py`, `addons/account/wizard/account_move_send_wizard.py`).
- Engine: `_generate_and_send_invoices` -> `_generate_invoice_documents`, with hooks `_hook_invoice_document_before_pdf_report_render`, `_hook_invoice_document_after_pdf_report_render`; e-document plug-ins via `_get_all_extra_edis` (`addons/account/models/account_move_send.py`).
- PDF template choice: partner, then journal `invoice_template_pdf_report_id`, then report `account.account_invoices` (`_get_default_pdf_report_id` in `addons/account/models/account_move_send.py`).
- The generated PDF is stored in `invoice_pdf_report_file`; a changed template does not rewrite an already stored PDF (`addons/account/models/account_move.py`).

### Payment providers and transactions
- `payment.provider` has no `state` field: it uses `is_live`, `is_published`, `active`. `code` is a selection extended by each provider, registered with `setup_provider` / `reset_payment_provider` hooks (`addons/payment/models/payment_provider.py`, `addons/payment/__init__.py`, `addons/payment_demo/__init__.py`).
- `payment.transaction.state`: `draft`, `pending`, `authorized`, `done`, `cancel`, `error`; change it with `_set_pending`, `_set_authorized`, `_set_done`, `_set_canceled`, `_set_error` (`addons/payment/models/payment_transaction.py`).
- Incoming data: controller finds the tx with `_search_by_reference`, verifies it, then calls `tx._record(data)`. That stores a `payment.data` row and triggers a cron which runs `_process` -> `_apply_updates`, then `_post_process` (`addons/payment/models/payment_transaction.py`, `addons/payment/models/payment_data.py`). Processing is asynchronous.
- Provider hooks: `_get_specific_processing_values`, `_get_specific_rendering_values`, `_send_payment_request`, `_send_refund_request`, `_extract_reference`, `_extract_amount_data`, `_apply_updates` (`addons/payment/models/payment_transaction.py`).
- `account_payment` `_post_process` posts draft linked invoices and, when `_should_create_payment()`, calls `_create_payment` which reconciles (`addons/account_payment/models/payment_transaction.py`).
- Routes: `/payment/pay`, `/payment/transaction`, `/payment/confirmation` (`addons/payment/controllers/portal.py`); `/invoice/transaction/<int:invoice_id>` (`addons/account_payment/controllers/payment.py`).

### Sale order to invoice
- `sale.order._create_invoices(final, grouped)` builds `_prepare_invoice()` plus `_prepare_invoice_line()` for `_get_invoiceable_lines()`, then `_create_account_invoices()` (`addons/sale/models/sale_order.py`, `addons/sale/models/sale_order_line.py`). The UI wizard is `sale.advance.payment.inv` (`addons/sale/wizard/sale_make_invoice_advance.py`).
- Online payment confirms the order and, if company `sale_automatic_invoice` is on, invoices it (`addons/sale/models/payment_transaction.py`). Details: [sales.md](sales.md).

## Views and extension points

| XML id / template | File | Useful anchors |
|---|---|---|
| `account.view_move_form` | `addons/account/views/account_move_views.xml` | `button_box`, page `invoice_tab`, field `invoice_line_ids`, page `other_info` |
| `account.view_out_invoice_tree`, `account.view_account_invoice_filter` | `addons/account/views/account_move_views.xml` | invoice list and search |
| `account.report_invoice_document` | `addons/account/views/report_invoice.xml` | table `invoice_line_table`, `th_description`, `account_invoice_line_name`, `td_quantity` |
| `account.report_invoice`, `account.report_invoice_with_payments` | `addons/account/views/report_invoice.xml` | wrappers, leave alone |
| `account.account_invoices`, `account.account_invoices_without_payment` | `addons/account/views/account_report.xml` | PDF report actions |
| `account.portal_invoice_page` | `addons/account/views/account_portal_templates.xml` | customer invoice page |
| `account.product_template_form_view` | `addons/account/views/product_view.xml` | accounting additions to the product form |

Invoices and their PDFs don't show the condition grade, on purpose ([take-ownership.md](take-ownership.md)). To show a product value on invoice lines in a later change: add the value to the line in an override of `_prepare_invoice_line` (`addons/sale/models/sale_order_line.py`) or a related field on `account.move.line`, then xpath into `account_invoice_line_name` (`addons/account/views/report_invoice.xml`).

## Security

- Access rights and record rules are one `ir.access.csv` per module, in its security folder (columns `group_id/id`, `operation`, `domain`); a row with no group is a restriction applying to everyone (`addons/account/security/ir.access.csv`, `addons/payment/security/ir.access.csv`).
- Groups (`addons/account/security/account_security.xml`): `group_account_invoice` (create invoices and payments), `group_account_basic` (implies invoice), `group_account_readonly`, `group_account_user` (implies basic and readonly), `group_account_manager` (implies invoice only, not `group_account_user`).
- Portal users read only their own non-draft, non-cancelled invoices and bills (`account_invoice_rule_portal` in `addons/account/security/ir.access.csv`).
- In `payment`, providers, methods and transactions are granted to `base.group_system` only (`addons/payment/security/ir.access.csv`). `account_payment` also lets `account.group_account_invoice` create and write transactions and read tokens (`addons/account_payment/security/ir.access.csv`). Public and portal flows use `sudo()` with access tokens (`addons/payment/controllers/portal.py`).

## Tests

| Base class | File | Use for |
|---|---|---|
| `AccountTestInvoicingCommon` | `addons/account/tests/common.py` | Company data, taxes, `product_a`/`product_b`; helpers `_create_invoice_one_line`, `_register_payment`, `_reverse_invoice`, `assertInvoiceValues` |
| `AccountTestInvoicingHttpCommon`, `TestTaxCommon` | `addons/account/tests/common.py` | Tours; Python/JS tax parity |
| `PaymentCommon`, `PaymentHttpCommon` | `addons/payment/tests/common.py`, `addons/payment/tests/http_common.py` | `_prepare_provider`, transaction flows |
| `AccountPaymentCommon` | `addons/account_payment/tests/common.py` | Transactions plus invoices |

- Tags are mostly `@tagged('post_install', '-at_install')`; sending tests add `post_install_l10n` and `mail_flow` (`addons/account/tests/test_account_move_send.py`).
- Pick a localization with `AccountTestInvoicingCommon.setup_country` / `setup_chart_template` decorators on `setUpClass` (`addons/account/tests/common.py`).
- `BaseCommon` runs test methods as a restricted user from `_test_user_groups` (default `base.group_user`); the account classes set it to `None` (`odoo/addons/base/tests/common.py`, `addons/account/tests/common.py`).
- `init_invoice` is deprecated; use `_create_invoice` (`addons/account/tests/common.py`).
- JS unit tests: `addons/account/static/tests/`, `addons/payment/static/tests/`; tours: `addons/account/static/tests/tours/`.

## Traps

- No `account.invoice` model: invoices are `account.move` (`addons/account/models/account_move.py`). `account.invoice.report` is only the analysis report (`addons/account/report/account_invoice_report.py`).
- Searching `account.move` without a `move_type` domain returns bills, payments' entries and miscellaneous entries too (`addons/account/models/account_move.py`, `addons/account/models/account_payment.py`).
- Posted moves reject writes to many fields; change them by resetting to draft or reversing (`write` in `addons/account/models/account_move.py`).
- Moves once posted may be undeletable (sequence chain, restrictive audit trail) (`_unlink_forbid_parts_of_chain`, `_unlink_account_audit_trail_except_once_post` in `addons/account/models/account_move.py`).
- Extending tax behaviour in Python only leaves the browser totals wrong; see the JS mirror above (`addons/account/static/src/helpers/account_tax.js`).
- Old provider API names such as `_handle_notification_data` are not the 20.0 entry point; use `_record` (`addons/payment/models/payment_transaction.py`).
