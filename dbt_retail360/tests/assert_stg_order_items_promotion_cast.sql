-- promotion_id is the only nullable cast column, so a failed cast would be invisible to not_null.
-- Fails (returns rows) when the latest raw value is non-blank but staging holds NULL for that item.
select s.order_item_id, r.promotion_id as raw_promotion_id
from {{ ref('stg_order_items') }} s
join {{ source('raw', 'order_items') }} r
  on try_cast(nullif(trim(r.order_item_id), '') as number(38, 0)) = s.order_item_id
 and r._source_file = s._source_file
 and r._loaded_at = s._loaded_at
where nullif(trim(r.promotion_id), '') is not null
  and s.promotion_id is null
