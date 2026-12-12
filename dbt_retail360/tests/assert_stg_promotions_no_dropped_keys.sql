-- Fails (returns one row) when staging has a different number of rows than there are distinct non-blank keys in RAW.
with raw_keys as (
    select count(distinct nullif(trim(promotion_id), '')) as raw_distinct_keys from {{ source('raw', 'promotions') }}
),
stg as (
    select count(*) as stg_rows from {{ ref('stg_promotions') }}
)
select raw_distinct_keys, stg_rows
from raw_keys cross join stg
where raw_distinct_keys <> stg_rows
