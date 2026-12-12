-- int_product_stock_status: one row per product (all products).
-- Units sold = Completed orders (D1) in the 30 days ending at as_of_date, inclusive of both ends.
-- D5: LOW_STOCK = stock_quantity < reorder_level; days of stock left is NULL when there were no sales.
-- D4: HIGH_DEMAND = units >= the high_demand_percentile across all products, and units > 0.
{% set window_days = 30 %}

with bounds as (
    select
        {{ as_of_date() }}                                         as as_of_date,
        dateadd('day', -{{ window_days - 1 }}, {{ as_of_date() }}) as window_start
),

sales as (
    select
        i.product_id,
        sum(i.quantity) as units
    from {{ ref('stg_order_items') }} i
    inner join {{ ref('stg_orders') }} o
        on o.order_id = i.order_id
       and o.status = 'Completed'
    cross join bounds b
    where o.order_date between b.window_start and b.as_of_date
    group by i.product_id
),

base as (
    select
        p.product_id,
        p.stock_quantity,
        p.reorder_level,
        coalesce(s.units, 0) as units_sold_last_30d
    from {{ ref('stg_products') }} p
    left join sales s
        on s.product_id = p.product_id
),

cutoff as (
    select
        percentile_cont({{ var('high_demand_percentile') }}) within group (order by units_sold_last_30d) as p_units
    from base
)

select
    b.product_id,
    b.stock_quantity,
    b.reorder_level,
    b.units_sold_last_30d,
    round(b.stock_quantity / nullif(b.units_sold_last_30d / {{ window_days }}.0, 0), 1) as est_days_of_stock_left,
    b.stock_quantity < b.reorder_level                                                  as low_stock_flag,
    (b.units_sold_last_30d > 0 and b.units_sold_last_30d >= c.p_units)                  as high_demand_flag
from base b
cross join cutoff c
