# Sales-unit summary layout

Copy structure from the current Project `docs/sales-unit-summary*.html`; do not invent a new layout.

## Header

- Logo (Kimia Razi) + title in one `.report-header` flex row
- EN title: **Inco sales summary for sales unit**
- FA title: **خلاصه فروش اینکو برای واحد فروش** (`lang=fa` `dir=rtl`)
- Meta: inventory **2002** · انبار محصول اینکو · Gregorian + Jalali range (Asia/Tehran) · source line stating totals-only derivation from production All-products (no CRM re-fetch; ICJ|/RMJ set)

## KPI strip (only content metrics)

Four KPIs — **no product table**:

| Order | EN label HTML | FA label HTML | Value |
| --- | --- | --- | --- |
| 1 | `Total sent` | `مجموع ارسال` | Sum of Sent to customers |
| 2 | `Sent from Produced` | `ارسال از تولیدشده` | Attributed Produced + folded leftover |
| 3 | `Sent from received Product<br />Only packed` | `ارسال از محصول دریافت‌شده<br />فقط بسته‌بندی‌شده` | Attributed Received |
| 4 | `Sent from Consignment<br />Filtered and Packed` | `ارسال از امانی<br />فیلتر شده و بسته بندی شده` | Attributed Consignment received |

Use a literal `<br />` for two-line labels. CSV keeps short keys `total_sent`, `sent_from_produced`, `packed`, `filtered_and_packed` (FA key names as in current CSV).

**Omit:** Sent to production; All-products / product rows; counterpart tables; classification legend beyond the short attribution note.

## Attribution footer

Section title:

- EN: **How Total sent was attributed**
- FA: **نحوهٔ تخصیص مجموع ارسال**

Bullets must state: Total sent = Sent to customers; allocation order Consignment → Received → Produced; leftover folded into Sent from Produced so the three “from” KPIs sum to Total sent; aggregates only (no FIFO).

## Print CSS

Reuse B&W-friendly `@media print` from the current sales (or production) report:

- Black text; transparent backgrounds
- KPI / note borders → solid black in print
- `break-inside: avoid` on `.kpi` / `.note`
- Logo: smaller height + `print-color-adjust: exact`

Screen styling may keep soft fills; print must stay B&W-friendly.
