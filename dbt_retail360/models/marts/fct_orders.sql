-- fct_orders: one row per order (every status). D1: net_revenue counts Completed orders only.
-- is_repeat_order follows D9: a Completed order that is not the customer's first Completed order.
-- The ordering (order_date, order_id) is the same as in int_order_metrics, so the two models agree.
with items as (
    select
        order_id,
        count(*)                                as item_count,
        sum(quantity)                           as units,
        count_if(promotion_id is not null) > 0  as has_promoted_item
    from {{ ref('stg_order_items') }}
    group by order_id
),

completed_seq as (
    select
        order_id,
        row_number() over (partition by customer_id order by order_date, order_id) as order_seq
    from {{ ref('stg_orders') }}
    where status = 'Completed'
)

select
    o.order_id,
    o.customer_id,
    o.order_date,
    date_trunc('month', o.order_date)::date                      as order_month,
    o.status,
    o.order_total,
    coalesce(i.item_count, 0)                                    as item_count,
    coalesce(i.units, 0)                                         as units,
    o.status = 'Completed'                                       as is_completed,
    o.status = 'Cancelled'                                       as is_cancelled,
    o.status = 'Returned'                                        as is_returned,
    coalesce(s.order_seq > 1, false)                             as is_repeat_order,
    coalesce(i.has_promoted_item, false)                         as has_promoted_item,
    iff(o.status = 'Completed', o.order_total, 0)::number(12, 2) as net_revenue
from {{ ref('stg_orders') }} o
left join items i
    on i.order_id = o.order_id
left join completed_seq s
    on s.order_id = o.order_id
