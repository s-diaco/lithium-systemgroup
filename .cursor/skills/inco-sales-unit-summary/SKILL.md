---
name: inco-sales-unit-summary
description: >-
  Rebuild the Kimia Razi Inco sales-unit summary (totals only) from the
  existing Inco production report All-products aggregates. Use when asked to
  refresh, rebuild, or regenerate sales-unit-summary.html / the sales unit
  sent summary for Inco (no CRM re-fetch unless production report is stale).
---

# Inco sales-unit summary

Regenerate the Kimia Razi **Inco sales summary for sales unit** from the
**already-built** Inco production report All-products table. Totals only — no
product rows, no Sent to production. Do not invent a new report shape.

Companion contracts:

- [attribution.md](attribution.md) — allocation order + fold leftover into Produced
- [summary-layout.md](summary-layout.md) — KPI labels, HTML/CSV shape, B&W print

When CRM data itself must refresh first, regenerate the production report via
`.cursor/skills/inco-production-cardex-report/` (and Project workflow
`workflows/regenerate-inco-production-report.md`), then run this skill on the
updated production deliverables.

## When to use

- Refresh / rebuild / regenerate the Inco sales-unit summary
- Update `sales-unit-summary.html` / `sales-unit-summary-fa.html` (and CSV twins)
- Re-attribute Total sent after production All-products numbers change

## Inputs

| Input | Rule |
| --- | --- |
| Source | Project `docs/production-report.html` All-products table (and/or EN CSV aggregates). Prefer HTML All-products as the source of truth for per-product Produced / Received / Sent to customers / Consignment received. |
| Product set | Same ICJ/ + RMJ rows already in the production report (do not re-filter CRM). |
| Logo | Project `media/kimia-razi-logo.png` (embed as data-URI like the production report). |
| Preferences | Project `preferences.md` — sales-unit summary bullets win over older copies. |
| CRM | **Do not** re-fetch cardex for this summary alone. Only pull CRM when regenerating the production report first. |

## Steps

### 1. Read source aggregates

From production All-products (per product, then sum):

| Field | All-products column |
| --- | --- |
| `sent_to_customers` | Sent to customers kg → **Total sent** |
| `produced` | Produced kg |
| `received` | Received kg |
| `consignment_received` | Consignment received kg |

Ignore Sent to production for this summary (sales must not see it).

### 2. Attribute Total sent (per product, then total)

Follow [attribution.md](attribution.md):

1. Cap against **Consignment received** → Filtered and Packed  
2. Cap against **Received** → Only packed  
3. Cap against **Produced** → Sent from Produced  
4. Fold any **leftover** (typically opening stock) into **Sent from Produced**

Overall must satisfy:

`Total sent = Sent from Produced + Only packed + Filtered and Packed`

No FIFO from raw cardex dates — All-products period aggregates only.

### 3. Emit outputs

Typical Kimia Razi Reports Project store paths:

| File | Role |
| --- | --- |
| `docs/sales-unit-summary.html` | EN, LTR |
| `docs/sales-unit-summary-fa.html` | FA, `lang=fa` `dir=rtl` |
| `docs/sales-unit-summary.csv` | EN metric CSV |
| `docs/sales-unit-summary-fa.csv` | FA metric CSV |

CSV short keys (EN):

```text
metric,quantity_kg
total_sent,…
sent_from_produced,…
packed,…
filtered_and_packed,…
```

FA CSV: `شاخص,مقدار_کیلوگرم` with
`مجموع_ارسال` / `ارسال_از_تولید_شده` / `بسته_بندی_شده` / `فیلتر_شده_و_بسته_بندی_شده`.

### 4. HTML structure (do not redesign)

Follow [summary-layout.md](summary-layout.md) and the current HTML files:

1. Header: Kimia Razi logo + **“Inco sales summary for sales unit”** / **«خلاصه فروش اینکو برای واحد فروش»**
2. Meta: same inventory/date context as the production report + “totals only / derived from All-products / no CRM re-fetch”
3. KPI strip only (four metrics) — **no All-products table**, no product rows, no counterpart tables
4. Short attribution footer (“How Total sent was attributed” / «نحوهٔ تخصیص مجموع ارسال»)
5. B&W-friendly `@media print` (same spirit as the production report)

Two-line KPI labels use a literal `<br />` in the label HTML (see layout companion).

### 5. Sanity checks

- `total_sent` matches production All-products Sent to customers grand total.
- `packed + filtered_and_packed + sent_from_produced == total_sent`.
- No `sent_to_production` metric anywhere in the four files.
- No product codes / All-products table in the HTML.
- EN/FA two-line labels match [summary-layout.md](summary-layout.md).

## Out of scope

- Re-querying SystemGroup CRM inside this skill
- Product-level sales breakdowns
- Showing Sent to production to sales
- Redesigning layout beyond preferences / current HTML
