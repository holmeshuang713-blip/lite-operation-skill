---
name: lite-monthly-revenue-report
description: Export a customer-facing monthly revenue report for a Lite / Palmnet store, using store-level sales, payment, transaction, order, and invoice reads. Use when the user wants a PDF or spreadsheet monthly turnover report like `VENTAS MENSUALES (EUR)` with daily revenue, IVA, card/cash split, dine-in/takeaway split, tax entity details, and optional store/Palmnet branding.
---

# Lite Monthly Revenue Report

Use this skill for read-only monthly revenue report exports from Lite.

Shared operating rules live in [lite-operation-workflow](../lite-operation-workflow/SKILL.md).

Always apply the shared rules first, especially:
- confirm environment and target store before any read
- verify token, store scope, and current admin context
- do not reuse token, store ID, tax entity, logo, or report data from another environment or store

This skill only adds monthly revenue report rules.

## Scope

This skill is for read-only reporting work.

Typical outputs:
- customer-facing monthly revenue PDF
- optional reconciliation Excel workbook
- optional internal issue list for mismatched invoice/order/payment records

Default customer PDF title:
- `VENTAS MENSUALES (EUR)`

Default customer PDF columns:
- `Fecha`
- `10%`
- `Total`

Do not include operational fields in the customer PDF unless the user asks:
- payment failures
- transaction status details
- cancelled order list
- invoice mismatch audit
- raw IDs

## Required Input

Collect or confirm:
- environment base URL
- target store name or store ID
- report month and year
- output folder
- customer-facing layout preference
- whether to include tax entity details
- whether to include store logo
- whether to include Palmnet branding

If the task includes a write to the filesystem only, no Lite write confirmation is needed. Any Lite backend write remains forbidden by this skill.

Reject ambiguous input instead of guessing:
- unclear month
- more than one matching store
- missing store ID when no current admin context is available
- requested report period that does not match the extracted data range
- tax entity details that conflict with Lite store/legal entity data or user-provided screenshots

## Shared Interface Points

Use the shared auth rules from [lite-operation-workflow](../lite-operation-workflow/SKILL.md).

Primary read endpoints:
- `POST /v1/auth/login`
- `GET /v1/auth/me`
- `GET /v1/stores`
- `GET /v1/stores/{storeId}`
- `GET /v1/stores/{storeId}/daily-revenue?from=YYYY-MM-DD&to=YYYY-MM-DD`
- `GET /v1/stores/{storeId}/payment-stats?from=YYYY-MM-DD&to=YYYY-MM-DD`
- `GET /v1/stores/{storeId}/transactions?from=YYYY-MM-DD&to=YYYY-MM-DD&limit=100&offset=N`
- `GET /v1/stores/{storeId}/orders?from=YYYY-MM-DD&to=YYYY-MM-DD&limit=100&offset=N`
- `GET /v1/stores/{storeId}/invoices?from=YYYY-MM-DD&to=YYYY-MM-DD&limit=100&offset=N`

Optional detailed reads:
- `GET /v1/stores/{storeId}/order-item-lines?from=YYYY-MM-DD&to=YYYY-MM-DD&limit=100&offset=N`

## Pagination Rules

For list endpoints, use explicit pagination.

Rules:
- use `limit=100` unless a confirmed endpoint supports another size
- increment `offset` by the number of returned rows
- continue until fetched row count reaches `total`, the batch is empty, or a repeated ID page is detected
- deduplicate by `id`
- record fetched count and API `total`

Do not assume `limit=500` will return 500 rows. Some Lite list endpoints cap the returned batch.

## Metric Rules

Use `daily-revenue` and `payment-stats` as the customer report source of truth.

Daily table:
- `Fecha` = day formatted as `DD.MM`
- `Total` = `daily-revenue.days[].revenueCents`
- `10%` = gross total divided by 11, rounded to 2 decimals for each day

Monthly totals:
- monthly gross = `payment-stats.grandTotal`
- monthly IVA = monthly gross divided by 11, rounded to 2 decimals
- daily IVA total = sum of daily rounded IVA values
- if monthly IVA and daily IVA total differ by `0,01`, treat it as normal rounding and do not call it a data mismatch

Payment split:
- `Tarjeta` = sum of `payment-stats.stats[].totalCents` where `paymentMethodCode == "card"`
- `Efectivo` = sum where `paymentMethodCode == "cash"`
- include other methods only if non-zero and the user wants them visible

Service split:
- derive `Para llevar` / `En local` from paid order records
- count only orders with `paymentStatus` in `paid`, `partially_refunded`, or `refunded`
- `dine_in` = `En local`
- `takeaway`, `pickup`, `take_out` = `Para llevar`
- `delivery` = delivery, keep separate unless the user asks to combine it
- if known service splits plus delivery do not reconcile to monthly gross because of a small source edge, preserve known takeaway/delivery and assign the remainder to `En local`; note this in internal notes, not the customer PDF

Do not use table name, payment method, or order source to infer dine-in/takeaway.

## Customer PDF Layout

Default customer PDF should be simple and one page.

Recommended layout:
1. centered store logo, if available
2. tax entity line:
   - legal name
   - tax number / NIF
3. tax address line:
   - street
   - postal code
   - city
   - country code
   - phone, if available
4. report title left:
   - `VENTAS MENSUALES (EUR)`
5. month right:
   - `Mes: MM/YYYY`
6. one-column daily table:
   - `Fecha`
   - `10%`
   - `Total`
7. total row
8. bottom summary:
   - `Tarjeta`
   - `Bruto`
   - `IVA 10%`
   - `Efectivo`
   - `Para llevar`
   - `En local`
   - repeated `Total` line when matching the Wugongniu final customer report style
9. footer:
   - generated timestamp
   - `Pagina: 1`
   - optional small `PALMNET` text at bottom right

If the user asks for the Wugongniu-style customer report format, keep the visual language plain:
- single page
- no heavy boxes
- narrow centered daily table
- right-aligned money columns
- avoid dense dashboard cards
- centered store logo above tax details when a store logo is available
- small `PALMNET` text at the bottom right when Palmnet branding is requested

If the user asks for a clearer optimized report, use:
- top summary lines
- one daily table
- generous column spacing
- no decorative grids that can trap or overflow numbers

## Branding Rules

Store logo:
- use the current store logo when the user provides or confirms it
- crop transparent padding before placement
- center it above tax details
- place it on a light background if the logo is dark

Palmnet branding:
- keep it small and secondary
- default to plain `PALMNET` text in the bottom right
- use a logo image only if the user provides or approves the exact mark
- do not let branding overlap the footer timestamp or report totals

## Tax Entity Rules

Use tax entity data only when confirmed by:
- Lite store/legal entity data
- user-provided screenshot
- user-provided text

Recommended visible fields:
- legal entity name
- NIF / tax number
- tax address
- city/postal code/country
- phone, if available

For customer-facing reports, do not show internal legal entity IDs unless the user asks.

## Reconciliation Rules

Before final handoff, reconcile:
- monthly gross from `payment-stats.grandTotal`
- daily gross sum from `daily-revenue.days[].revenueCents`
- paid order sum from `orders[].totalCents`
- transaction sum from `transactions[].amountCents`

Expected for a clean report:
- payment stats gross equals daily gross sum
- paid order sum equals payment stats gross
- transaction sum equals payment stats gross

Invoice totals may differ from sales totals. If invoices differ:
- keep the customer revenue PDF based on sales/payment/order data
- create or update an internal reconciliation workbook when useful
- list invoice mismatch dates separately, not in the customer PDF

Cancelled and unpaid orders:
- do not include them in revenue
- list them only in internal reconciliation output if requested

## Output Files

Suggested naming:
- customer PDF:
  - `YYYYMM_<store_slug>_<city_or_store>_revenue.pdf`
  - or follow the user's requested filename
- internal reconciliation workbook:
  - `YYYYMM_<store_slug>_<city_or_store>_reconciliation.xlsx`

When updating an existing report:
- preserve the approved data and layout unless the user asks to change them
- create a new versioned file instead of overwriting when the current PDF may be open

## Verification

A report is complete only when all are true:
- target environment matches the confirmed environment
- target store matches the confirmed store
- report period matches the requested month
- PDF is one page unless the user requested otherwise
- there are no `?` replacement characters
- every expected day of the month appears
- monthly gross appears and matches `payment-stats.grandTotal`
- daily totals sum to monthly gross
- card and cash totals match payment stats
- tax entity details appear if requested
- logo/branding does not overlap report text

Minimum PDF checks:
- page count
- extracted text contains report title
- extracted text contains all dates
- extracted text contains monthly total
- extracted text contains tax number when tax info is requested
- extracted text contains no question marks

## Response Style

Report only:
- output file path
- report period
- environment and store used
- which data sources were reconciled
- the main totals
- whether verification passed
- any real mismatch that needs attention

Do not describe implementation details unless the user asks.
