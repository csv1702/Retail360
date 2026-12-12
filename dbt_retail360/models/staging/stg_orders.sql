-- stg_orders: one clean row per order_id; status trimmed and title-cased (Completed / Cancelled / Returned).
with source as (
    select * from {{ source('raw', 'orders') }}
),

cleaned as (
    select
        try_cast({{ blank_to_null('order_id') }} as number(38, 0))          as order_id,
        try_cast({{ blank_to_null('customer_id') }} as number(38, 0))       as customer_id,
        try_to_date({{ blank_to_null('order_date') }}, 'YYYY-MM-DD')        as order_date,
        initcap({{ blank_to_null('status') }})                              as status,
        try_cast({{ blank_to_null('order_total') }} as number(12, 2))       as order_total,
        _source_file,
        _loaded_at
    from source
),

ranked as (
    select
        *,
        row_number() over (
            partition by order_id
            order by
                _loaded_at desc,
                _source_file desc,
                iff(customer_id is not null, 1, 0) + iff(order_date is not null, 1, 0)
                    + iff(status is not null, 1, 0) + iff(order_total is not null, 1, 0) desc
        ) as rn
    from cleaned
    where order_id is not null
)

select
    order_id,
    customer_id,
    order_date,
    status,
    order_total,
    _source_file,
    _loaded_at
from ranked
where rn = 1
