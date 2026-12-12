-- fct_orders.is_repeat_order must give the same customer-months as int_order_metrics.repeat_purchase_flag (D9).
-- Compares the sets of (customer_id, order_month), not only the counts, so equal counts with different months still fail.
with fct as (
    select distinct customer_id, order_month
    from {{ ref('fct_orders') }}
    where is_repeat_order
),

metrics as (
    select customer_id, order_month
    from {{ ref('int_order_metrics') }}
    where repeat_purchase_flag
)

select 'only in fct_orders' as problem, customer_id, order_month
from (select * from fct minus select * from metrics)

union all

select 'only in int_order_metrics', customer_id, order_month
from (select * from metrics minus select * from fct)
