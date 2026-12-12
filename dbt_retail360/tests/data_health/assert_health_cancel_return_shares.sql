{{ config(severity='warn', tags=['data_health', 'custom']) }}
-- DATA HEALTH CHECK (not a business rule, warn only): the generated data should show 5-8% cancelled and 3-5% returned
-- orders (requirements section 3; D8: share of ALL orders). Returns a row for each share outside its band.
with t as (
    select
        count(*)                          as n,
        count_if(status = 'Cancelled')    as cancelled,
        count_if(status = 'Returned')     as returned
    from {{ ref('stg_orders') }}
),

shares as (
    select 'cancelled' as metric, cancelled / n as share, 0.05 as expected_min, 0.08 as expected_max from t
    union all
    select 'returned', returned / n, 0.03, 0.05 from t
)

select metric, round(share, 4) as share, expected_min, expected_max
from shares
where share < expected_min or share > expected_max
