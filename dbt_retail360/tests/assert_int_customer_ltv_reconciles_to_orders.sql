-- Reconciliation (a): total LTV over all customers must equal the sum of order_total of Completed orders in stg_orders.
-- Returns a row (= failure) when the two sums differ.
with ltv as (
    select sum(total_spend) as ltv_total from {{ ref('int_customer_ltv') }}
),

orders as (
    select sum(order_total) as orders_total from {{ ref('stg_orders') }} where status = 'Completed'
)

select ltv.ltv_total, orders.orders_total
from ltv
cross join orders
where abs(ltv.ltv_total - orders.orders_total) > 0.005
