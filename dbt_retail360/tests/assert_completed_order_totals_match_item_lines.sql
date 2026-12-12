-- Reconciliation (b): sum of order_total of Completed orders must equal the sum of quantity x unit_price
-- over the items of Completed orders. Returns a row (= failure) when the two sums differ.
-- The per-order version of this rule is business rule 1 and belongs to Phase 9 (5.30).
with order_side as (
    select sum(order_total) as orders_total
    from {{ ref('stg_orders') }}
    where status = 'Completed'
),

item_side as (
    select sum(i.quantity * i.unit_price) as items_total
    from {{ ref('stg_order_items') }} i
    inner join {{ ref('stg_orders') }} o
        on o.order_id = i.order_id
    where o.status = 'Completed'
)

select order_side.orders_total, item_side.items_total
from order_side
cross join item_side
where abs(order_side.orders_total - item_side.items_total) > 0.005
