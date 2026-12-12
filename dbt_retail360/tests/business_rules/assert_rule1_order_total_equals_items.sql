{{ config(severity='error', tags=['business_rule', 'custom']) }}
-- Business rule 1 (data_model.md 1.6, D6): order_total must equal the sum of quantity x unit_price of the order's
-- items, within 0.01. Applies to every status. An order with no items counts as 0. Returns the failing orders.
with item_sums as (
    select order_id, sum(quantity * unit_price) as items_total, count(*) as item_count
    from {{ ref('stg_order_items') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    o.status,
    o.order_total,
    coalesce(s.items_total, 0)                    as items_total,
    coalesce(s.item_count, 0)                     as item_count,
    o.order_total - coalesce(s.items_total, 0)    as difference
from {{ ref('stg_orders') }} o
left join item_sums s
    on s.order_id = o.order_id
where abs(o.order_total - coalesce(s.items_total, 0)) > 0.01
