# Retail360 Plan

Built from docs/requirements.md. Checklist IDs in brackets refer to docs/REQUIREMENTS_CHECKLIST.md.
Tag **[YOU]** = a step the user must do themselves in Snowsight (or interactively). Everything else is done by Claude via `snow` CLI / code.
One phase at a time; wait for approval between phases.

## Phase 0 - Foundations (done)
- [x] Snowflake account, key-pair auth, database, schemas, warehouse, roles exist (user-created)
- [x] requirements.md and REQUIREMENTS_CHECKLIST.md created
- [x] Verify `snow` connection works using `.env` settings; confirm role/warehouse/grants as built [4.1, 4.2, 4.3-4.6, 4.7, 4.8, 4.20-4.22]

## Phase 1 - Data model
- [x] Define the 5 entities with columns and types [2.1-2.5]
- [x] Define relationships, primary keys and foreign keys [2.6, 2.8]
- [x] Draw ERD (Mermaid in docs/) [2.7]
- [x] Start data dictionary draft [8.7]
- [x] **[YOU]** Answer decisions D1-D13 in docs/data_model.md section 4: approved recommended defaults 2026-12-11 (data model is final)

## Phase 2 - Data generation (batch 1 and batch 2)
- [x] Seeded, repeatable generator in data_generation/ (pandas, numpy, faker) [3.1-3.5, 3.8, 8.1]
- [x] Distributions: skewed customer spend [3.10]; monthly seasonality/festive peak [3.11]; 5-8% cancelled, 3-5% returned [3.12]; a few products below reorder level and a few high-sales products [3.13]; promotion windows lifting category sales [3.14]
- [x] Write batch 1 CSVs to data/ [3.6]
- [x] Profiling script/report: row counts, nulls, duplicates, value ranges [3.9]
- [x] Batch 2 mode: new orders and order items, plus a few price, loyalty-score, city and email changes [7.4, 7.5] (files produced; loading is Phase 11)

## Phase 3 - Snowflake objects and initial load (done 2026-12-11, except the [YOU] review)
- [x] 01_roles_wh_db.sql: record of roles, warehouse, database, schemas, grants (not executed; documents the manual setup) [4.2-4.8, 4.20-4.22, 8.2]
- [x] 02_file_formats_stage.sql: FF_CSV_RAW and internal stage STG_RETAIL360 with directory table [4.9, 4.10, 4.14, 4.15]
- [x] 03_raw_tables.sql: 5 RAW tables, all VARCHAR plus _source_file, _loaded_at (IF NOT EXISTS) [4.3]
- [ ] **[YOU]** Check 01_roles_wh_db.sql against what you ran by hand; optionally review the stage and tables in Snowsight [4.1]
- [x] Upload batch 1 CSVs to the stage (`snow stage copy`, one command per file) [3.7]
- [x] 04_load_batch1.sql: COPY INTO the 5 RAW tables with _source_file and _loaded_at [4.16]
- [x] 05_verify_raw_load.sql: row counts vs CSV (PASS/FAIL), shape guard, defect counts vs manifest, COPY_HISTORY, credits

## Phase 4 - Load stored procedure and audit (done 2026-12-12)
- [x] Time Travel query and zero-copy clone on one table, with a written note on how they are used in this project [4.23-4.25] (09_time_travel_clone.sql, docs/snowflake_notes.md)
- [x] AUDIT_LOG table (table name, file name, rows loaded, rows rejected, status, load time) [4.13, 4.19] (06_audit_log.sql)
- [x] SP_ load procedure (Snowflake Scripting): loads new files from stage into RAW [4.11, 4.17] (07_sp_load_raw_files.sql)
- [x] Error handling in the procedure [4.18]
- [x] Test the procedure, including a failure case; show AUDIT_LOG output [4.17-4.19] (10_test_setup.sql, 11_test_run.sql, docs/phase4_test_evidence.md)
- [x] One-time backfill of the batch 1 manual loads and real-table smoke test (08_backfill_and_smoke_test.sql)
- [x] Scratch objects dropped (12_cleanup_phase4_scratch.sql)

## Phase 5 - dbt staging
- [ ] dbt project setup, profiles via `.env` (profiles.yml git-ignored), packages.yml with dbt_utils [5.1, 5.2]
- [ ] Layer folders (staging, intermediate, marts, snapshots); sources.yml on RAW tables [5.3, 5.4]
- [ ] Model naming prefixes followed [5.5-5.8]
- [ ] stg_ models for customers, products, orders, order items, promotions [5.9-5.13]
- [ ] Cleaning: data types, casing, null handling, duplicate removal, status values [5.14]

## Phase 6 - dbt intermediate
- [ ] int_customer_ltv [5.15]
- [ ] int_order_metrics [5.16]
- [ ] int_product_stock_status [5.17]
- [ ] int_promotion_performance [5.18]

## Phase 7 - dbt marts
- [ ] dim_customers, dim_products, dim_promotions [5.19-5.21]
- [ ] fct_orders, fct_order_items [5.22, 5.23]
- [ ] Grant ROLE_ANALYST read-only on MARTS and verify [4.22]

## Phase 8 - dbt snapshots
- [ ] snap_ customers: city, email, loyalty score [5.24]
- [ ] snap_ products: price and category [5.25]

## Phase 9 - dbt tests and docs
- [ ] unique, not_null, relationships, accepted_values on key columns [5.26-5.29]
- [ ] At least two custom business-rule tests [5.30]
- [ ] Document models and columns [5.31]
- [ ] `dbt docs generate` [5.32]

## Phase 10 - Streamlit in Snowflake
- [ ] App reading from MARTS [6.1, 6.2]
- [ ] Page: Customer 360 [6.3]
- [ ] Page: Sales and revenue [6.4]
- [ ] Page: Inventory monitoring [6.5]
- [ ] Page: Promotion impact [6.6], including a visible note that seasonal/festive peaks can raise daily averages outside promotion dates (decision D7)
- [ ] Filters: date range, category, loyalty tier, promotion [6.7-6.10]
- [ ] **[YOU]** Create/deploy the Streamlit app in Snowsight (Projects - Streamlit) or confirm CLI deploy works; review it in the browser [6.1, 8.4]
- [ ] Optional: Power BI second view [6.11] (only if user wants it)

## Phase 11 - Automation and batch-2 simulation
- [ ] TSK_ daily task calling the load procedure [4.12, 7.1]
- [ ] **[YOU]** Resume the task / confirm task privileges in Snowsight if needed [7.1]
- [ ] `dbt build` from the command line after each load (models, tests, snapshots) [7.2]
- [ ] Review test results and failures before publishing marts [7.3]
- [ ] Load batch 2 (new orders/items, price and loyalty changes) [7.4, 7.5]
- [ ] Refresh pipeline [7.6]
- [ ] Show snapshots captured the changes [7.7]
- [ ] Check task history and query history [7.8, 7.9]
- [ ] **[YOU]** Read warehouse credits used in Snowsight (Admin - Cost Management) if the role lacks access; note result [7.10]

## Phase 12 - Final documentation
- [ ] ERD finalized [8.5]
- [ ] Project structure doc [8.6]
- [ ] Data dictionary finalized [8.7]
- [ ] README [8.8], including the D7 seasonality caveat for promotion uplift
- [ ] Confirm deliverables: datasets+generator [8.1], Snowflake scripts [8.2], dbt project [8.3], dashboard [8.4]
- [ ] Final pass: every checklist item ticked with "Where implemented:" filled; requirements 1.1-1.7 (scope and metrics) confirmed against delivered KPIs
