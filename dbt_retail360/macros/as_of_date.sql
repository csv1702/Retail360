{# "Today" for the data (D3). Returns a SQL date literal such as date '2025-12-31'.
   Pinned with --vars '{as_of_date: "2025-12-31"}', otherwise the latest order_date in stg_orders. #}
{% macro as_of_date() -%}
    {%- set pinned = var('as_of_date', none) -%}
    {%- if pinned is not none -%}
        {%- set d = pinned | string -%}
    {%- elif execute -%}
        {%- set d = run_query('select max(order_date) from ' ~ ref('stg_orders')).columns[0].values()[0] | string -%}
        {%- do log('as_of_date = ' ~ d ~ ' (latest order_date in stg_orders)', info=True) -%}
    {%- else -%}
        {%- set d = '1900-01-01' -%}
    {%- endif -%}
    {{- "date '" ~ d ~ "'" -}}
{%- endmacro %}
