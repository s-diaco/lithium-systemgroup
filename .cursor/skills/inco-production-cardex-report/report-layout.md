# Report layout contract

Copy structure from the current Project deliverables; do not invent a new layout.

## Header

- Logo (Kimia Razi) + title in one `.report-header` flex row
- EN title: **Inco production report in Kimia Razi**
- FA title: **گزارش تولید اینکو در کیمیا رازی** (`lang=fa` `dir=rtl`)
- Meta lines: inventory **2002** · انبار محصول اینکو · Gregorian range (Asia/Tehran) · Jalali range · source (quantitative cardex, permanent effect, major unit, ICJ|/RMJ filter)

## All products column order

Fixed order (omit empty Note):

1. Product (کد محصول)
2. Name (نام)
3. Opening stock
4. Produced
5. Received
6. Sent to customers
7. Sent to production
8. Sales returns
9. Consignment received
10. Consignment returned
11. Stocktake (net surplus − shortage)

## Totals sections (after All products)

1. **Sent to customers by counterpart** — Customer · kg
2. **Received by producer / supplier** — group header (counterpart · voucher) → indented product rows (code, name, kg) → Subtotal → Grand Total. No “totals only” collapse.
3. **Sent to production** — Product · Name · Counterpart · kg (no voucher type / direction / lines)
4. **Sales returns** — same slim columns as Sent to production
5. **Consignment** — one combined table: Product · Name · Counterpart · Received kg · Returned kg (no Lines)

**Do not include:** Opening stock detail table; Stocktake detail table; “Produced by counterpart” totals table.

## By product

- `h2.by-product-break` before the section (print page break)
- Per product: bucket summary table, then detail tables for buckets that have rows
- Produced / Sent to customers / Received detail: Counterpart · Voucher type · Direction · kg · Lines · Other status
- Consignment per product: Counterpart · Received kg · Returned kg (no Lines)
- Skip empty buckets with a short “None.” meta line where the reference reports do

## Legend (bottom)

Last content section before footer: **How movements were classified** / **نحوهٔ طبقه‌بندی حرکات**. Bullet list must name every bucket/voucher mapping used. State explicitly: no unclassified bucket; returns not netted; cardex level store / permanent / major unit.

## Print CSS notes

Reuse the existing `@media print` block:

- Force black text; transparent backgrounds (no zebra, no colored group/subtotal fills)
- `th, td` and section/kpi/note borders → solid black
- `table, .kpi, .note { break-inside: avoid; }`
- `h2, h3 { break-after: avoid; }`
- `.by-product-break { break-before: page; page-break-before: always; }`
- Logo: smaller height + `print-color-adjust: exact`

Screen styling may keep soft fills; print must stay B&W-friendly.
