-- Reconciliation (c): total net_revenue in fct_orders = total total_spend in dim_customers (within 0.01).
with o as (select sum(net_revenue) as order_level from {{ ref('fct_orders') }}),
     c as (select sum(total_spend) as customer_level from {{ ref('dim_customers') }})

select o.order_level, c.customer_level, o.order_level - c.customer_level as difference
from o cross join c
where abs(o.order_level - c.customer_level) > 0.01
