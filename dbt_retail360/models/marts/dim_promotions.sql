-- dim_promotions: one row per promotion, with its performance (computed over the whole data range, D7).
select
    p.promotion_id,
    'Promo ' || p.promotion_id || ' - ' || p.applicable_category || ' ' || p.discount_pct::number(5, 0) || '% ('
        || to_char(p.start_date, 'YYYY-MM-DD') || ' to ' || to_char(p.end_date, 'YYYY-MM-DD') || ')'  as promotion_label,
    p.discount_pct,
    p.applicable_category,
    p.start_date,
    p.end_date,
    f.revenue_during,
    f.units_during,
    f.revenue_outside,
    f.units_outside,
    f.days_during,
    f.days_outside,
    f.avg_daily_revenue_during,
    f.avg_daily_revenue_outside,
    f.uplift_pct,
    f.uplift_pct_units
from {{ ref('stg_promotions') }} p
left join {{ ref('int_promotion_performance') }} f
    on f.promotion_id = p.promotion_id
