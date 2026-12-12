-- Fails (returns one row) when staging has a different number of rows than there are distinct non-blank keys in RAW.
-- Catches silently dropped rows (for example a key that fails its cast). Works after batch 2 too.
with raw_keys as (
    select count(distinct nullif(trim(customer_id), '')) as raw_distinct_keys from {{ source('raw', 'customers') }}
),
stg as (
    select count(*) as stg_rows from {{ ref('stg_customers') }}
)
select raw_distinct_keys, stg_rows
from raw_keys cross join stg
where raw_distinct_keys <> stg_rows
