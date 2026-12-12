-- int_promotion_performance: one row per promotion.
-- D7: DURING = the promotion's own window; OUTSIDE = every other day of the data range that is not inside
-- ANY window of the same category. Compared as average per day. Zero-sales days count (date spine).
-- Windows are clipped to the data range data_start_date .. as_of_date.
-- Caveat: seasonal peaks can raise the outside average too, so uplift is a comparison, not proof of cause.
with spine as (
    {{ dbt_utils.date_spine('day', data_start_date(), "dateadd('day', 1, " ~ as_of_date() ~ ")") }}
),

promos as (
    select promotion_id, applicable_category as category, start_date, end_date
    from {{ ref('stg_promotions') }}
),

categories as (
    select distinct category from promos
),

daily_sales as (
    select
        p.category,
        o.order_date,
        sum(i.quantity * i.unit_price) as revenue,
        sum(i.quantity)                as units
    from {{ ref('stg_order_items') }} i
    inner join {{ ref('stg_orders') }} o
        on o.order_id = i.order_id
       and o.status = 'Completed'
    inner join {{ ref('stg_products') }} p
        on p.product_id = i.product_id
    group by p.category, o.order_date
),

category_days as (
    select
        c.category,
        s.date_day,
        coalesce(d.revenue, 0) as revenue,
        coalesce(d.units, 0)   as units
    from categories c
    cross join spine s
    left join daily_sales d
        on d.category = c.category
       and d.order_date = s.date_day
),

window_days as (
    select distinct p.category, s.date_day
    from promos p
    inner join spine s
        on s.date_day between p.start_date and p.end_date
),

during as (
    select
        p.promotion_id,
        sum(cd.revenue) as revenue_during,
        sum(cd.units)   as units_during,
        count(*)        as days_during
    from promos p
    inner join category_days cd
        on cd.category = p.category
       and cd.date_day between p.start_date and p.end_date
    group by p.promotion_id
),

outside as (
    select
        cd.category,
        sum(cd.revenue) as revenue_outside,
        sum(cd.units)   as units_outside,
        count(*)        as days_outside
    from category_days cd
    left join window_days w
        on w.category = cd.category
       and w.date_day = cd.date_day
    where w.date_day is null
    group by cd.category
),

joined as (
    select
        p.promotion_id,
        p.category                           as applicable_category,
        p.start_date,
        p.end_date,
        coalesce(d.revenue_during, 0)        as revenue_during,
        coalesce(d.units_during, 0)          as units_during,
        coalesce(o.revenue_outside, 0)       as revenue_outside,
        coalesce(o.units_outside, 0)         as units_outside,
        coalesce(d.days_during, 0)           as days_during,
        coalesce(o.days_outside, 0)          as days_outside
    from promos p
    left join during d  on d.promotion_id = p.promotion_id
    left join outside o on o.category = p.category
),

averaged as (
    select
        *,
        revenue_during  / nullif(days_during, 0)  as avg_rev_during,
        revenue_outside / nullif(days_outside, 0) as avg_rev_outside,
        units_during    / nullif(days_during, 0)  as avg_units_during,
        units_outside   / nullif(days_outside, 0) as avg_units_outside
    from joined
)

select
    promotion_id,
    applicable_category,
    start_date,
    end_date,
    revenue_during,
    units_during,
    revenue_outside,
    units_outside,
    days_during,
    days_outside,
    round(avg_rev_during, 2)  as avg_daily_revenue_during,
    round(avg_rev_outside, 2) as avg_daily_revenue_outside,
    round((avg_rev_during - avg_rev_outside) / nullif(avg_rev_outside, 0) * 100, 1)       as uplift_pct,
    round((avg_units_during - avg_units_outside) / nullif(avg_units_outside, 0) * 100, 1) as uplift_pct_units
from averaged
