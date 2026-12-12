-- depends_on: {{ ref('stg_orders') }}
-- (as_of_date() looks up stg_orders inside a macro, so dbt needs this hint to order the build.)
-- dim_customers: one row per customer (Type 1, current state). History of city/email/loyalty_score is in snap_customers.
-- Blank city is shown as 'Unknown' here for display only; staging and the snapshot keep it NULL.
select
    c.customer_id,
    c.name,
    c.email,
    coalesce(c.city, 'Unknown') as city,
    c.registration_date,
    c.loyalty_score,
    l.loyalty_tier,
    l.total_spend,
    l.order_count,
    l.aov,
    l.last_purchase_date,
    l.days_since_last_purchase,
    {{ as_of_date() }}          as as_of_date
from {{ ref('stg_customers') }} c
left join {{ ref('int_customer_ltv') }} l
    on l.customer_id = c.customer_id
