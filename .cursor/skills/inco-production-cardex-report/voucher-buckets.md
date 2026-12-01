# Voucher type → bucket map

Exact match on cardex column `نام سند`. Quantity from `وارده اصلی` (in) or `صادره اصلی` (out) as listed. Never use an `unclassified` bucket.

| EN bucket key | FA CSV `گروه` | Voucher type(s) | Direction |
| --- | --- | --- | --- |
| `produced` | `تولید_شده` | دریافت از تولید | in |
| `sent_to_customers` | `ارسال_به_مشتریان` | تحویل فروش | out |
| `received` | `دریافت_شده` | خرید داخلی · رسید خرید · دریافت از تامین کننده · دریافت از تأمین کننده | in |
| `opening_stock` | `موجودی_ابتدای_دوره` | موجودی ابتدای دوره | in |
| `sent_to_production` | `ارسال_به_تولید` | ارسال به تولید | out |
| `sales_returns` | `برگشت_از_فروش` | برگشت از فروش | in (not netted vs sales) |
| `consignment_in` | `دریافت_امانی` | دریافت امانی دیگران نزد ما | in |
| `consignment_return` | `برگشت_امانی` | برگشت امانی دیگران نزد ما | out |
| `stocktake_surplus` | `اضافات_انبارگردانی` | مغایرت انبار گردانی (اضافات) | in |
| `stocktake_shortage` | `کسری_انبارگردانی` | مغایرت انبار گردانی (کسریها) | out |

## Display labels

| EN UI | FA UI |
| --- | --- |
| Produced | تولید شده |
| Sent to customers | ارسال به مشتریان |
| Received | دریافت شده |
| Opening stock | موجودی ابتدای دوره |
| Sent to production | ارسال به تولید |
| Sales returns | برگشت از فروش |
| Consignment received | دریافت امانی |
| Consignment returned | برگشت امانی |
| Stocktake | انبارگردانی |

All-products **Stocktake** column = `stocktake_surplus − stocktake_shortage` (net). Long-format CSV keeps surplus and shortage as separate rows.

## New voucher types

If a non-zero row’s `نام سند` is missing from this table: add a **new named bucket** (EN key + FA label + legend bullet). Do not fold into another bucket and do not invent `unclassified`.

## Omit when empty

`مانده از قبل` — omit when all quantities are zero (as in the reference extract).
