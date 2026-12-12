-- int_order_metrics: one row per customer x month, built from all orders.
-- D8: cancellation and return rates use all orders (every status) as the denominator.
-- D9: repeat_purchase_flag is TRUE when the month holds a Completed order that is not the
--     customer's first Completed order ever (order_seq > 1). Cancelled/Returned orders have no order_seq.
with completed_seq as (
    select
        order_id,
        row_number() over (partition by customer_id order by order_date, order_id) as order_seq
    from {{ ref('stg_orders') }}
    where status = 'Completed'
),

orders as (
    select
        o.customer_id,
        o.status,
        date_trunc('month', o.order_date)::date as order_month,
        s.order_seq
    from {{ ref('stg_orders') }} o
    left join completed_seq s
        on s.order_id = o.order_id
)

select
    customer_id,
    order_month,
    count(*)                                                        as total_orders,
    count_if(status = 'Cancelled')                                  as cancelled_orders,
    count_if(status = 'Returned')                                   as returned_orders,
    round(count_if(status = 'Cancelled') / nullif(count(*), 0), 4)  as cancellation_rate,
    round(count_if(status = 'Returned') / nullif(count(*), 0), 4)   as return_rate,
    count_if(order_seq > 1) > 0                                     as repeat_purchase_flag
from orders
group by customer_id, order_month
