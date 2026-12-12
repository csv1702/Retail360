-- Every key must have exactly one current version (dbt_valid_to is NULL). Returns the keys that break this.
select 'snap_customers' as snapshot_name, customer_id as key_value, count(*) as current_rows
from {{ ref('snap_customers') }}
where dbt_valid_to is null
group by customer_id
having count(*) <> 1

union all

select 'snap_products', product_id, count(*)
from {{ ref('snap_products') }}
where dbt_valid_to is null
group by product_id
having count(*) <> 1
