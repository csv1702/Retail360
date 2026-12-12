-- stg_promotions: one clean row per promotion_id; category trimmed and title-cased.
with source as (
    select * from {{ source('raw', 'promotions') }}
),

cleaned as (
    select
        try_cast({{ blank_to_null('promotion_id') }} as number(38, 0))          as promotion_id,
        try_cast({{ blank_to_null('discount_pct') }} as number(5, 2))           as discount_pct,
        initcap({{ blank_to_null('applicable_category') }})                     as applicable_category,
        try_to_date({{ blank_to_null('start_date') }}, 'YYYY-MM-DD')            as start_date,
        try_to_date({{ blank_to_null('end_date') }}, 'YYYY-MM-DD')              as end_date,
        _source_file,
        _loaded_at
    from source
),

ranked as (
    select
        *,
        row_number() over (
            partition by promotion_id
            order by
                _loaded_at desc,
                _source_file desc,
                iff(discount_pct is not null, 1, 0) + iff(applicable_category is not null, 1, 0)
                    + iff(start_date is not null, 1, 0) + iff(end_date is not null, 1, 0) desc
        ) as rn
    from cleaned
    where promotion_id is not null
)

select
    promotion_id,
    discount_pct,
    applicable_category,
    start_date,
    end_date,
    _source_file,
    _loaded_at
from ranked
where rn = 1
