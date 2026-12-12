{# Trim spaces and turn an empty or blank string into NULL. #}
{% macro blank_to_null(column_name) -%}
    nullif(trim({{ column_name }}), '')
{%- endmacro %}
