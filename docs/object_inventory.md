# Snowflake object inventory and naming-convention check

Object names only: no account identifier, user name, host or key path. Read from `INFORMATION_SCHEMA` and `SHOW` commands on 2026-12-13 (read-only), after batch 2.
Satisfies the naming rules of requirement 4 (checklist 4.7-4.13) and the dbt prefix rules of requirement 5 (checklist 5.5-5.8).

## Objects

| Kind | Name | Notes |
|---|---|---|
| Database | `RETAIL360` | |
| Schemas | `RAW`, `STAGING`, `INTERMEDIATE`, `MARTS` (+ default `PUBLIC`) | No scratch schema exists |
| Roles | `ROLE_ENGINEER` (read/write), `ROLE_ANALYST` (read-only on MARTS) | `ROLE_ANALYST` is granted to `ROLE_ENGINEER` |
| Warehouse | `WH_RETAIL360` | Standard X-Small, auto-suspend 60 s |
| File format | `RAW.FF_CSV_RAW` | |
| Stage | `RAW.STG_RETAIL360` | Internal named stage with directory table; folders `batch1/`, `batch2/` |
| Stored procedure | `RAW.SP_LOAD_RAW_FILES` | Snowflake Scripting |
| Task | `RAW.TSK_LOAD_RAW_DAILY` | SUSPENDED, `USING CRON 30 6 * * * Asia/Kolkata` |
| Audit table | `RAW.AUDIT_LOG` | Permanent |
| RAW tables | `RAW.CUSTOMERS`, `PRODUCTS`, `ORDERS`, `ORDER_ITEMS`, `PROMOTIONS` | Permanent |
| STAGING tables | `STG_CUSTOMERS`, `STG_PRODUCTS`, `STG_ORDERS`, `STG_ORDER_ITEMS`, `STG_PROMOTIONS` | Transient (dbt default) |
| INTERMEDIATE tables | `INT_CUSTOMER_LTV`, `INT_ORDER_METRICS`, `INT_PRODUCT_STOCK_STATUS`, `INT_PROMOTION_PERFORMANCE` | Transient |
| MARTS tables | `DIM_CUSTOMERS`, `DIM_PRODUCTS`, `DIM_PROMOTIONS`, `FCT_ORDERS`, `FCT_ORDER_ITEMS` | Transient |
| Snapshots | `MARTS.SNAP_CUSTOMERS`, `MARTS.SNAP_PRODUCTS` | **Permanent** (`transient: false`, verified) |
| Backups (zero-copy clones) | `INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP`, `SNAP_PRODUCTS_BASELINE_BACKUP`, `SNAP_CUSTOMERS_POSTBATCH2_BACKUP`, `SNAP_PRODUCTS_POSTBATCH2_BACKUP` | Permanent; analysts cannot read INTERMEDIATE |
| Streamlit app | `MARTS.RETAIL360_DASHBOARD` | Owner `ROLE_ENGINEER`; container runtime; viewer grant to `ROLE_ANALYST` |
| App files | live version of `MARTS.RETAIL360_DASHBOARD` | The 12 app files sit in the app's own versioned location, not in a named stage: `SHOW STAGES IN SCHEMA MARTS` lists none (checked 2026-12-13). `snowflake.yml` names a stage (`STREAMLIT_RETAIL360_STAGE`) that the deploy uses; it does not exist as a separate stage object today |
| Compute pool (account object, system-provided) | `SYSTEM_COMPUTE_POOL_CPU` | Not created by this project; used by the app; suspend after every session |

## Naming-convention compliance (requirement 4 and 5)

| Rule | Object | Complies? |
|---|---|---|
| `ROLE_` for roles | `ROLE_ENGINEER`, `ROLE_ANALYST` | Yes |
| `WH_` for warehouses | `WH_RETAIL360` | Yes |
| `FF_` for file formats | `FF_CSV_RAW` | Yes |
| `STG_` for stages | `STG_RETAIL360` | Yes |
| `SP_` for stored procedures | `SP_LOAD_RAW_FILES` | Yes |
| `TSK_` for tasks | `TSK_LOAD_RAW_DAILY` | Yes |
| `AUDIT_LOG` for the audit table | `RAW.AUDIT_LOG` | Yes |
| `stg_` for staging models | 5 models: `stg_customers`, `stg_products`, `stg_orders`, `stg_order_items`, `stg_promotions` | Yes |
| `int_` for intermediate models | 4 models: `int_customer_ltv`, `int_order_metrics`, `int_product_stock_status`, `int_promotion_performance` | Yes |
| `dim_` / `fct_` for marts | `dim_customers`, `dim_products`, `dim_promotions`, `fct_orders`, `fct_order_items` | Yes |
| `snap_` for snapshots | `snap_customers`, `snap_products` | Yes |
| Required model names (CLAUDE.md list) | all 9 present with exactly those names | Yes |
| Exception: `STG_` prefix collides in spelling with dbt's `stg_` | Snowflake stage `STG_RETAIL360` (a stage) and the tables `STAGING.STG_*` (dbt staging models) share the prefix text | Not a violation: the two rules apply to different kinds of object (stage vs dbt model), and they sit in different schemas (`RAW` vs `STAGING`). Noted so a reader is not confused |
| Exception: the backup tables | `SNAP_*_BASELINE_BACKUP`, `SNAP_*_POSTBATCH2_BACKUP` are not dbt snapshots and are not built by dbt | They start with `SNAP_` only because they are clones of the snapshot tables; requirement 5 says nothing about non-dbt tables. They live in `INTERMEDIATE` and dbt does not touch them |
| Exception: app object | `RETAIL360_DASHBOARD` | The requirements define no prefix for Streamlit apps. The name follows the project name |
| Exception: `SYSTEM_COMPUTE_POOL_CPU` | System-provided account object | Not created or named by this project |
| Exception: `PUBLIC` schema | Default schema Snowflake creates in every database | Empty and unused |
| Exception: Snowflake-generated grants | `ROLE_ANALYST` also holds USAGE on a generated service name and the role `STREAMLIT_VIEWER` | Created by Snowflake when the app grant was run; not named by this project |
