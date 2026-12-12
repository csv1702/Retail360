{# First day of the data range. Returns a SQL date literal. Pinned with --vars '{data_start_date: "2024-01-01"}',
   otherwise the earliest order_date in stg_orders. #}
{% macro data_start_date() -%}
    {%- set pinned = var('data_start_date', none) -%}
    {%- if pinned is not none -%}
        {%- set d = pinned | string -%}
    {%- elif execute -%}
        {%- set d = run_query('select min(order_date) from ' ~ ref('stg_orders')).columns[0].values()[0] | string -%}
        {%- do log('data_start_date = ' ~ d ~ ' (earliest order_date in stg_orders)', info=True) -%}
    {%- else -%}
        {%- set d = '1900-01-01' -%}
    {%- endif -%}
    {{- "date '" ~ d ~ "'" -}}
{%- endmacro %}
