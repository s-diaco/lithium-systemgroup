# Sales-unit attribution

Allocate each product’s **Sent to customers** (`sent_to_customers` / Total sent)
against inbound All-products quantities, then sum to overall KPIs.

## Order (capped)

For each product, start with `remaining = sent_to_customers`:

1. **Consignment received** → display **Filtered and Packed**  
   `from_cons = min(remaining, consignment_received)`; `remaining -= from_cons`
2. **Received** → display **Only packed**  
   `from_recv = min(remaining, received)`; `remaining -= from_recv`
3. **Produced** → display **Sent from Produced**  
   `from_prod = min(remaining, produced)`; `remaining -= from_prod`
4. **Leftover** (typically opening stock) → **fold into Sent from Produced**  
   `from_prod += remaining`; `remaining = 0`

Then sum `from_cons`, `from_recv`, and `from_prod` across products.

## Identity

After step 4:

```text
Total sent = Sent from Produced + Only packed + Filtered and Packed
```

Do **not** keep leftover as its own KPI column.

## Rules

- Caps use All-products **inbound** qty for that source (not net of Sent to production).
- Sent to production is **omitted** from the sales summary entirely.
- No FIFO / date ordering from raw cardex lines unless a later preference says otherwise — All-products aggregates only.
- Product set and order come from the production report; this summary does not re-expand by product in the deliverable (totals only).
