# Retail360 - Claude Instructions

## Source of truth

@docs/requirements.md

Every task must align with this file. If anything in the project (plan, code, a user request, a
convention below) conflicts with it, **flag the conflict to the user first** and do not proceed
until it is resolved. When in doubt, requirements.md wins.

## Working files

- @docs/PLAN.md - phased plan with checkbox tasks
- @docs/PROGRESS.md - Done / Decisions / Next / Issues
- docs/REQUIREMENTS_CHECKLIST.md - every requirement as a checkbox with a "Where implemented:" field

## Session start rule

Always read CLAUDE.md, docs/PLAN.md and docs/PROGRESS.md before doing anything else.

## Project goal and stack

Build the Retail360 retail-analytics data platform end to end: synthetic data -> Snowflake RAW ->
dbt (staging, intermediate, marts, snapshots) -> Streamlit dashboard, automated with Snowflake Tasks.

- Snowflake (trial account), accessed via the `snow` CLI with key-pair auth
- dbt Core + dbt-snowflake + dbt_utils package
- Python (in `.venv`): pandas, numpy, faker for data generation
- Streamlit in Snowflake for the dashboard (reads from MARTS)

Already existing in Snowflake (do not recreate blindly; scripts must still be re-runnable):
database RETAIL360; schemas RAW, STAGING, INTERMEDIATE, MARTS; warehouse WH_RETAIL360
(X-Small, auto-suspend); roles ROLE_ENGINEER (read/write) and ROLE_ANALYST (read-only on MARTS).

## Folder structure

- `docs/` - requirements, checklist, plan, progress, ERD, data dictionary, README material
- `data_generation/` - seeded, repeatable generator scripts (batch 1 and batch 2)
- `data/` - generated CSV files for batch 1 and batch 2 (committed: the datasets are a required deliverable and are small)
- `snowflake/` - numbered SQL scripts (roles/grants, warehouse, database, schemas, file formats, stages, tables, procedures, audit, tasks)
- `dbt_retail360/` - dbt project (staging, intermediate, marts, snapshots, tests, sources.yml, packages.yml)
- `streamlit_app/` - Streamlit in Snowflake app

## Naming conventions (from requirements)

Snowflake objects:
- `ROLE_` roles (e.g. ROLE_ENGINEER, ROLE_ANALYST)
- `WH_` warehouses (e.g. WH_RETAIL360)
- `FF_` file formats
- `STG_` stages
- `SP_` stored procedures
- `TSK_` tasks
- `AUDIT_LOG` the audit table

dbt models:
- `stg_` staging
- `int_` intermediate
- `dim_` and `fct_` marts
- `snap_` snapshots

Required model names: int_customer_ltv, int_order_metrics, int_product_stock_status,
int_promotion_performance, dim_customers, dim_products, dim_promotions, fct_orders, fct_order_items.

## Working rules

- Never hard-code or print credentials. Snowflake credentials come only from the `snow` CLI config
  (`~/.snowflake/config.toml`, connection `retail360`, run SQL with `snow sql -c retail360`) or from `.env`
  (for tools like dbt that need env vars). Never commit `.env`, `*.p8` or `profiles.yml`.
- All SQL scripts must be re-runnable (CREATE OR REPLACE / IF NOT EXISTS).
- SQL files in `snowflake/` are numbered (e.g. `01_...sql`, `02_...sql`) in execution order.
- The data generator is seeded and repeatable, so batch 2 can be produced later.
- One phase at a time. Do not start the next phase without the user's go-ahead.
- Run code after writing it and show the user the output.
- Explain key decisions in simple language.
- Ask the user when a requirement is ambiguous; do not guess.
- Snapshot history cannot be rebuilt. Never run dbt with `--full-refresh` on snapshots (if a full refresh is
  ever needed, add `--exclude resource_type:snapshot`), and never drop, replace or truncate the snapshot tables
  (`snap_customers`, `snap_products`) without asking the user first. Doing so deletes the history.

## Alignment rules

- Before each task, state which requirement(s) it satisfies (use checklist IDs, e.g. 4.17).
- After each task, tick the matching items in docs/REQUIREMENTS_CHECKLIST.md and fill in
  "Where implemented:" with file paths.
- Update docs/PROGRESS.md (Done, Decisions, Next, Issues) and tick tasks in docs/PLAN.md.
- Suggest a git commit message. Do not commit unless the user asks.
