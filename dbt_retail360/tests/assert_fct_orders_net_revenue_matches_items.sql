-- Reconciliation (b): total net_revenue in fct_orders = total net_line_revenue in fct_order_items (within 0.01).
with o as (select sum(net_revenue) as order_level from {{ ref('fct_orders') }}),
     i as (select sum(net_line_revenue) as item_level from {{ ref('fct_order_items') }})

select o.order_level, i.item_level, o.order_level - i.item_level as difference
from o cross join i
where abs(o.order_level - i.item_level) > 0.01
