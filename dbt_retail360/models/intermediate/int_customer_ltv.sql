-- int_customer_ltv: one row per customer (all customers, including those with no orders).
-- D1: only Completed orders count toward spend, order count, AOV and last purchase.
-- D2: loyalty tier comes from loyalty_score using the thresholds in dbt_project.yml vars.
with customers as (
    select customer_id, loyalty_score
    from {{ ref('stg_customers') }}
),

completed as (
    select
        customer_id,
        sum(order_total) as total_spend,
        count(*)         as order_count,
        max(order_date)  as last_purchase_date
    from {{ ref('stg_orders') }}
    where status = 'Completed'
    group by customer_id
)

select
    c.customer_id,
    coalesce(o.total_spend, 0)::number(14, 2)                           as total_spend,
    coalesce(o.order_count, 0)                                          as order_count,
    round(o.total_spend / nullif(o.order_count, 0), 2)                  as aov,
    o.last_purchase_date,
    datediff('day', o.last_purchase_date, {{ as_of_date() }})           as days_since_last_purchase,
    case
        when c.loyalty_score >= {{ var('loyalty_gold_min') }}   then 'Gold'
        when c.loyalty_score >= {{ var('loyalty_silver_min') }} then 'Silver'
        when c.loyalty_score is not null                        then 'Bronze'
    end                                                                 as loyalty_tier
from customers c
left join completed o
    on o.customer_id = c.customer_id
