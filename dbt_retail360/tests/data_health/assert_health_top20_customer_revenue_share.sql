{{ config(severity='warn', tags=['data_health', 'custom']) }}
-- DATA HEALTH CHECK (not a business rule, warn only): spend should be skewed (requirements section 3): the top 20% of
-- customers should bring at least 60% of Completed revenue.
-- Denominator: customers with at least one Completed order. The profile report (docs/data_profile_batch1.md) used all
-- customers (top 400 of 2000); that variant is reported by the proof script, not by this test.
with rev as (
    select customer_id, sum(order_total) as revenue
    from {{ ref('stg_orders') }}
    where status = 'Completed'
    group by customer_id
),

ranked as (
    select
        revenue,
        row_number() over (order by revenue desc) as rk,
        count(*) over ()                          as n
    from rev
),

agg as (
    select
        max(n)                                        as customers_with_revenue,
        ceil(0.2 * max(n))                            as top20_customers,
        sum(iff(rk <= ceil(0.2 * n), revenue, 0))     as top20_revenue,
        sum(revenue)                                  as total_revenue
    from ranked
)

select
    customers_with_revenue,
    top20_customers,
    top20_revenue,
    total_revenue,
    round(top20_revenue / total_revenue, 4) as share
from agg
where top20_revenue / total_revenue < 0.60
