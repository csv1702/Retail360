{#
  By default dbt names a schema "<target schema>_<custom schema>". Our target schema is STAGING and the
  staging folder asks for STAGING, so dbt would create STAGING_STAGING. This override uses the custom
  schema name exactly as written (STAGING, INTERMEDIATE, MARTS) and falls back to the target schema.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
