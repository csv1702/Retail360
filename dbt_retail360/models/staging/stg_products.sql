-- stg_products: one clean row per product_id (latest load wins, then the most complete row).
with source as (
    select * from {{ source('raw', 'products') }}
),

cleaned as (
    select
        try_cast({{ blank_to_null('product_id') }} as number(38, 0))        as product_id,
        {{ blank_to_null('name') }}                                          as name,
        initcap({{ blank_to_null('category') }})                             as category,
        try_cast({{ blank_to_null('price') }} as number(12, 2))              as price,
        try_cast({{ blank_to_null('stock_quantity') }} as number(38, 0))     as stock_quantity,
        try_cast({{ blank_to_null('reorder_level') }} as number(38, 0))      as reorder_level,
        _source_file,
        _loaded_at
    from source
),

ranked as (
    select
        *,
        row_number() over (
            partition by product_id
            order by
                _loaded_at desc,
                _source_file desc,
                iff(name is not null, 1, 0) + iff(category is not null, 1, 0)
                    + iff(price is not null, 1, 0) + iff(stock_quantity is not null, 1, 0)
                    + iff(reorder_level is not null, 1, 0) desc
        ) as rn
    from cleaned
    where product_id is not null
)

select
    product_id,
    name,
    category,
    price,
    stock_quantity,
    reorder_level,
    _source_file,
    _loaded_at
from ranked
where rn = 1
