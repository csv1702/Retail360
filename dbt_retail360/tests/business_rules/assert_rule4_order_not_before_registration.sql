{{ config(severity='error', tags=['business_rule', 'custom']) }}
-- Business rule 4 (data_model.md 1.6): a customer cannot order before their registration_date.
-- Returns the failing orders. (Orders whose customer is missing are caught by the relationships test.)
select
    o.order_id,
    o.customer_id,
    o.order_date,
    c.registration_date,
    datediff('day', o.order_date, c.registration_date) as days_early
from {{ ref('stg_orders') }} o
inner join {{ ref('stg_customers') }} c
    on c.customer_id = o.customer_id
where o.order_date < c.registration_date
