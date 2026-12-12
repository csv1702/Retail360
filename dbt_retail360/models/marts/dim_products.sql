-- depends_on: {{ ref('stg_orders') }}
-- (as_of_date() looks up stg_orders inside a macro, so dbt needs this hint to order the build.)
-- dim_products: one row per product (Type 1, current state). Price/category history is in snap_products.
-- The list price is called current_price on purpose: it is NOT the price charged on an old order (use fct_order_items.unit_price).
select
    p.product_id,
    p.name,
    p.category,
    p.price                     as current_price,
    s.stock_quantity,
    s.reorder_level,
    s.units_sold_last_30d,
    s.est_days_of_stock_left,
    s.low_stock_flag,
    s.high_demand_flag,
    {{ as_of_date() }}          as as_of_date
from {{ ref('stg_products') }} p
left join {{ ref('int_product_stock_status') }} s
    on s.product_id = p.product_id
