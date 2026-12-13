"""Note texts shown on the pages (kept in one place so wording is identical everywhere)."""

NOTE_CURRENT_VALUES = (
    "Loyalty tier, city and product category are **current** values. Old orders appear under the customer's "
    "current tier and the product's current category. History is kept in the snapshots, not shown here."
)
NOTE_NET_REVENUE = (
    "Revenue is **net revenue**: Completed orders only (cancelled and returned orders are excluded). "
    "Cancellation and return rates use all orders as the denominator."
)
NOTE_INVENTORY = (
    "Inventory is a **point-in-time view** as of the data's as-of date. The date filter does not apply "
    "(units sold in the last 30 days are counted back from that date)."
)
NOTE_UPLIFT_RANGE = (
    "Uplift and the during / outside figures are computed over the **whole data range**. "
    "The date filter only chooses which promotions are listed (windows that overlap the range)."
)
NOTE_SEASONALITY = (
    "**Seasonality caveat:** festive and other seasonal peaks can also raise average daily sales on days "
    "outside a promotion window, so uplift is a comparison, not proof that the promotion caused it."
)
NOTE_ITEM_LEVEL = (
    "**Item-level** numbers use the promotion tag on each order item and can differ from the date-based "
    "uplift above, which uses promotion dates and the product category."
)
NOTE_LIFETIME = "Lifetime values (LTV, order count, AOV, last purchase) are not affected by the date filter."
