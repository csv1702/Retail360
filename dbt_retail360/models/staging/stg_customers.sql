-- stg_customers: one clean row per customer_id (latest load wins, then the most complete row).
with source as (
    select * from {{ source('raw', 'customers') }}
),

cleaned as (
    select
        try_cast({{ blank_to_null('customer_id') }} as number(38, 0))               as customer_id,
        {{ blank_to_null('name') }}                                                  as name,
        lower({{ blank_to_null('email') }})                                          as email,
        {{ blank_to_null('city') }}                                                  as city,
        try_to_date({{ blank_to_null('registration_date') }}, 'YYYY-MM-DD')          as registration_date,
        try_cast({{ blank_to_null('loyalty_score') }} as number(3, 0))               as loyalty_score,
        _source_file,
        _loaded_at
    from source
),

ranked as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by
                _loaded_at desc,
                _source_file desc,
                iff(email is not null, 1, 0) + iff(city is not null, 1, 0) desc
        ) as rn
    from cleaned
    where customer_id is not null
)

select
    customer_id,
    name,
    email,
    city,
    registration_date,
    loyalty_score,
    _source_file,
    _loaded_at
from ranked
where rn = 1
