{% docs __overview__ %}

# Retail360

Retail-analytics data platform for a retail business: customers, products, orders, order items and promotions.
It answers: customer lifetime value and loyalty tier, sales by product, category and month, order health
(cancellation, return, AOV, repeat purchase), inventory alerts (low stock, high demand) and promotion uplift.

## Layers

`RAW` (CSV loaded as-is, all VARCHAR) -> `STAGING` (`stg_`: typed, cleaned, deduplicated) -> `INTERMEDIATE`
(`int_`: derived metrics) -> `MARTS` (`dim_`, `fct_` and the `snap_` snapshots). The Streamlit dashboard reads only MARTS.

## Key decisions (docs/data_model.md section 4)

| ID | Decision |
|---|---|
| D1 | Only Completed orders count toward revenue, LTV, AOV and units sold. Cancelled and Returned stay for order-health metrics |
| D2 | Loyalty tier from loyalty_score: Bronze 0-39, Silver 40-69, Gold 70-100 |
| D3 | `as_of_date` = latest order_date, held in a dbt variable |
| D4 | HIGH_DEMAND = last-30-day units at or above the 95th percentile and above 0 |
| D5 | LOW_STOCK = stock_quantity below reorder_level; days of stock left is NULL without recent sales |
| D6 | promotion_id is set when category matches and the date is in the window; unit_price is the discounted price charged; order_total is the sum of quantity x unit_price; same-category windows never overlap |
| D7 | Uplift baseline = average daily sales on days outside any window of that category. Seasonal peaks can raise that baseline |
| D8 | Cancellation and return rates use all orders as the denominator |
| D9 | Repeat flag = a Completed order that is not the customer's first Completed order |
| D10 | 6 categories, about 2,000 customers, 200 products, 25,000 orders, 2024-01-01 to 2025-12-31, 8 promotions |
| D11 | Integer ids, DATE type for all dates |
| D12 | RAW business columns are VARCHAR plus `_source_file` and `_loaded_at`; staging casts types |
| D13 | About 1% controlled defects are injected (duplicates, mixed case and padding, blank city or email) |

## as_of_date and batch 2

`as_of_date` is the latest `order_date` in `stg_orders` unless pinned with `--vars '{as_of_date: "2025-12-31"}'`.
Days since last purchase, the 30-day stock window and the promotion date range depend on it, so those values move when
batch 2 (about 1,000 orders in January 2026, price and loyalty-score changes) is loaded. Staging keeps the latest loaded
version of a changed customer or product. The snapshots `snap_customers` and `snap_products` record the old and new
versions. Loyalty tier, city and category in the marts are CURRENT values, so old orders appear under the current value.

{% enddocs %}
