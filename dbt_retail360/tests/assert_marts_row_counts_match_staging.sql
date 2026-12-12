-- Reconciliation (a): every mart has exactly as many rows as its staging table (no fan-out, no dropped rows).
-- Returns one row per mismatch.
with counts as (
    select 'dim_customers' as mart, (select count(*) from {{ ref('dim_customers') }}) as mart_rows, (select count(*) from {{ ref('stg_customers') }}) as stg_rows
    union all
    select 'dim_products', (select count(*) from {{ ref('dim_products') }}), (select count(*) from {{ ref('stg_products') }})
    union all
    select 'dim_promotions', (select count(*) from {{ ref('dim_promotions') }}), (select count(*) from {{ ref('stg_promotions') }})
    union all
    select 'fct_orders', (select count(*) from {{ ref('fct_orders') }}), (select count(*) from {{ ref('stg_orders') }})
    union all
    select 'fct_order_items', (select count(*) from {{ ref('fct_order_items') }}), (select count(*) from {{ ref('stg_order_items') }})
)

select * from counts where mart_rows <> stg_rows
