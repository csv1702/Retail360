{{ config(severity='error', tags=['business_rule', 'custom']) }}
-- Business rule 2 (data_model.md 1.6): a promotion cannot end before it starts. Returns the failing promotions.
select promotion_id, applicable_category, start_date, end_date
from {{ ref('stg_promotions') }}
where end_date < start_date
