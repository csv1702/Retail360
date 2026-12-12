{{ config(severity='error', tags=['business_rule', 'custom']) }}
-- Business rule 3 (data_model.md 1.6, D6): an item with a promotion_id must belong to a product of the promotion's
-- applicable_category, and its order_date must be inside the promotion window (start and end day included).
-- Uses the product's CURRENT category (staging holds one row per product; no category changes exist in batch 2).
-- Left joins, so a missing parent row fails the test instead of silently dropping the item.
select
    i.order_item_id,
    i.order_id,
    i.promotion_id,
    p.category                as product_category,
    pr.applicable_category,
    o.order_date,
    pr.start_date,
    pr.end_date,
    case
        when pr.promotion_id is null or p.product_id is null or o.order_id is null then 'missing parent row'
        when p.category <> pr.applicable_category then 'category mismatch'
        else 'order date outside window'
    end                       as reason
from {{ ref('stg_order_items') }} i
left join {{ ref('stg_orders') }} o
    on o.order_id = i.order_id
left join {{ ref('stg_products') }} p
    on p.product_id = i.product_id
left join {{ ref('stg_promotions') }} pr
    on pr.promotion_id = i.promotion_id
where i.promotion_id is not null
  and (
        pr.promotion_id is null or p.product_id is null or o.order_id is null
        or p.category <> pr.applicable_category
        or o.order_date < pr.start_date
        or o.order_date > pr.end_date
      )
