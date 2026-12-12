{{ config(severity='error', tags=['business_rule', 'custom']) }}
-- Business rule 6 (data_model.md 1.6, D6): two promotions of the same category must not share a day.
-- Two windows overlap when each starts on or before the other ends. Returns each overlapping pair once.
select
    a.promotion_id          as promotion_id_a,
    b.promotion_id          as promotion_id_b,
    a.applicable_category   as category,
    a.start_date            as a_start,
    a.end_date              as a_end,
    b.start_date            as b_start,
    b.end_date              as b_end
from {{ ref('stg_promotions') }} a
inner join {{ ref('stg_promotions') }} b
    on a.applicable_category = b.applicable_category
   and a.promotion_id < b.promotion_id
   and a.start_date <= b.end_date
   and b.start_date <= a.end_date
