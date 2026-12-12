# Retail360 Data Model

Status: **FINAL (approved 2026-12-11).** Satisfies requirements section 2 (entities, ERD, keys) and defines the
section 1 metrics and the section 5 intermediate-model metrics. The user approved the recommended defaults
for D1-D13 in section 4, with one addition to D7 (seasonality note on the dashboard and in the README).
Any later change to a decision must be flagged first, then this file updated before code changes.

Scope (section 1): Retail Analytics for Customers, Orders, Products, Promotions and Revenue.

Conventions
- Column names are `snake_case`. Snowflake stores unquoted names in upper case; this is fine.
- Types below are the **clean types** used in STAGING and MARTS. How RAW is typed is a separate decision (D12).
- Snowflake only **enforces** `NOT NULL`. PRIMARY KEY, FOREIGN KEY and UNIQUE are informational on standard
  tables, so dbt tests (`unique`, `not_null`, `relationships`) are what actually enforce them.
- Money is `NUMBER(12,2)`. IDs are integers (see D11).

---

## 1. Entities

### 1.1 Customers (`customers`)

| Column | Snowflake type | Null? | Key | Allowed values / rules |
|---|---|---|---|---|
| customer_id | NUMBER(38,0) | NOT NULL | **PK** | Unique, positive |
| name | VARCHAR(100) | NOT NULL | | Non-empty |
| email | VARCHAR(255) | NOT NULL | | Unique per customer; contains `@` |
| city | VARCHAR(100) | NULL allowed | | Free text; may change over time (tracked by snapshot) |
| registration_date | DATE | NOT NULL | | Not in the future; on or before the customer's first order |
| loyalty_score | NUMBER(3,0) | NOT NULL | | Integer 0 to 100; may change over time (tracked by snapshot) |

Foreign keys: none. Referenced by `orders.customer_id`.

### 1.2 Products (`products`)

| Column | Snowflake type | Null? | Key | Allowed values / rules |
|---|---|---|---|---|
| product_id | NUMBER(38,0) | NOT NULL | **PK** | Unique, positive |
| name | VARCHAR(200) | NOT NULL | | Non-empty |
| category | VARCHAR(50) | NOT NULL | | One of the category list (D10). Proposed: Electronics, Fashion, Home, Beauty, Sports, Grocery. Can change over time (snapshot) |
| price | NUMBER(12,2) | NOT NULL | | Greater than 0. Current list price; can change over time (snapshot) |
| stock_quantity | NUMBER(38,0) | NOT NULL | | 0 or more. Current units on hand (a static column, not decremented by orders) |
| reorder_level | NUMBER(38,0) | NOT NULL | | 0 or more |

Foreign keys: none. Referenced by `order_items.product_id`.

### 1.3 Orders (`orders`)

| Column | Snowflake type | Null? | Key | Allowed values / rules |
|---|---|---|---|---|
| order_id | NUMBER(38,0) | NOT NULL | **PK** | Unique, positive |
| customer_id | NUMBER(38,0) | NOT NULL | **FK** to `customers.customer_id` | Must exist in customers |
| order_date | DATE | NOT NULL | | Not before the customer's registration_date (D11: DATE, not TIMESTAMP) |
| status | VARCHAR(20) | NOT NULL | | **Completed / Cancelled / Returned** (exactly these three, title case after cleaning) |
| order_total | NUMBER(12,2) | NOT NULL | | 0 or more. Equals the sum of `quantity * unit_price` over the order's items (D6) |

Referenced by `order_items.order_id`.

### 1.4 Order Items (`order_items`)

| Column | Snowflake type | Null? | Key | Allowed values / rules |
|---|---|---|---|---|
| order_item_id | NUMBER(38,0) | NOT NULL | **PK** | Unique, positive |
| order_id | NUMBER(38,0) | NOT NULL | **FK** to `orders.order_id` | Must exist in orders |
| product_id | NUMBER(38,0) | NOT NULL | **FK** to `products.product_id` | Must exist in products |
| quantity | NUMBER(38,0) | NOT NULL | | Greater than 0 |
| unit_price | NUMBER(12,2) | NOT NULL | | Greater than 0. Price actually charged per unit (after any promotion discount, D6) |
| promotion_id | NUMBER(38,0) | **NULL allowed** (optional) | **FK** to `promotions.promotion_id` | NULL means no promotion. If set, the promotion's category must match the product's category and the order date must fall in the promotion window |

### 1.5 Promotions (`promotions`)

| Column | Snowflake type | Null? | Key | Allowed values / rules |
|---|---|---|---|---|
| promotion_id | NUMBER(38,0) | NOT NULL | **PK** | Unique, positive |
| discount_pct | NUMBER(5,2) | NOT NULL | | Greater than 0 and at most 100 (for example 15.00 means 15%) |
| applicable_category | VARCHAR(50) | NOT NULL | | Must be a value from the product category list. Logical link to `products.category` (not a key) |
| start_date | DATE | NOT NULL | | |
| end_date | DATE | NOT NULL | | On or after `start_date` |

Foreign keys: none. Referenced by `order_items.promotion_id`.

### 1.6 Business integrity rules (custom dbt tests in dbt_retail360/tests/business_rules, 5.30; rule 5 is covered by the generic staging tests)

1. `orders.order_total` = sum of `quantity * unit_price` of its `order_items` (within 0.01).
2. `promotions.end_date >= start_date`.
3. If `order_items.promotion_id` is not null: product category = promotion `applicable_category`, and the order's `order_date` is between `start_date` and `end_date`.
4. `orders.order_date >= customers.registration_date`.
5. `quantity > 0` and `unit_price > 0`.
6. No two promotions for the same category have overlapping windows (D6).

---

## 2. Entity-relationship diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places"
    ORDERS ||--|{ ORDER_ITEMS : "contains"
    PRODUCTS ||--o{ ORDER_ITEMS : "is sold as"
    PROMOTIONS |o--o{ ORDER_ITEMS : "discounts (optional)"
    PRODUCTS }o..o{ PROMOTIONS : "category = applicable_category (logical)"

    CUSTOMERS {
        INT customer_id PK
        VARCHAR name
        VARCHAR email
        VARCHAR city
        DATE registration_date
        INT loyalty_score
    }
    PRODUCTS {
        INT product_id PK
        VARCHAR name
        VARCHAR category
        DECIMAL price
        INT stock_quantity
        INT reorder_level
    }
    ORDERS {
        INT order_id PK
        INT customer_id FK
        DATE order_date
        VARCHAR status "Completed, Cancelled, Returned"
        DECIMAL order_total
    }
    ORDER_ITEMS {
        INT order_item_id PK
        INT order_id FK
        INT product_id FK
        INT quantity
        DECIMAL unit_price
        INT promotion_id FK "optional"
    }
    PROMOTIONS {
        INT promotion_id PK
        DECIMAL discount_pct
        VARCHAR applicable_category
        DATE start_date
        DATE end_date
    }
```

The ERD uses simplified types; exact Snowflake types are in section 1.

Relationships in words
- One customer places many orders (a customer may have zero). Every order belongs to exactly one customer.
- One order has one or more order items.
- One product appears in many order items. Every order item is for exactly one product.
- One promotion can be applied to many order items. An order item has zero or one promotion.
- A promotion applies to a **product category**, not to specific products. This is a logical match
  (`products.category = promotions.applicable_category`), not a foreign key.

Join paths used for analytics
- `orders.customer_id = customers.customer_id`
- `order_items.order_id = orders.order_id`
- `order_items.product_id = products.product_id`
- `order_items.promotion_id = promotions.promotion_id` (left join)

---

## 3. KPI definitions

Shared terms (assuming recommended defaults D1 and D3)
- **Completed order**: `orders.status = 'Completed'`.
- **line_total** = `order_items.quantity * order_items.unit_price`.
- **as_of_date** = the latest `order_date` in the data (a dbt variable, so batch 2 moves it forward).
- Every ratio uses `NULLIF(denominator, 0)` so an empty group gives NULL, not an error.

### 3.1 Section 1 business metrics

| KPI | Exact formula | Grain | Source tables |
|---|---|---|---|
| Revenue | `SUM(order_total)` where status = 'Completed' (item level: `SUM(line_total)` of items in Completed orders) | order, rolled up by any dimension | orders, order_items |
| Top-selling products | `units_sold = SUM(quantity)` and `product_revenue = SUM(line_total)`, Completed orders only; rank by units_sold, then product_revenue | product (optionally per period) | order_items, orders, products |
| Revenue trend by category and month | `SUM(line_total)` of Completed items, grouped by `products.category` and `DATE_TRUNC('month', orders.order_date)` | category x month | order_items, orders, products |
| LTV (lifetime value) | `SUM(order_total)` of the customer's Completed orders; 0 if none | customer | customers, orders |
| Order count | `COUNT(*)` of the customer's Completed orders | customer | orders |
| AOV (average order value) | `SUM(order_total) / NULLIF(COUNT(*), 0)` over Completed orders. Per customer = LTV / order count; overall = same formula over all customers | customer; also month and overall | orders |
| Last purchase date | `MAX(order_date)` of the customer's Completed orders; NULL if none | customer | orders |
| Days since last purchase | `DATEDIFF('day', last_purchase_date, as_of_date)`; NULL if no purchase | customer | derived from last purchase date |
| Loyalty tier | Rule from D2. Recommended: Bronze = loyalty_score 0 to 39, Silver = 40 to 69, Gold = 70 to 100 | customer | customers (`loyalty_score`) |
| Total, cancelled, returned orders | `COUNT(*)`, `COUNT_IF(status='Cancelled')`, `COUNT_IF(status='Returned')`, all statuses counted in total | customer x month | orders |
| Cancellation rate | `cancelled_orders / NULLIF(total_orders, 0)` (total = all statuses) | customer x month; also overall | orders |
| Return rate | `returned_orders / NULLIF(total_orders, 0)` (total = all statuses) | customer x month; also overall | orders |
| Repeat purchase flag | Per customer and month: TRUE if at least one of the customer's Completed orders placed in that month is not their first Completed order ever (`order_seq > 1`, where `order_seq = ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id)` on Completed orders). FALSE otherwise | customer x month | orders |
| Repeat purchase rate | `customers with 2 or more Completed orders / NULLIF(customers with 1 or more Completed orders, 0)` | overall (can be sliced by month) | derived from order count per customer |
| Units sold, last 30 days | `SUM(quantity)` of Completed items where `order_date` is between `as_of_date - 29` and `as_of_date` (30 days inclusive) | product | order_items, orders |
| Estimated days of stock left | `stock_quantity / (units_sold_last_30d / 30.0)`, rounded to 1 decimal; NULL when units_sold_last_30d = 0 (no demand, so no estimate) | product | products, plus units sold above |
| LOW_STOCK flag | `stock_quantity < reorder_level` (D5) | product | products |
| HIGH_DEMAND flag | `units_sold_last_30d >= 95th percentile of units_sold_last_30d across all products` and `units_sold_last_30d > 0` (D4). The percentile is a dbt variable | product | derived from units sold above |
| Promotion revenue and units, during vs outside window | For promotion P with category C: **during** = `SUM(line_total)` and `SUM(quantity)` of Completed items for products in C with `order_date` between P.start_date and P.end_date. **Outside** = same sum for products in C on all other days of the data range that are not inside any promotion window for C (D7) | promotion | promotions, order_items, orders, products |
| Uplift % | `(avg_daily_revenue_during - avg_daily_revenue_outside) / NULLIF(avg_daily_revenue_outside, 0) * 100`, where `avg_daily_revenue_during = revenue_during / days_in_window` and `avg_daily_revenue_outside = revenue_outside / days_outside`. Window days are clipped to the data range (first order date to as_of_date). The same formula is also reported for units. Caveat (shown on the dashboard and in the README): seasonal peaks can raise the outside-window average too, so uplift is a comparison, not proof of cause | promotion (and category) | promotions, order_items, orders, products |

### 3.2 Section 5 intermediate models: columns and grain

| Model | Grain (one row per) | Columns | Source models |
|---|---|---|---|
| `int_customer_ltv` | customer | customer_id, total_spend (LTV), order_count, aov, last_purchase_date, days_since_last_purchase, loyalty_tier | stg_customers, stg_orders |
| `int_order_metrics` | customer x month | customer_id, order_month, total_orders, cancelled_orders, returned_orders, cancellation_rate, return_rate, repeat_purchase_flag | stg_orders |
| `int_product_stock_status` | product | product_id, stock_quantity, reorder_level, units_sold_last_30d, est_days_of_stock_left, low_stock_flag, high_demand_flag | stg_products, stg_order_items, stg_orders |
| `int_promotion_performance` | promotion | promotion_id, applicable_category, start_date, end_date, revenue_during, units_during, revenue_outside, units_outside, days_during, days_outside, avg_daily_revenue_during, avg_daily_revenue_outside, uplift_pct, uplift_pct_units | stg_promotions, stg_order_items, stg_orders, stg_products |

`days_during` and `days_outside` (added 2026-12-12) are the day counts behind the averages: days of the promotion window
inside the data range, and days of the data range that are in no window of that category. They make the averages checkable by hand.

### 3.3 dbt variables (set in `dbt_project.yml`, overridable with `--vars`)

| Variable | Default | Meaning |
|---|---|---|
| `as_of_date` | null = latest `order_date` in `stg_orders` (D3) | "Today" for days since last purchase, the 30-day stock window and the end of the promotion date range. Pin it with `--vars '{as_of_date: "2025-12-31"}'` |
| `data_start_date` | null = earliest `order_date` in `stg_orders` | First day of the promotion date range, so promotion windows are clipped to the data |
| `high_demand_percentile` | 0.95 (D4) | A product is HIGH_DEMAND when its 30-day units are at or above this percentile across all products and above 0 |
| `loyalty_silver_min` | 40 (D2) | `loyalty_score` at or above this is Silver |
| `loyalty_gold_min` | 70 (D2) | `loyalty_score` at or above this is Gold; below `loyalty_silver_min` is Bronze |

LOW_STOCK (D5) is the fixed rule `stock_quantity < reorder_level`, so it has no variable. The 30-day stock window is fixed
by the column name `units_sold_last_30d`.

### 3.4 Change log

- 2026-12-12: added `days_during`, `days_outside` to `int_promotion_performance` (3.2); added the variables note (3.3). No decision D1-D13 changed.
- 2026-12-12: added section 3.5 (marts and snapshots). No decision D1-D13 changed.

### 3.5 Section 5 marts and snapshots (schema MARTS, natural integer keys, all tables)

Dimensions are Type 1 (current state, one row per key). History lives in the snapshots. Joins start from the staging table and
use unique keys, so no row is dropped or multiplied (tested).

| Model | Grain (one row per) | Columns |
|---|---|---|
| `dim_customers` | customer (2000) | customer_id, name, email, city ('Unknown' when blank), registration_date, loyalty_score, loyalty_tier, total_spend, order_count, aov, last_purchase_date, days_since_last_purchase, as_of_date |
| `dim_products` | product (200) | product_id, name, category, current_price, stock_quantity, reorder_level, units_sold_last_30d, est_days_of_stock_left, low_stock_flag, high_demand_flag, as_of_date |
| `dim_promotions` | promotion (8) | promotion_id, promotion_label, discount_pct, applicable_category, start_date, end_date, revenue_during, units_during, revenue_outside, units_outside, days_during, days_outside, avg_daily_revenue_during, avg_daily_revenue_outside, uplift_pct, uplift_pct_units |
| `fct_orders` | order (25,000) | order_id, customer_id, order_date, order_month, status, order_total, item_count, units, is_completed, is_cancelled, is_returned, is_repeat_order, has_promoted_item, net_revenue |
| `fct_order_items` | order item (59,771) | order_item_id, order_id, product_id, customer_id, order_date, order_month, order_status, quantity, unit_price, line_total, promotion_id, category, discount_pct, is_promoted, net_line_revenue, net_quantity |
| `snap_customers` | customer version | all `stg_customers` columns plus dbt_scd_id, dbt_updated_at, dbt_valid_from, dbt_valid_to. Tracks city, email, loyalty_score (strategy `check`) |
| `snap_products` | product version | all `stg_products` columns plus the dbt_ columns. Tracks price, category (strategy `check`) |

Rules
- D1: `net_revenue` (fct_orders), `net_line_revenue` and `net_quantity` (fct_order_items) count Completed orders only; `order_total` and `line_total` do not filter by status.
- D9: `fct_orders.is_repeat_order` = a Completed order that is not the customer's first Completed order (order by order_date, order_id). Distinct (customer_id, order_month) with TRUE equals `int_order_metrics` rows with `repeat_purchase_flag` TRUE (singular test).
- `fct_order_items.unit_price` is the price charged at the time (D6). There is no list price on the fact on purpose.
- Snapshots read the deduplicated staging tables, live in MARTS and are permanent tables (`transient: false`). `dbt_valid_to` NULL = current version. `dbt_valid_from` is the run time of the snapshot, not the business date of the change.

Values that are CURRENT, not point-in-time (shown in the column descriptions and the dashboard notes)
- `loyalty_tier`, `loyalty_score`, `city`, `email` in dim_customers; `category` and `current_price` in dim_products; `category` in fct_order_items. After a later batch, old orders appear under the new tier or category. History: the snapshots.
- `as_of_date`, `days_since_last_purchase`, `units_sold_last_30d`, `est_days_of_stock_left`, the flags and all promotion figures move when a later batch raises `as_of_date`.

Dashboard limits (to appear on the pages)
- Promotion impact: uplift and day counts are computed over the whole data range; the date filter only chooses which promotions are listed. Show the D7 seasonality note. Numbers built from `promotion_id` (item-level) differ from uplift (dates and category) and must be labelled item-level.
- Inventory monitoring: a point-in-time view as of `as_of_date`; the date filter does not apply.

Dashboard mapping (section 6): Customer 360 = dim_customers + fct_orders (history) + fct_order_items. Sales and revenue = fct_order_items (top products, category x month) + fct_orders (AOV, cancellation and return rate, repeat orders per month via `is_repeat_order`) + dim_customers.order_count (overall repeat rate). Inventory = dim_products. Promotion impact = dim_promotions + fct_order_items.promotion_id. Filters: date = order_date; category = category / applicable_category; loyalty tier = join customer_id to dim_customers; promotion = promotion_id / has_promoted_item / dim_promotions.

---

## 4. Decisions (all resolved 2026-12-11)

**Resolution: the recommended default was approved for every decision D1-D13.** One addition: for D7, the
Streamlit "Promotion impact" page and the README must state that festive/seasonal peaks can raise daily
averages even outside promotion dates (tracked in PLAN.md, Phases 10 and 12).

Each decision below shows the recommended default (now the chosen one), the reason, and the alternative that was not chosen.

**D1. Which order statuses count toward revenue, LTV, AOV and units sold? (Do Returned orders count toward LTV?)**
- Recommended: only **Completed** orders. Cancelled never happened as a sale; Returned means the money was refunded.
- Why: this gives net revenue, the number a business actually keeps, and one rule applies everywhere.
- Alternative: count Returned until refunded, or show both "gross" and "net" LTV (more columns, more tests).

**D2. How is loyalty tier decided? (Requirement 5 lists it inside `int_customer_ltv`, but customers also carry a `loyalty_score`.)**
- Recommended: from `loyalty_score` with fixed thresholds: Bronze 0 to 39, Silver 40 to 69, Gold 70 to 100. The generator makes the score rise with spend, so Gold is a small share of customers.
- Why: the score is a source attribute the assignment gives us, and batch 2's "loyalty-score changes" will visibly move customers between tiers, which makes the snapshot demo clearer.
- Alternative: tier from spend (for example top 10% by LTV = Gold, next 30% = Silver, rest = Bronze). Simple and ignores the score, but then the score has no business use.

**D3. What is "today" for days-since-last-purchase and the 30-day window?**
- Recommended: `as_of_date` = latest `order_date` in the data, held in a dbt variable.
- Why: the data is synthetic and fixed. Using `CURRENT_DATE()` would make every customer look lapsed and every product show zero recent sales. Batch 2 naturally moves the date forward.
- Alternative: a fixed date you choose, or real `CURRENT_DATE()`.

**D4. How is HIGH_DEMAND defined?**
- Recommended: units sold in the last 30 days at or above the 95th percentile across products (and above 0). The percentile is a dbt variable.
- Why: it adjusts itself to the data and flags "a few" products, which matches 3.13. A fixed number would break when data volume changes.
- Alternative: a fixed units threshold, or a multiple of the median.

**D5. How is LOW_STOCK defined, and what do we show for days of stock left?**
- Recommended: `LOW_STOCK = stock_quantity < reorder_level` (strictly below, matching "below their reorder level" in 3.13). Days of stock left = stock / average daily sales over 30 days, NULL when there were no sales.
- Why: it follows the requirement wording exactly. NULL is more honest than a made-up number for products with no recent sales.
- Alternative: also flag LOW_STOCK when days left is under 7.

**D6. How does a promotion link to order items, and what does `unit_price` mean?**
- Recommended: the generator sets `promotion_id` on an item when the product's category matches the promotion's category and the order date is inside the window. `unit_price` is the **discounted price actually charged** (list price x (1 - discount_pct/100)), and `order_total` is the sum of `quantity * unit_price`. Promotions for the same category never overlap, so each item matches at most one promotion.
- Why: it makes the link unambiguous and gives the promotion-performance model a real price effect. Uplift is still computed from dates and category (D7), so it does not depend on the tag being perfect.
- Alternative: promotion_id on only some eligible items (more realistic, harder to test), or `unit_price` always equal to list price.

**D7. What is the "outside the promotion window" baseline for uplift?**
- Recommended: all other days in the data range that are not inside any promotion window for that category, compared by **average per day** (not totals) because the windows are much shorter than the rest.
- Why: it matches the requirement wording ("during vs outside"). Caveat: seasonality (for example a festive peak) can inflate or hide the lift.
- **Approved addition:** the Streamlit Promotion impact page and the README must carry a visible note explaining this caveat.
- Alternative: an equal-length period just before the window (fairer for seasonality, but needs a second rule and fails for a promotion at the very start of the data).

**D8. What is the denominator for cancellation and return rates?**
- Recommended: all orders (every status) in the group.
- Why: the targets in 3.12 (5-8% cancelled, 3-5% returned) read as shares of all orders, so the generator and the KPIs use the same definition.
- Alternative: return rate as returned / (Completed + Returned), meaning "of delivered orders".

**D9. What exactly is the "repeat purchase flag"?** (Requirement 5 does not define it.)
- Recommended: as in section 3.1: TRUE for a customer-month if that month contains a Completed order that is not the customer's first-ever Completed order. Repeat purchase **rate** = customers with 2 or more Completed orders / customers with at least 1.
- Why: it is a clear, testable rule that works at the required customer x month grain.
- Alternative: flag only when the customer bought in an earlier month (ignores a second order in the same month).

**D10. Category list, data volume and date range for batch 1 and batch 2.**
- Recommended: 6 categories (Electronics, Fashion, Home, Beauty, Sports, Grocery); about 2,000 customers, 200 products, 25,000 orders (about 60,000 items) over 24 months (2024-01-01 to 2025-12-31); about 8 promotions of 7 to 14 days. Batch 2 = about 1,000 orders in January 2026, plus about 30 price changes and about 100 loyalty-score changes.
- Why: big enough for skew, seasonality and meaningful percentiles; small enough to stay far below trial-credit limits.
- Alternative: smaller (faster to review) or larger (more realistic percentiles).

**D11. ID and date types.**
- Recommended: integer IDs (1, 2, 3, ...) and `DATE` for all dates (no time of day).
- Why: simple joins, readable CSVs, no timezone problems. Nothing in the requirements needs time of day.
- Alternative: prefixed string IDs such as `C00001`, or `TIMESTAMP_NTZ` for order_date.

**D12. How are the RAW tables typed ("loaded as-is")?**
- Recommended: RAW business columns as `VARCHAR`, plus metadata columns `_source_file` and `_loaded_at`. Staging does all type casting.
- Why: RAW truly stays as-is, a bad value never blocks a load, and staging's "data types" cleaning (5.14) has real work to do. "Rows rejected" in the audit table then covers structural problems such as wrong column counts.
- Alternative: typed RAW tables matching section 1 (stricter, so bad values are rejected at load instead of cleaned in staging).

**D13. Should the generator inject small, controlled data defects?**
- Recommended: yes, a small share (about 1%): duplicate rows, mixed-case or padded status and category values, blank cities and emails. Staging removes them and the profile report (3.9) counts them.
- Why: requirement 5 asks staging to clean "casing, null handling, duplicate removal, status values". With perfectly clean data there is nothing to demonstrate.
- Alternative: perfectly clean data (simpler, but the staging layer proves nothing).
