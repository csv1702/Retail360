-- stg_order_items: one clean row per order_item_id. promotion_id stays NULL when no promotion applied.
with source as (
    select * from {{ source('raw', 'order_items') }}
),

cleaned as (
    select
        try_cast({{ blank_to_null('order_item_id') }} as number(38, 0))     as order_item_id,
        try_cast({{ blank_to_null('order_id') }} as number(38, 0))          as order_id,
        try_cast({{ blank_to_null('product_id') }} as number(38, 0))        as product_id,
        try_cast({{ blank_to_null('quantity') }} as number(38, 0))          as quantity,
        try_cast({{ blank_to_null('unit_price') }} as number(12, 2))        as unit_price,
        try_cast({{ blank_to_null('promotion_id') }} as number(38, 0))      as promotion_id,
        _source_file,
        _loaded_at
    from source
),

ranked as (
    select
        *,
        row_number() over (
            partition by order_item_id
            order by
                _loaded_at desc,
                _source_file desc,
                iff(order_id is not null, 1, 0) + iff(product_id is not null, 1, 0)
                    + iff(quantity is not null, 1, 0) + iff(unit_price is not null, 1, 0)
                    + iff(promotion_id is not null, 1, 0) desc
        ) as rn
    from cleaned
    where order_item_id is not null
)

select
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    promotion_id,
    _source_file,
    _loaded_at
from ranked
where rn = 1
