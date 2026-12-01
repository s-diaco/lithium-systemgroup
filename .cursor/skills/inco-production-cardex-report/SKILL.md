---
name: inco-production-cardex-report
description: >-
  Re-pull SystemGroup CRM quantitative cardex for Kimia Razi inventory 2002
  (Inco products) and regenerate the EN/FA Inco production report. Use when
  asked to refresh, rebuild, or regenerate the Kimia Razi / Inco production
  cardex report, QuantitativeCardexReport, or production-report.html.
---

# Inco production cardex report

Regenerate the Kimia Razi **Inco production report** from live SystemGroup
**QuantitativeCardexReport** data (کاردکس تعدادی), then write EN + FA HTML/CSV
that match the existing layout. Do not invent a new report shape.

## When to use

- Refresh / rebuild / regenerate the Inco production report
- Re-query cardex for inventory **2002** (انبار محصول اینکو)
- Update `production-report.html` / `production-report-fa.html` (and CSV twins)

## Inputs

| Input | Default / rule |
| --- | --- |
| Date range | Ask if unset. Prior run: Jalali **1405/01/01 → 1405/09/10** (≈ 21 Mar 2026 → 1 Dec 2026, Asia/Tehran). Encode both ends as SgDatePicker ClientState ms. |
| Inventory (انبار) | **2002** — انبار محصول اینکو (entity id often `1200000000021`; resolve via Store list if needed) |
| Product filter | Codes starting with **`ICJ/`** or **`RMJ`** / **`RMJ/`** only. Drop everything else. Prefer the live cardex part list (or QuantitativeReview for 2002) over a stale stock HTML snapshot. |
| Credentials | **Env only** — never commit secrets. |

### Environment

```bash
export CRM_BASE_URL="${CRM_BASE_URL:-http://192.168.3.193}"
export CRM_USERNAME=...
export CRM_PASSWORD=...
```

`SystemGroupClient` / `credentials_from_env()` also accept `REPORT_*` fallbacks.
Default host above is LAN-only and **configurable**; do not hard-code credentials.

## Repo building blocks

Reuse `lithium_systemgroup.client`:

- `SystemGroupClient` — forms-auth login (RSA `hashedPassword`), browser UA, ASP.NET async posts
- `extract_aspnet_post_fields`, `strip_clientstate_updated`, `_escape_aspnet_date_clientstate`
- `resolve_store_id_by_number` / Store EntityList filter for انبار Number → id
- `fetch_quantitative_review_lines(warehouse_code="2002")` + `filter_inventory_lines(..., code_prefixes=("ICJ/", "RMJ/"))` to discover product codes when the part set is unknown

**Cardex itself is not a packaged helper yet.** Drive
`Logistics/VoucherProcessing/ReportPages/QuantitativeCardexReport.aspx` with the
same session + ViewState patterns (PageID/TimeStamp on first GET, then toolbar /
pager postbacks). Companion map: [voucher-buckets.md](voucher-buckets.md).
Layout contract: [report-layout.md](report-layout.md).

## Steps

### 1. Login and open cardex

1. `client = SystemGroupClient()` (or pass base/user/password from env).
2. `client.login()`.
3. GET framed cardex URL (PageID + TimeStamp, like QuantitativeReview):

   `Logistics/VoucherProcessing/ReportPages/QuantitativeCardexReport.aspx?PageID=…&TimeStamp=…&PageWidth=1050&PageHeight=670`

### 2. Set report parameters and View

Post the ASP.NET form (hidden fields from the GET) with:

| Field | Value |
| --- | --- |
| `CardexLevel` | `rdoStore` (انبار) |
| `TypeOfEffect` | `rdoPermanent` (دائم) |
| `chkMasterUnit` | `on` (واحد اصلی) |
| `slcStore_ClientState` | combo JSON for store 2002 / name انبار محصول اینکو |
| `slcPart_ClientState` | combo for one part (EqualTo then Contains on Part list if needed) **or** clear/all-parts if the UI allows a store-wide pull |
| `dtpStartDate_ClientState` / `dtpFinishDate_ClientState` | Jalali range via existing ClientState template; keep `\/Date(ms)\/` escapes |

First execute: `__EVENTTARGET=tbToolbar`, `__EVENTARGUMENT=0` (View).
Page further rows: `__EVENTTARGET=SgPaging1`, `__EVENTARGUMENT=3` until all rows collected.

Parse grid columns including: product code/name, counterpart, voucher type (`نام سند`), inbound `وارده اصلی`, outbound `صادره اصلی`, status. Keep status ≠ `تایید شده` (e.g. `ثبت شده`) — still count; surface in “Other status”.

### 3. Filter products

Keep only codes starting with `ICJ/` or `RMJ`. Do not invent zero rows for codes with no part master / no cardex.

### 4. Classify (no unclassified)

Exact `نام سند` → named bucket. Use inbound or outbound qty per [voucher-buckets.md](voucher-buckets.md).

Hard rules:

- **No `unclassified` bucket.** Unknown non-zero voucher types get a **new named bucket** (and legend line), never a catch-all.
- Never drop non-zero qty; never guess assignment.
- Sales returns are **not** netted against Sent to customers.
- Produced counterpart (e.g. جوهر دیجیتال) stays under Produced — not also under Received.
- Stocktake All-products column = **surplus − shortage** (net). CSV may keep separate surplus/shortage rows.
- `مانده از قبل` all-zero → omit.

### 5. Split bilingual names

CRM names are often `Persian… LATIN…`. EN report/CSV: Latin only. FA report/CSV: Arabic-script only (digits between FA and EN stay with FA). See Project note `internal/product-name-language-split.md` when present.

### 6. Emit outputs

Mirror existing deliverables (paths depend on the Project / caller; typical Kimia Razi Reports store):

| File | Role |
| --- | --- |
| `docs/production-report.html` | EN, LTR |
| `docs/production-report-fa.html` | FA, `lang=fa` `dir=rtl` |
| `docs/production-report.csv` | EN long-format |
| `docs/production-report-fa.csv` | FA long-format |

CSV headers:

- EN: `product_code,product_name,bucket,party,voucher_type,direction,quantity_kg,line_count,status_note`
- FA: `کد_محصول,نام_محصول,گروه,طرف,نوع_سند,جهت,مقدار_کیلوگرم,تعداد_سطر,یادداشت_وضعیت`

Directions: EN `in`/`out`; FA `ورود`/`خروج`. Bucket keys: EN snake_case vs FA underscore labels in [voucher-buckets.md](voucher-buckets.md).

### 7. HTML structure (do not redesign)

Follow [report-layout.md](report-layout.md) and the current HTML files as the template:

1. Header: Kimia Razi logo + title **“Inco production report in Kimia Razi”** / **«گزارش تولید اینکو در کیمیا رازی»**
2. Meta: inventory 2002, Gregorian + Jalali range (Asia/Tehran), source line (cardex, permanent, major unit, ICJ|/RMJ filter)
3. KPI strip
4. **All products** wide table (fixed column order)
5. **Totals**: Sent to customers by counterpart; Received by producer/supplier (group → product rows → subtotal → grand total); Sent to production; Sales returns; Consignment (combined received+returned, no Lines)
6. **By product** (`class="by-product-break"` — print page break before)
7. Classification legend **at bottom** (“How movements were classified” / «نحوهٔ طبقه‌بندی حرکات»)
8. Footer note: kg major unit; named buckets only; returns not netted

**Omit:** Opening stock detail table; Stocktake detail table; “Produced by counterpart” totals; empty Note column; unclassified.

Logo: embed from Project `media/kimia-razi-logo.png` as data-URI (same pattern as current HTML) or keep existing img src.

### 8. Print CSS

Keep B&W-friendly `@media print` from the current reports: black text, strong black borders, no light fills / zebra / colored group rows, page break before By product, logo print-color-adjust exact. See [report-layout.md](report-layout.md).

## Sanity checks

- All-products totals match KPI strip and CSV sums per bucket.
- Stocktake column is net; CSV surplus/shortage reconcile to that net.
- Every non-zero cardex voucher type appears in the legend with its own name.
- EN has no Arabic in product names; FA has no Latin in product names.
- No credentials in git; `CRM_*` only via env.

## Out of scope

- Committing passwords or `.env` files
- Changing lithium-systemgroup public API unless a follow-up task asks for a packaged cardex fetcher
- Redesigning layout, colors, or section order beyond preferences
