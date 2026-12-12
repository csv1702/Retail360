-- fct_order_items: one row per order item. D1: net_line_revenue and net_quantity count Completed orders only.
-- unit_price is the price actually charged at the time (already discounted, D6). There is deliberately NO list price here.
-- category is the product's CURRENT category (same as int_promotion_performance); see snap_products for history.
select
    i.order_item_id,
    i.order_id,
    i.product_id,
    o.customer_id,
    o.order_date,
    date_trunc('month', o.order_date)::date                                          as order_month,
    o.status                                                                         as order_status,
    i.quantity,
    i.unit_price,
    (i.quantity * i.unit_price)::number(14, 2)                                       as line_total,
    i.promotion_id,
    p.category,
    pr.discount_pct,
    i.promotion_id is not null                                                       as is_promoted,
    iff(o.status = 'Completed', i.quantity * i.unit_price, 0)::number(14, 2)         as net_line_revenue,
    iff(o.status = 'Completed', i.quantity, 0)                                       as net_quantity
from {{ ref('stg_order_items') }} i
left join {{ ref('stg_orders') }} o
    on o.order_id = i.order_id
left join {{ ref('stg_products') }} p
    on p.product_id = i.product_id
left join {{ ref('stg_promotions') }} pr
    on pr.promotion_id = i.promotion_id
