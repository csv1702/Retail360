# Retail360 Requirements Checklist

Derived from `requirements.md` (source of truth). Fill in "Where implemented:" as we build.

**Status 2026-12-14: 114 of 115 items ticked. Open: 6.11 (optional Power BI, out of scope). Dashboard items are "owner-confirmed" (Snowsight checks by the owner, not measured by Claude). Still open as a sub-point of 6.1 and 8.4: no screenshot of the ROLE_ANALYST view exists.**

## 1. Define the Domain and Scope

- [x] 1.1 Focus on Retail Analytics: Customers, Orders, Products, Promotions, and Revenue
  - Where implemented: docs/data_model.md section 1 (the five entities) and docs/requirements_traceability.md; scope covered by the five dashboard pages
- [x] 1.2 Identify the business objectives and the metrics behind them
  - Where implemented: docs/data_model.md section 3 (formulas, grain, sources) and the KPI map in docs/requirements_traceability.md (metric -> int_ model -> mart column -> dashboard page -> test); all five KPI groups exist in the marts and on the dashboard (see 1.3-1.7).
- [x] 1.3 Customer 360 view: lifetime value (LTV), last purchase, loyalty tier
  - Where implemented: KPI map in docs/requirements_traceability.md. Mart columns dim_customers.total_spend, last_purchase_date, days_since_last_purchase, loyalty_tier (tiers 1194 / 588 / 218); page Customer 360. dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_01_customer360_filters.png, docs/screenshots/batch1_02_customer360_overview.png, docs/screenshots/batch2_01_customer360.png, docs/screenshots/batch2_05_customer360_tiers_top10.png.
- [x] 1.4 Sales performance: top-selling products, revenue trends by category and month
  - Where implemented: KPI map in docs/requirements_traceability.md. fct_order_items.net_quantity / net_line_revenue by product, category and month; page Sales and revenue. dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_03_sales_kpis.png, docs/screenshots/batch1_04_sales_revenue_trend.png, docs/screenshots/batch1_05_sales_top_products.png, docs/screenshots/batch2_02_sales.png, docs/screenshots/batch2_06_sales_trend_top_products.png.
- [x] 1.5 Order health: cancellation rate, return rate, average order value (AOV), repeat purchase rate
  - Where implemented: KPI map in docs/requirements_traceability.md. int_order_metrics (cancellation_rate, return_rate, repeat_purchase_flag), dim_customers.aov, fct_orders.is_repeat_order; rates 6.50% cancelled / 4.00% returned (live check 2026-12-14); pages Sales and revenue and Customer 360. dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_03_sales_kpis.png, docs/screenshots/batch2_02_sales.png.
- [x] 1.6 Inventory alerts: low-stock and high-demand products
  - Where implemented: KPI map in docs/requirements_traceability.md. int_product_stock_status flags, dim_products.low_stock_flag / high_demand_flag (10 / 10, live check 2026-12-14); page Inventory monitoring (point in time, as of the latest order date). dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_06_inventory_alerts.png, docs/screenshots/batch2_03_inventory.png, docs/screenshots/batch2_07_inventory_alert_tables.png.
- [x] 1.7 Promotion impact: revenue and units sold during vs outside a promotion window
  - Where implemented: KPI map in docs/requirements_traceability.md. int_promotion_performance and dim_promotions (revenue and units during vs outside, uplift_pct under decision D7: baseline = all days outside that category's windows over the whole data range); page Promotion impact. Promotion 9 is +73.2% (whole-range baseline, as the model and dashboard compute it); the batch 2 profile report's +89.8% uses a January-only baseline. dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_07_promotion_caveat.png, docs/screenshots/batch1_08_promotion_uplift.png, docs/screenshots/batch2_04_promotion.png, docs/screenshots/batch2_08_promotion_uplift_table.png.

## 2. Design the Data Model

- [x] 2.1 Entity Customers - customer ID, name, email, city, registration date, loyalty score
  - Where implemented: docs/data_model.md section 1.1 (final, decisions D2, D10-D12 approved)
- [x] 2.2 Entity Products - product ID, name, category, price, stock quantity, reorder level
  - Where implemented: docs/data_model.md section 1.2 (final, decisions D10-D12 approved)
- [x] 2.3 Entity Orders - order ID, customer ID, order date, status (Completed / Cancelled / Returned), order total
  - Where implemented: docs/data_model.md section 1.3 (final, decisions D6, D11 approved)
- [x] 2.4 Entity Order Items - order item ID, order ID, product ID, quantity, unit price, promotion ID (optional)
  - Where implemented: docs/data_model.md section 1.4 (final, decision D6 approved)
- [x] 2.5 Entity Promotions - promotion ID, discount %, applicable category, start date, end date
  - Where implemented: docs/data_model.md section 1.5 (final, decision D6 approved)
- [x] 2.6 Identify the relationships between the entities
  - Where implemented: docs/data_model.md section 2 ("Relationships in words" and join paths)
- [x] 2.7 Create an entity-relationship diagram (ERD) to visualize relationships and dependencies
  - Where implemented: docs/erd.md (three Mermaid diagrams) with exported images docs/diagrams/erd_source_entities.png, docs/diagrams/layer_flow.png, docs/diagrams/marts_star_schema.png; the source-entity ERD is also in docs/data_model.md section 2 [8.5]
- [x] 2.8 Define primary and foreign keys for joins and analytics
  - Where implemented: docs/data_model.md section 1 (PK/FK per entity, join paths in section 2); enforced later by dbt tests [5.26-5.28]

## 3. Generate or Collect Data

- [x] 3.1 Source the Customers dataset
  - Where implemented: data_generation/generate_data.py (+ config.py); output data/batch1/customers.csv; method in docs/data_generation.md
- [x] 3.2 Source the Products dataset
  - Where implemented: data_generation/generate_data.py (+ config.py); output data/batch1/products.csv
- [x] 3.3 Source the Orders dataset
  - Where implemented: data_generation/generate_data.py (+ config.py); output data/batch1/orders.csv
- [x] 3.4 Source the Order Items dataset
  - Where implemented: data_generation/generate_data.py (+ config.py); output data/batch1/order_items.csv
- [x] 3.5 Source the Promotions dataset
  - Where implemented: data_generation/generate_data.py (+ config.py); output data/batch1/promotions.csv
- [x] 3.6 Save the data as CSV files
  - Where implemented: data/batch1/*.csv and data/batch2/*.csv (committed, 2.8 MB)
- [x] 3.7 Place the CSV files in cloud storage or a Snowflake stage
  - Where implemented:  data/batch1/*.csv uploaded to @RETAIL360.RAW.STG_RETAIL360/batch1/ (command in snowflake/04_load_batch1.sql header; 5 files listed in stage and directory table)
- [x] 3.8 Keep the method repeatable (a script or a documented process), so a second batch can be produced later for the refresh simulation
  - Where implemented: data_generation/generate_data.py --batch 1|2, SEED in config.py; byte-identical across two clean runs (SHA-256 verified); docs/data_generation.md
- [x] 3.9 Review the files and profile them before loading (row counts, nulls, duplicates, value ranges)
  - Where implemented: data_generation/profile_data.py; reports docs/data_profile_batch1.md (57/57 checks) and docs/data_profile_batch2.md (48/48 checks)
- [x] 3.10 Spend per customer is skewed (a small share of customers drives most of the revenue)
  - Where implemented: generate_data.py build_customers/build_orders (lognormal propensity); profile: top 20% = 71.6% of Completed revenue (docs/data_profile_batch1.md)
- [x] 3.11 Monthly seasonality in order volume (e.g. festive-season peak)
  - Where implemented: generate_data.py month_quotas + config.MONTH_WEIGHTS; profile: Oct/Nov/Dec = 1.43x/1.58x/1.53x of Jan-Sep mean
- [x] 3.12 About 5-8% cancelled orders and 3-5% returned orders
  - Where implemented: generate_data.py build_orders (exact quotas); profile: Cancelled 6.50%, Returned 4.00% (both batches)
- [x] 3.13 A few products below their reorder level, and a few with unusually high sales
  - Where implemented: generate_data.py build_products; profile: 10 low-stock products, 10 HIGH_DEMAND (D4) incl. all 5 planted hot products
- [x] 3.14 Promotion windows that visibly lift sales for the applicable category
  - Where implemented: generate_data.py build_orders (promotion pick weight, discounted unit_price); profile: lift +41% to +139% in all 8 windows (batch 1). Promotion 9 (batch 2): +73.2% as the dbt model and the dashboard compute it (D7: baseline = every day outside that category's promotion windows over 2024-01-01 to 2026-01-31; seen in MARTS.DIM_PROMOTIONS and reproduced by an independent calculation on 2026-12-14). docs/data_profile_batch2.md shows +89.8% because its baseline is January 2026 only. Both clear the >= +30% target.

## 4. Set Up Data Warehouse

- [x] 4.1 Use Snowflake Snowsight and SnowSQL (a Snowflake trial account is sufficient)
  - Where implemented: Snowflake CLI (`snow`, the successor to SnowSQL) was used for all command-line work; SnowSQL itself was not used. Mapping: `snowsql -c X -q "..."` / `-f file.sql` = `snow sql -c retail360 -q "..."` / `-f file.sql`; SnowSQL `PUT` = `snow stage copy`. Connection `retail360` verified (Phase 0; `SELECT CURRENT_ROLE()` ran as ROLE_ENGINEER on 2026-12-14). Snowsight was used for the account and object setup and for the dashboard review (owner's statement).
- [x] 4.2 Create a database (RETAIL360)
  - Where implemented: Database RETAIL360 exists (read-only check 2026-12-14); created by hand by the owner and recorded in snowflake/01_roles_wh_db.sql (a record of the manual setup, never run by Claude; the owner compared it with what was run: fine)
- [x] 4.3 Schema RAW - original CSV data, loaded as-is
  - Where implemented: Schema RETAIL360.RAW exists (checked 2026-12-14); recorded in snowflake/01_roles_wh_db.sql; 5 RAW tables in snowflake/03_raw_tables.sql, all VARCHAR, loaded as-is (counts 2040 / 202 / 25250 / 60369 / 9 after batch 1, 5/5 PASS in snowflake/05_verify_raw_load.sql; 2155 / 232 / 26260 / 62745 / 10 after batch 2, read 2026-12-14)
- [x] 4.4 Schema STAGING - cleaned and standardized tables
  - Where implemented: Schema RETAIL360.STAGING exists (checked 2026-12-14; 5 stg_ tables); recorded in snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.5 Schema INTERMEDIATE - derived metrics and business logic
  - Where implemented: Schema RETAIL360.INTERMEDIATE exists (checked 2026-12-14; 4 int_ tables plus 4 snapshot backup clones); recorded in snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.6 Schema MARTS - final dimension and fact tables for analytics
  - Where implemented: Schema RETAIL360.MARTS exists (checked 2026-12-14; 5 marts + 2 snapshots); recorded in snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.7 Naming: ROLE_ for roles
  - Where implemented: Roles ROLE_ENGINEER and ROLE_ANALYST exist (SHOW ROLES 2026-12-14); grants recorded in snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.8 Naming: WH_ for warehouses
  - Where implemented: Warehouse WH_RETAIL360 (snowflake/00_warehouse_fix_accountadmin.sql) snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.9 Naming: FF_ for file formats
  - Where implemented: snowflake/02_file_formats_stage.sql (FF_CSV_RAW)
- [x] 4.10 Naming: STG_ for stages
  - Where implemented: snowflake/02_file_formats_stage.sql (STG_RETAIL360)
- [x] 4.11 Naming: SP_ for stored procedures
  - Where implemented: snowflake/07_sp_load_raw_files.sql (RETAIL360.RAW.SP_LOAD_RAW_FILES)
- [x] 4.12 Naming: TSK_ for tasks
  - Where implemented: snowflake/14_task_load_raw_daily.sql (TSK_LOAD_RAW_DAILY)
- [x] 4.13 Naming: AUDIT_LOG for the audit table
  - Where implemented: snowflake/06_audit_log.sql (RETAIL360.RAW.AUDIT_LOG)
- [x] 4.14 Create the file formats
  - Where implemented: snowflake/02_file_formats_stage.sql (FF_CSV_RAW: header row, comma, optional quotes, empty field -> NULL)
- [x] 4.15 Create an external or internal stage
  - Where implemented: snowflake/02_file_formats_stage.sql (internal named stage STG_RETAIL360 with directory table); LIST on 2026-12-14 shows 5 files in batch1/ and 5 in batch2/
- [x] 4.16 Load the datasets into RAW tables using COPY INTO
  - Where implemented: snowflake/04_load_batch1.sql (5 COPY INTO statements, 0 errors); verified by snowflake/05_verify_raw_load.sql (row counts 5/5 PASS)
- [x] 4.17 Stored procedure (Snowflake Scripting) that loads new files from the stage into the RAW tables
  - Where implemented: snowflake/07_sp_load_raw_files.sql; real-table run (no new files) in snowflake/08_backfill_and_smoke_test.sql; happy path and repeat run in snowflake/11_test_run.sql, results in docs/phase4_test_evidence.md
- [x] 4.18 Stored procedure handles errors
  - Where implemented: snowflake/07_sp_load_raw_files.sql (per-file EXCEPTION block, ON_ERROR = SKIP_FILE, parameter check); failure cases tested in snowflake/11_test_run.sql, see docs/phase4_test_evidence.md (c1, c1b, c2, c3, invalid parameter); limits in docs/snowflake_notes.md section 4
- [x] 4.19 Stored procedure records each run in an audit table (table name, file name, rows loaded, rows rejected, status, load time)
  - Where implemented: snowflake/06_audit_log.sql (columns), snowflake/07_sp_load_raw_files.sql (one row per file, NO_NEW_FILES row per empty run), snowflake/08_backfill_and_smoke_test.sql (batch 1 backfill, 5 LOADED_MANUAL rows); full test log in docs/phase4_test_evidence.md
- [x] 4.20 Dedicated virtual warehouse (X-Small, auto-suspend enabled)
  - Where implemented: snowflake/00_warehouse_fix_accountadmin.sql (verified STANDARD, X-Small, auto_suspend 60, auto_resume true) snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.21 At least two roles: one for engineering (read/write)
  - Where implemented: ROLE_ENGINEER: full create/modify on all 4 schemas + USAGE/OPERATE/MODIFY on WH_RETAIL360 (verified); recorded in snowflake/01_roles_wh_db.sql (record of the manual setup)
- [x] 4.22 At least two roles: one for analysts (read-only on MARTS)
  - Where implemented: ROLE_ANALYST: USAGE on database, MARTS and warehouse, SELECT on the 7 MARTS tables (SHOW GRANTS 2026-12-14; no grant on RAW, STAGING or INTERMEDIATE); recorded in snowflake/01_roles_wh_db.sql. Access test Phase 7-8 (2026-12-12): as ROLE_ANALYST with secondary roles off, SELECT works on the 5 marts and 2 snapshots; RAW, STAGING and INTERMEDIATE, DELETE and CREATE TABLE in MARTS are denied. No grant was changed for the tables.
- [x] 4.23 Run a Time Travel query on one table
  - Where implemented: snowflake/09_time_travel_clone.sql (BEFORE(STATEMENT) and AT(TIMESTAMP) on a clone of RAW.PRODUCTS); output in docs/phase4_test_evidence.md
- [x] 4.24 Run a zero-copy clone on one table
  - Where implemented: snowflake/09_time_travel_clone.sql (CREATE TABLE ... CLONE RAW.PRODUCTS, restore clone, diverging clone); output in docs/phase4_test_evidence.md
- [x] 4.25 Note how you would use Time Travel and zero-copy clone in this project
  - Where implemented: docs/snowflake_notes.md sections 1-3

## 5. Implement ELT Transformations Using dbt

- [x] 5.1 Build the dbt project
  - Where implemented: dbt_retail360/dbt_project.yml, dbt_retail360/profiles.yml.example (real profiles.yml lives in the user .dbt folder, git-ignored); dbt debug OK, dbt build --select staging 60/60 pass (2026-12-12)
- [x] 5.2 Use the dbt_utils package for common tests and helper macros
  - Where implemented: dbt_retail360/packages.yml (dbt_utils 1.3.0, installed by dbt deps); used in dbt_retail360/models/staging/_staging.yml (accepted_range, expression_is_true)
- [x] 5.3 Organise the project into folders for each layer (staging, intermediate, marts, snapshots)
  - Where implemented: dbt_retail360/models/staging/, models/intermediate/, models/marts/ and snapshots/ (_snapshots.yml); schema names via dbt_retail360/macros/generate_schema_name.sql
- [x] 5.4 sources.yml pointing to the RAW tables
  - Where implemented: dbt_retail360/models/staging/_sources.yml (source raw, 5 tables, loaded_at_field _loaded_at)
- [x] 5.5 Naming: stg_ prefix for staging models
  - Where implemented: dbt_retail360/models/staging/stg_customers.sql, stg_products.sql, stg_orders.sql, stg_order_items.sql, stg_promotions.sql
- [x] 5.6 Naming: int_ prefix for intermediate models
  - Where implemented: dbt_retail360/models/intermediate/int_customer_ltv.sql, int_order_metrics.sql, int_product_stock_status.sql, int_promotion_performance.sql
- [x] 5.7 Naming: dim_ and fct_ prefixes for marts models
  - Where implemented: dim_ and fct_ models in dbt_retail360/models/marts/ (dim_customers, dim_products, dim_promotions, fct_orders, fct_order_items)
- [x] 5.8 Naming: snap_ prefix for snapshots
  - Where implemented: dbt_retail360/snapshots/_snapshots.yml (snap_customers, snap_products)
- [x] 5.9 Staging: clean and standardize customers
  - Where implemented: dbt_retail360/models/staging/stg_customers.sql; unit test in models/staging/_staging_unit_tests.yml
- [x] 5.10 Staging: clean and standardize products
  - Where implemented: dbt_retail360/models/staging/stg_products.sql
- [x] 5.11 Staging: clean and standardize orders
  - Where implemented: dbt_retail360/models/staging/stg_orders.sql
- [x] 5.12 Staging: clean and standardize order items
  - Where implemented: dbt_retail360/models/staging/stg_order_items.sql
- [x] 5.13 Staging: clean and standardize promotions
  - Where implemented: dbt_retail360/models/staging/stg_promotions.sql
- [x] 5.14 Staging cleaning covers data types, casing, null handling, duplicate removal, status values
  - Where implemented: the five stg_ models (TRY_CAST/TRY_TO_DATE, TRIM/INITCAP/LOWER, macros/blank_to_null.sql, ROW_NUMBER de-duplication); row-loss guards in dbt_retail360/tests/assert_stg_*_no_dropped_keys.sql and assert_stg_order_items_promotion_cast.sql
- [x] 5.15 int_customer_ltv: total spend, order count, AOV, last purchase date, days since last purchase, loyalty tier (e.g. Bronze / Silver / Gold)
  - Where implemented: dbt_retail360/models/intermediate/int_customer_ltv.sql; tests and docs in _intermediate.yml; unit test in _intermediate_unit_tests.yml; tests/assert_int_customer_ltv_reconciles_to_orders.sql
- [x] 5.16 int_order_metrics: per customer and per month - total, cancelled and returned orders, cancellation rate, return rate, repeat purchase flag
  - Where implemented: dbt_retail360/models/intermediate/int_order_metrics.sql; tests and docs in _intermediate.yml; unit test in _intermediate_unit_tests.yml
- [x] 5.17 int_product_stock_status: units sold in the last 30 days, estimated days of stock left, LOW_STOCK and HIGH_DEMAND flags
  - Where implemented: dbt_retail360/models/intermediate/int_product_stock_status.sql; tests and docs in _intermediate.yml; unit test in _intermediate_unit_tests.yml
- [x] 5.18 int_promotion_performance: revenue and units during vs outside the promotion window, uplift %
  - Where implemented: dbt_retail360/models/intermediate/int_promotion_performance.sql (dbt_utils.date_spine, macros/as_of_date.sql, macros/data_start_date.sql); tests and docs in _intermediate.yml; unit test in _intermediate_unit_tests.yml
- [x] 5.19 Marts: dim_customers
  - Where implemented: dbt_retail360/models/marts/dim_customers.sql
- [x] 5.20 Marts: dim_products
  - Where implemented: dbt_retail360/models/marts/dim_products.sql
- [x] 5.21 Marts: dim_promotions
  - Where implemented: dbt_retail360/models/marts/dim_promotions.sql
- [x] 5.22 Marts: fct_orders
  - Where implemented: dbt_retail360/models/marts/fct_orders.sql (includes is_repeat_order, net_revenue)
- [x] 5.23 Marts: fct_order_items
  - Where implemented: dbt_retail360/models/marts/fct_order_items.sql (includes net_line_revenue, net_quantity)
- [x] 5.24 Snapshot - Customers: city, email, loyalty score changes
  - Where implemented: dbt_retail360/snapshots/_snapshots.yml snap_customers (strategy check on city, email, loyalty_score, table MARTS.SNAP_CUSTOMERS). Baseline 2000 rows; after batch 2: 2115 versions, 115 closed, 2000 current (live read 2026-12-14; e.g. customer 20 loyalty_score 76 -> 66). Evidence: docs/batch2_simulation_evidence.md 2.3 [7.7]
- [x] 5.25 Snapshot - Products: price and category changes
  - Where implemented: dbt_retail360/snapshots/_snapshots.yml snap_products (strategy check on price, category, table MARTS.SNAP_PRODUCTS). Baseline 200 rows; after batch 2: 230 versions, 30 closed, 200 current (live read 2026-12-14; e.g. product 2 price 46.43 -> 49.53). Evidence: docs/batch2_simulation_evidence.md 2.3 [7.7]
- [x] 5.26 dbt test: unique on key columns
  - Where implemented: unique tests on the key columns of every layer: dbt_retail360/models/staging/_staging.yml, models/intermediate/_intermediate.yml, models/marts/_marts.yml, snapshots/_snapshots.yml (15 `unique` entries in the YAML on 2026-12-14). dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). docs/testing.md
- [x] 5.27 dbt test: not_null on key columns
  - Where implemented: not_null tests on keys and required columns in the same four YAML files (124 `not_null` entries on 2026-12-14). dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). docs/testing.md
- [x] 5.28 dbt test: relationships on key columns
  - Where implemented: relationships tests in the same YAML files: orders -> customers, order_items -> orders / products / promotions, each int_ key -> its stg_ model, marts to staging (13 `relationships` entries on 2026-12-14). dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). docs/testing.md
- [x] 5.29 dbt test: accepted_values on key columns
  - Where implemented: accepted_values tests in the same YAML files: order status, category, applicable_category, loyalty_tier, repeat / low-stock / high-demand flags (16 `accepted_values` entries on 2026-12-14). dbt test re-run 2026-12-14: 254/254 pass (249 data tests + 5 unit tests, 0 warn, 0 error). docs/testing.md
- [x] 5.30 At least two custom business-rule tests
  - Where implemented: dbt_retail360/tests/business_rules/ (rules 1, 2, 3, 4, 6; rule 5 covered by staging tests in models/staging/_staging.yml) and dbt_retail360/tests/data_health/ (2 warn checks); descriptions in dbt_retail360/tests/_custom_tests.yml; proof each can fail: docs/phase9_test_evidence.md; overview: docs/testing.md
- [x] 5.31 Document models and columns
  - Where implemented: descriptions on every source, source column, model, snapshot and column in dbt_retail360/models/staging/_sources.yml, _staging.yml, models/intermediate/_intermediate.yml, models/marts/_marts.yml, snapshots/_snapshots.yml (0 missing, checked from manifest.json); dbt_retail360/models/overview.md (docs home page); dbt_retail360/models/exposures.yml (planned dashboard)
- [x] 5.32 Generate the dbt docs
  - Where implemented: `dbt docs generate` and `--static` run on 2026-12-12; static single-file copy docs/dbt_docs_static.html (3.6 MB); serve locally with `dbt docs serve` (see docs/testing.md)

## 6. Analytics and Visualization

- [x] 6.1 Build the dashboard as a Streamlit app inside Snowflake (Snowsight - Projects - Streamlit)
  - Where implemented: streamlit_app/snowflake.yml, streamlit_app/streamlit_app.py; app RETAIL360.MARTS.RETAIL360_DASHBOARD exists (SHOW STREAMLITS 2026-12-14: owner ROLE_ENGINEER, query warehouse WH_RETAIL360; container runtime on the system compute pool); docs/dashboard.md. Deployed 2026-12-12; dashboard queries verified 65/65 (streamlit_app/tests/run_queries.py, run after batch 1, not re-run after batch 2). Rendering is owner-confirmed (see 6.3-6.6). ROLE_ANALYST view: the app loaded for ROLE_ANALYST (owner's statement); no screenshot of that view exists, so that point is still open.
- [x] 6.2 Dashboard reads from the MARTS schema
  - Where implemented: streamlit_app/common/data_access.py (SCHEMA = RETAIL360.MARTS; five MARTS tables, SELECT only, no SELECT *, read 2026-12-14); enforced by streamlit_app/tests/run_queries.py (static checks PASS); docs/dashboard.md. Note: the app runs with its owner's rights (ROLE_ENGINEER), so MARTS-only is enforced by code, not by Snowflake (README, Known limitations).
- [x] 6.3 Page Customer 360: LTV, last purchase, loyalty tier, order history
  - Where implemented: streamlit_app/app_pages/customer_360.py (LTV, last purchase, days since, tier, order history, order drill-down, tier overview, top customers). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_01_customer360_filters.png, docs/screenshots/batch1_02_customer360_overview.png, docs/screenshots/batch2_01_customer360.png, docs/screenshots/batch2_05_customer360_tiers_top10.png.
- [x] 6.4 Page Sales and revenue: top products, revenue trend by category and month, AOV
  - Where implemented: streamlit_app/app_pages/sales_and_revenue.py (KPIs incl. AOV, revenue by category and month, top products by units and revenue, monthly volume). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_03_sales_kpis.png, docs/screenshots/batch1_04_sales_revenue_trend.png, docs/screenshots/batch1_05_sales_top_products.png, docs/screenshots/batch2_02_sales.png, docs/screenshots/batch2_06_sales_trend_top_products.png.
- [x] 6.5 Page Inventory monitoring: low-stock and high-demand alerts
  - Where implemented: streamlit_app/app_pages/inventory_monitoring.py (LOW_STOCK, HIGH_DEMAND, urgent, days of stock left, as-of date). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_06_inventory_alerts.png, docs/screenshots/batch2_03_inventory.png, docs/screenshots/batch2_07_inventory_alert_tables.png.
- [x] 6.6 Page Promotion impact: uplift by promotion and category
  - Where implemented: streamlit_app/app_pages/promotion_impact.py (uplift by promotion and category, during vs outside, item-level revenue, D7 seasonality note). Promotion 9 shows +73.2% (whole-range baseline, D7). Dashboard: owner-confirmed in Snowsight after batch 1 (as of 2025-12-31) and again after the batch 2 refresh (as of 2026-01-31; owner's statement 2026-12-14: matched docs/batch2_simulation_evidence.md 2.4). Screenshots: docs/screenshots/batch1_07_promotion_caveat.png, docs/screenshots/batch1_08_promotion_uplift.png, docs/screenshots/batch2_04_promotion.png, docs/screenshots/batch2_08_promotion_uplift_table.png.
- [x] 6.7 Interactive filter: date range
  - Where implemented: streamlit_app/streamlit_app.py sidebar date range (st.date_input; defaults from the data; per-page applicability in each page's filter box). Owner-confirmed; sidebar visible in docs/screenshots/batch1_01_customer360_filters.png and docs/screenshots/batch2_01_customer360.png.
- [x] 6.8 Interactive filter: product category
  - Where implemented: streamlit_app/streamlit_app.py sidebar category multiselect; streamlit_app/common/data_access.py. Owner-confirmed; sidebar visible in docs/screenshots/batch1_01_customer360_filters.png and docs/screenshots/batch2_01_customer360.png.
- [x] 6.9 Interactive filter: loyalty tier
  - Where implemented: streamlit_app/streamlit_app.py sidebar loyalty tier multiselect; streamlit_app/common/data_access.py. Owner-confirmed; sidebar visible in docs/screenshots/batch1_01_customer360_filters.png and docs/screenshots/batch2_01_customer360.png.
- [x] 6.10 Interactive filter: promotion
  - Where implemented: streamlit_app/streamlit_app.py sidebar promotion select; streamlit_app/common/data_access.py. Owner-confirmed; sidebar visible in docs/screenshots/batch1_01_customer360_filters.png and docs/screenshots/batch2_01_customer360.png.
- [ ] 6.11 (Optional) Connect Power BI to the MARTS schema for a second view of the same KPIs
  - Where implemented:

## 7. Automation

- [x] 7.1 Schedule the data refresh in Snowflake using Tasks (e.g. a daily task that calls the load stored procedure to bring newly arrived files into RAW)
  - Where implemented: snowflake/14_task_load_raw_daily.sql, docs/automation.md section 1. Current state (SHOW TASKS, read 2026-12-14): TSK_LOAD_RAW_DAILY is SUSPENDED, schedule `USING CRON 30 6 * * * Asia/Kolkata` (daily 06:30 IST), warehouse WH_RETAIL360, statement `CALL RETAIL360.RAW.SP_LOAD_RAW_FILES()`, last suspended 2026-12-13 03:15:22 (-08:00). Kept suspended by the owner's decision, so nothing loads automatically today. Proof it works: TASK_HISTORY shows a SUCCEEDED run with SCHEDULED_FROM = SCHEDULE at 03:14:27 on 2026-12-13 (9 s, it loaded batch 2; the schedule was temporarily set to 2 minutes for that run and restored) and a SUCCEEDED manual run (EXECUTE TASK) at 02:20:14.
- [x] 7.2 After each load, run dbt build from the command line (models, tests and snapshots together)
  - Where implemented: scripts/run_pipeline.py (two dbt build passes = 270 nodes, same set as one full build), docs/automation.md section 2. Run 3 times on current data, all green, snapshots unchanged
- [x] 7.3 Review the test results and any failed tests before publishing the marts
  - Where implemented: scripts/run_pipeline.py (summary table, failed/skipped list, exit codes, pass 2 only after a clean pass 1), scripts/tests/ (failure-path proof), docs/automation.md section 2-3. Known weak spot (mart-level test failing after the mart is built) documented
- [x] 7.4 Simulate an update: load a second batch containing new orders and order items
  - Where implemented: data/batch2/orders.csv + order_items.csv (1,000 orders, Jan 2026) uploaded to the stage and loaded by a scheduled run of TSK_LOAD_RAW_DAILY (03:14:27, SCHEDULED_FROM = SCHEDULE) calling SP_LOAD_RAW_FILES; AUDIT_LOG 5 x LOADED (115/30/1010/2376/1 rows, 0 rejected). Evidence: docs/batch2_simulation_evidence.md sections 2.1, 2.4; docs/automation.md (Scheduled-run evidence)
- [x] 7.5 Second batch also includes a few price and loyalty-score changes
  - Where implemented: data/batch2/products.csv (30 price changes), customers.csv (100 loyalty-score, 10 city, 5 email changes), loaded in the same run. Evidence: docs/batch2_simulation_evidence.md section 2.3
- [x] 7.6 Refresh the pipeline after the second batch
  - Where implemented: scripts/run_pipeline.py (two dbt passes, --indirect-selection cautious); pass 1 and pass 2 run separately, then a full idempotency run: 270 nodes, none twice, exit 0. Evidence: docs/batch2_simulation_evidence.md sections 2.2, 2.5, 3
- [x] 7.7 Show that the snapshots captured the changes
  - Where implemented: marts snapshots snap_customers (2115 rows, 115 closed) and snap_products (230 rows, 30 closed); version chain 0 gaps, reconciliation against the batch 1 and 2 rows 0 mismatches; post-batch-2 backups snowflake/16_snapshot_backup_postbatch2.sql. Evidence: docs/batch2_simulation_evidence.md section 2.3
- [x] 7.8 Monitor the pipeline: check task history
  - Where implemented: snowflake/15_monitoring.sql sections A and D (SCHEDULED_FROM added). Task history read as ROLE_ENGINEER and by the owner from ACCOUNT_USAGE: 2 runs SUCCEEDED, 02:20:14 manual (EXECUTE TASK, 3 s) and 03:14:27 scheduled (SCHEDULE, 9 s). Owner's ACCOUNT_USAGE re-run with SCHEDULED_FROM: 03:14:27 (9 s) SCHEDULE, 02:20:14 (3 s) EXECUTE_TASK (ACCOUNT_USAGE spells it with an underscore, INFORMATION_SCHEMA with a space), no errors. Evidence: docs/automation.md (Scheduled-run evidence, Monitoring final numbers)
- [x] 7.9 Monitor the pipeline: check query history
  - Where implemented: snowflake/15_monitoring.sql section B, run as ROLE_ENGINEER after batch 2: 5 COPY statements 0.5-0.7 s, scheduled CALL 7.8 s, about 1,900 dbt statements in 2 hours, none failed. Evidence: docs/automation.md (Monitoring final numbers)
- [x] 7.10 Note the warehouse credits used
  - Where implemented: snowflake/15_monitoring.sql sections C and D; owner's ACCOUNT_USAGE results recorded in docs/automation.md: WH_RETAIL360 1.110 (Dec 12) and 1.034 (Dec 13, read after batch 2 while the day was still accumulating), all services about 5.2 credits, compute pool 0.867 on Dec 13. A live INFORMATION_SCHEMA read on 2026-12-14 shows 1.416 for Dec 13; both are right at their time of reading (docs/automation.md, credits note). Runbook rule: suspend the compute pool after every dashboard session

## 8. Project Deliverables

- [x] 8.1 Datasets - Customers, Products, Orders, Order Items, Promotions, with the script or method used to generate them
  - Where implemented: data/batch1/, data/batch2/ + data_generation/ (config.py, generate_data.py, profile_data.py) + docs/data_generation.md
- [x] 8.2 Snowflake Scripts - roles and grants, warehouse, database, schemas, file formats, stages, tables, stored procedures, audit table, and tasks
  - Where implemented: snowflake/00_ to 16_ with snowflake/README.md (run order, role, record only or re-runnable); docs/object_inventory.md (names and naming check)
- [x] 8.3 dbt Project - staging, intermediate, marts, snapshots, tests, sources and packages
  - Where implemented: dbt_retail360/ (models, snapshots, tests, macros, sources, packages); docs/testing.md, docs/dbt_docs_static.html; 270 nodes pass after batch 2
- [x] 8.4 Dashboards - Streamlit in Snowflake app showing the key KPIs with interactive filters
  - Where implemented: streamlit_app/ (deployed app: SHOW STREAMLITS 2026-12-14), docs/dashboard.md, four pages and four sidebar filters in code (verified 2026-12-14). Rendering is owner-confirmed (Snowsight after batch 1; after the batch 2 refresh it matched docs/batch2_simulation_evidence.md 2.4, owner's statement 2026-12-14). Screenshots: docs/screenshots/batch1_01..08 (after batch 1) and docs/screenshots/batch2_01_customer360.png to batch2_08_promotion_uplift_table.png (after batch 2, as-of 2026-01-31). ROLE_ANALYST view: the app loaded for ROLE_ANALYST (owner's statement); no screenshot of that view exists, so that point is still open.
- [x] 8.5 Documentation: ERD
  - Where implemented: docs/erd.md (Mermaid source for the source entities, layer flow and marts star schema) and the exported images docs/diagrams/erd_source_entities.png, docs/diagrams/layer_flow.png, docs/diagrams/marts_star_schema.png (all three exist; the exporter clipped the last character of some labels, kept as exported, the Mermaid source is exact); docs/data_model.md section 2
- [x] 8.6 Documentation: project structure
  - Where implemented: docs/project_structure.md (annotated tree); snowflake/README.md
- [x] 8.7 Documentation: data dictionary
  - Where implemented: docs/data_dictionary.md, generated by scripts/build_data_dictionary.py (21 dbt objects / 206 columns + 5 hand-maintained tables / 59 columns; `--check` reported 0 problems on 2026-12-14); KPI definitions in docs/data_model.md section 3
- [x] 8.8 Documentation: README
  - Where implemented: README.md (setup, run, batch 2, tests, results labelled by batch state, decisions D1-D13, limitations, cost, security notes)
