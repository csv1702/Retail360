# Requirements traceability

Every requirement in [requirements.md](requirements.md) -> where it is implemented -> the evidence. IDs are those of [REQUIREMENTS_CHECKLIST.md](REQUIREMENTS_CHECKLIST.md).
Paths were checked by script (see "How this was checked" at the end). **State labels:** "after batch 1" = 2024-01-01 to 2025-12-31 data, as of 2025-12-31; "after batch 2" = batch 1 plus the January 2026 refresh, as of 2026-01-31 (the final state).

## Summary

| Section | Items | Status |
|---|---|---|
| 1 Domain and scope | 1.1-1.7 | Delivered; ticked after the KPI map below was proven at mart and query level |
| 2 Data model | 2.1-2.8 | Done |
| 3 Data | 3.1-3.14 | Done |
| 4 Warehouse | 4.1-4.25 | Done |
| 5 dbt | 5.1-5.32 | Done |
| 6 Dashboard | 6.1-6.10 | Done. 6.11 (Power BI) is **optional and out of scope** (see below) |
| 7 Automation | 7.1-7.10 | Done |
| 8 Deliverables | 8.1-8.8 | All done; 8.2, 8.3 and 8.5-8.8 closed in Phase 12 (8.5 once the diagram images existed) |

**Not covered, by decision:** 6.11 Power BI second view. The requirement says "Optional", and requirement 6.1 (the dashboard) is met by Streamlit in Snowflake, so no Power BI work was done. The checklist box stays unticked.

**Owner confirmations received 2026-12-14 (the owner's own statements, not something this document measured):** the dashboard after "Refresh data" matched everything in `batch2_simulation_evidence.md` section 2.4; the app also loaded for ROLE_ANALYST; the compute pool was suspended after the screenshot session. Eight batch 2 screenshots are saved in `docs/screenshots/` (`batch2_01_customer360.png` to `batch2_08_promotion_uplift_table.png`, listed in section 6 below) and the three diagram images exist (`docs/diagrams/`).

**Checklist status (2026-12-14): 114 of 115 items ticked; only 6.11 (optional Power BI) is open.** Dashboard items (1.3-1.7 as shown on pages, 6.1, 6.3-6.10, 8.4) are **owner-confirmed**: the checks in Snowsight are the owner's own statements, supported by the screenshots in `docs/screenshots/`, not measured by Claude. **Still open as a sub-point of 6.1 and 8.4:** no screenshot of the ROLE_ANALYST view exists (`docs/screenshots/batch2_05_analyst_view.png` does not exist; the owner says the app loaded for ROLE_ANALYST). Other open owner items (not checklist items): the git author email before a public push, re-exporting the diagram images after the label changes in `docs/erd.md`. The Task stays SUSPENDED by decision. See `docs/SUBMISSION.md`.

## Section 1: KPI map (requirement 1)

Rule for every revenue figure: Completed orders only (D1), using `net_revenue` / `net_line_revenue` / `net_quantity`. Formulas and grain: [data_model.md](data_model.md) section 3.1.

| # | Metric (requirement 1) | Intermediate model | Mart column(s) | Dashboard page (function in `streamlit_app/common/data_access.py`) | Test or evidence |
|---|---|---|---|---|---|
| 1.3 | LTV | `int_customer_ltv.total_spend` | `dim_customers.total_spend` | Customer 360 (`get_customer_profile`, `get_top_customers`) | `assert_int_customer_ltv_reconciles_to_orders`; `assert_fct_orders_net_revenue_matches_dim_customers`; unit test `test_int_customer_ltv_tiers_and_completed_only`. Top customer 1297: 134,546.18 after batch 1, 138,863.02 after batch 2 |
| 1.3 | Last purchase | `int_customer_ltv.last_purchase_date`, `days_since_last_purchase` | `dim_customers.last_purchase_date`, `days_since_last_purchase` | Customer 360 | Same unit test; not_null/accepted tests in `_intermediate.yml` |
| 1.3 | Loyalty tier | `int_customer_ltv.loyalty_tier` (D2: Bronze 0-39, Silver 40-69, Gold 70-100) | `dim_customers.loyalty_tier` | Customer 360 (`get_tier_distribution`), filter on Sales | accepted_values test; unit test above. Tiers 1194 / 588 / 218 after batch 1 and after batch 2 (36 customers moved, 9 in each direction, so totals are equal) |
| 1.3 | Order history | (staging) | `fct_orders`, `fct_order_items` | Customer 360 (`get_customer_orders`, `get_order_items`) | `assert_marts_row_counts_match_staging`; `streamlit_app/tests/run_queries.py` (queries verified 65/65, after batch 1) |
| 1.4 | Top-selling products | (items rolled up in the query) | `fct_order_items.net_quantity`, `net_line_revenue`, `product_id`; `dim_products.name` | Sales and revenue (`get_top_products`) | `assert_fct_orders_net_revenue_matches_items`. Top by units after batch 1: product 13 (2,854 units) |
| 1.4 | Revenue trend by category and month | (query) | `fct_order_items.category`, `order_month`, `net_line_revenue` | Sales and revenue (`get_revenue_by_category_month`) | Same reconciliation: net revenue orders = items = customers. 7,152,291.73 after batch 1; **7,433,389.45 after batch 2** (batch2_simulation_evidence.md 2.4) |
| 1.5 | Cancellation rate | `int_order_metrics.cancellation_rate` (per customer and month) | `fct_orders.is_cancelled` (overall rate computed in the query over all orders, D8) | Sales and revenue (`get_sales_kpis`) | accepted_range 0-1 tests; unit test `test_int_order_metrics_repeat_flag_and_rates`; `assert_health_cancel_return_shares` (warn). 6.50% after batch 1 and after batch 2 |
| 1.5 | Return rate | `int_order_metrics.return_rate` | `fct_orders.is_returned` | Sales and revenue | Same tests. 4.00% after batch 1 and after batch 2 |
| 1.5 | AOV | `int_customer_ltv.aov` (per customer) | `dim_customers.aov`; overall = `net_revenue` / Completed orders in the query | Sales and revenue, Customer 360 | 319.66 after batch 1; **319.44 after batch 2** |
| 1.5 | Repeat purchase rate | `int_order_metrics.repeat_purchase_flag` (customer x month) | `fct_orders.is_repeat_order`; overall = `dim_customers.order_count` >= 2 / >= 1 (D9) | Sales and revenue (`get_overall_repeat_rate`) | `assert_fct_orders_repeat_months_match_int_order_metrics` (set equality, 10,633 customer-months after batch 1). Overall 85.7% (1,466 / 1,711) after batch 1; **86.0% after batch 2** |
| 1.6 | Low-stock alert | `int_product_stock_status.low_stock_flag` (D5: stock < reorder level) | `dim_products.low_stock_flag`, `stock_quantity`, `reorder_level` | Inventory monitoring (`get_inventory_alerts`) | unit test `test_int_product_stock_status_window_and_flags`. 10 products after batch 1 and after batch 2 (same list as the profile report) |
| 1.6 | High-demand alert | `int_product_stock_status.high_demand_flag` (D4: 30-day units >= 95th percentile, > 0) | `dim_products.high_demand_flag`, `units_sold_last_30d`, `est_days_of_stock_left` | Inventory monitoring | Same unit test. 10 products; all 5 planted hot products flagged; 10 after batch 2 (point in time, as of 2026-01-31) |
| 1.7 | Promotion revenue and units, during vs outside | `int_promotion_performance.revenue_during`, `units_during`, `revenue_outside`, `units_outside` | `dim_promotions` (same columns) | Promotion impact (`get_promotion_uplift`) | unit test `test_int_promotion_performance_uplift_by_hand` |
| 1.7 | Uplift % | `int_promotion_performance.uplift_pct` (D7) | `dim_promotions.uplift_pct` | Promotion impact; item-level numbers via `get_promoted_item_revenue` | After batch 1: 56.1, 51.1, 53.6, 139.2, 41.4, 42.3, 124.1, 54.9 (promotions 1-8, equal to the profile report). **After batch 2** they moved by 0.3 to 2.1 points and promotion 9 is +73.2% (the dbt model and dashboard figure: baseline = all days outside the Home windows over the whole data range, D7). The +89.8% I predicted is the batch 2 profile report's figure, which uses a January-2026-only baseline (explained in batch2_simulation_evidence.md section 3 row A). Seasonality caveat shown on the page |

**Proof level, stated plainly.** Each row is proven at three levels: (1) the model and mart columns exist and are tested (dbt, 254 tests after batch 1; 270 nodes all green after batch 2); (2) the dashboard query for it exists and returns the mart values (`run_queries.py`: 65/65 MATCH, run after batch 1); (3) the page was opened and checked in Snowsight by the owner (Phase 10 checklist passed, as of 2025-12-31 data). The dashboard's **batch 2** values after "Refresh data" were compared by the owner with `batch2_simulation_evidence.md` 2.4 and matched everything (owner's statement, 2026-12-14); the batch 2 screenshots (`docs/screenshots/batch2_01_customer360.png`, `docs/screenshots/batch2_02_sales.png`, `docs/screenshots/batch2_03_inventory.png`, `docs/screenshots/batch2_04_promotion.png`, `docs/screenshots/batch2_05_customer360_tiers_top10.png`, `docs/screenshots/batch2_06_sales_trend_top_products.png`, `docs/screenshots/batch2_07_inventory_alert_tables.png`, `docs/screenshots/batch2_08_promotion_uplift_table.png`) show them (net revenue 7,433,38…, 23,270 Completed orders, AOV 319.44, 6.50% / 4.00%, repeat rate 86.0%, top customer 1297 with 138,863.0…, LOW_STOCK 10, HIGH_DEMAND 10, promotion 9 in the uplift chart). The values in the table above still come from the marts, and `run_queries.py` was not re-run.

## Sections 2-8

Status "Done" means the checklist item is ticked with its "Where implemented" filled. Evidence is the document or test that shows it works.

### 2 Data model

| ID | Requirement | Implemented in | Evidence |
|---|---|---|---|
| 2.1-2.5 | Five entities with the listed columns | `docs/data_model.md` section 1; RAW tables `snowflake/03_raw_tables.sql` | `docs/data_dictionary.md` (columns checked against Snowflake), `data_profile_batch1.md` |
| 2.6, 2.8 | Relationships, primary and foreign keys | `docs/data_model.md` section 2; `dbt_retail360/models/staging/_staging.yml` | unique and relationships tests (`docs/testing.md`) |
| 2.7 | ERD | `docs/erd.md`, `docs/data_model.md` section 2 | Mermaid source in both; exported image `docs/diagrams/erd_source_entities.png` |

### 3 Data

| ID | Requirement | Implemented in | Evidence |
|---|---|---|---|
| 3.1-3.6, 3.8 | Five datasets as CSV, repeatable method | `data_generation/generate_data.py`, `data_generation/config.py`, `data/batch1/`, `data/batch2/` | `docs/data_generation.md`; SHA-256 of all 5 batch 1 CSVs identical in a fresh clone (2026-12-13) |
| 3.7 | Files in a stage | `snowflake/04_load_batch1.sql` | stage listing in `snowflake/05_verify_raw_load.sql` results (`PROGRESS.md` Phase 3) |
| 3.9 | Profile before loading | `data_generation/profile_data.py` | `docs/data_profile_batch1.md` (57/57), `docs/data_profile_batch2.md` (48/48) |
| 3.10-3.14 | Skew, seasonality, 5-8% cancelled, 3-5% returned, stock and hot products, promotion lift | `data_generation/generate_data.py` | Profile reports; custom warn tests `assert_health_*` |

### 4 Warehouse

| ID | Requirement | Implemented in | Evidence |
|---|---|---|---|
| 4.1-4.8, 4.20-4.22 | Database, schemas, naming, warehouse X-Small with auto-suspend, two roles. **4.1 SnowSQL:** the project used the Snowflake CLI (`snow`), the successor to SnowSQL, for the command-line work the assignment calls SnowSQL; SnowSQL itself was not used. Mapping: `snowsql -c <connection> -q "<sql>"` = `snow sql -c retail360 -q "<sql>"`; `snowsql -f file.sql` = `snow sql -c retail360 -f file.sql`; SnowSQL `PUT file @stage` = `snow stage copy file @stage` | `snowflake/00_warehouse_fix_accountadmin.sql`, `snowflake/01_roles_wh_db.sql` (record; owner compared it with what they ran, fine) | `docs/object_inventory.md`; ROLE_ANALYST read-only check in `PROGRESS.md` Phase 7-8; grants re-read 2026-12-13 |
| 4.9, 4.10, 4.14, 4.15 | File format and stage | `snowflake/02_file_formats_stage.sql` | `docs/object_inventory.md` |
| 4.16 | COPY INTO RAW | `snowflake/04_load_batch1.sql` | `snowflake/05_verify_raw_load.sql`: 5/5 row counts PASS, COPY_HISTORY 0 errors |
| 4.11, 4.13, 4.17-4.19 | Procedure, audit table, error handling | `snowflake/06_audit_log.sql`, `snowflake/07_sp_load_raw_files.sql`, `snowflake/08_backfill_and_smoke_test.sql` | `docs/phase4_test_evidence.md` (happy path, repeat run, failure cases); live AUDIT_LOG, 16 rows 2026-12-13 |
| 4.12 | Task | `snowflake/14_task_load_raw_daily.sql` | SHOW TASKS read 2026-12-14: SUSPENDED, `USING CRON 30 6 * * * Asia/Kolkata` (daily 06:30 IST), `CALL RETAIL360.RAW.SP_LOAD_RAW_FILES()` |
| 4.23-4.25 | Time Travel, clone, note | `snowflake/09_time_travel_clone.sql`, `docs/snowflake_notes.md` | `docs/phase4_test_evidence.md` |

### 5 dbt

| ID | Requirement | Implemented in | Evidence |
|---|---|---|---|
| 5.1-5.4 | Project, dbt_utils, layer folders, sources.yml | `dbt_retail360/dbt_project.yml`, `dbt_retail360/packages.yml`, `dbt_retail360/models/staging/_sources.yml` | `dbt parse` passes in a fresh clone (2026-12-13) |
| 5.5-5.14 | Staging models and cleaning | `dbt_retail360/models/staging/` | `docs/testing.md`; staging row counts equal distinct RAW keys |
| 5.15-5.18 | Four intermediate models | `dbt_retail360/models/intermediate/` | 4 unit tests, reconciliation tests; values equal the profile reports |
| 5.19-5.23 | Five marts | `dbt_retail360/models/marts/` | 4 reconciliation tests in `dbt_retail360/tests/` |
| 5.24, 5.25 | Two snapshots | `dbt_retail360/snapshots/_snapshots.yml` | Baseline 2000 / 200 rows; after batch 2 2115 / 230 rows, 0 mismatches (`docs/batch2_simulation_evidence.md` 2.3); fingerprints equal the backups (re-read 2026-12-13) |
| 5.26-5.29 | unique, not_null, relationships, accepted_values | `_staging.yml`, `_intermediate.yml`, `_marts.yml`, `_snapshots.yml` | `docs/testing.md` |
| 5.30 | Two or more custom business-rule tests | `dbt_retail360/tests/business_rules/` (5), `dbt_retail360/tests/data_health/` (2) | `docs/phase9_test_evidence.md`: each fails on a broken clone and returns 0 rows on real data |
| 5.31 | Documentation | descriptions in the yml files, `dbt_retail360/models/overview.md` | `docs/data_dictionary.md --check`: 0 columns without a description |
| 5.32 | dbt docs | `docs/dbt_docs_static.html`, `docs/lineage_graph.png` | Generated 2026-12-12; catalog regenerated 2026-12-13 for the data dictionary |

### 6 Dashboard

| ID | Requirement | Implemented in | Evidence |
|---|---|---|---|
| 6.1, 6.2 | Streamlit in Snowflake reading MARTS | `streamlit_app/` | App object read with SHOW STREAMLITS 2026-12-14; code reads `RETAIL360.MARTS` only; `streamlit_app/tests/run_queries.py` (65/65 MATCH after batch 1, not re-run after batch 2); `docs/dashboard.md`. Rendering owner-confirmed; the ROLE_ANALYST view has no screenshot (open sub-point) |
| 6.3-6.6 | Four pages | `streamlit_app/app_pages/` | **Owner-confirmed.** Owner's Snowsight checklist passed (Phase 10, after batch 1) and the dashboard matched the batch 2 evidence after the refresh (owner's statement); screenshots after batch 1: `docs/screenshots/batch1_01_customer360_filters.png`, `docs/screenshots/batch1_02_customer360_overview.png`, `docs/screenshots/batch1_03_sales_kpis.png`, `docs/screenshots/batch1_04_sales_revenue_trend.png`, `docs/screenshots/batch1_05_sales_top_products.png`, `docs/screenshots/batch1_06_inventory_alerts.png`, `docs/screenshots/batch1_07_promotion_caveat.png`, `docs/screenshots/batch1_08_promotion_uplift.png`; after batch 2: `docs/screenshots/batch2_01_customer360.png`, `docs/screenshots/batch2_02_sales.png`, `docs/screenshots/batch2_03_inventory.png`, `docs/screenshots/batch2_04_promotion.png`, `docs/screenshots/batch2_05_customer360_tiers_top10.png`, `docs/screenshots/batch2_06_sales_trend_top_products.png`, `docs/screenshots/batch2_07_inventory_alert_tables.png`, `docs/screenshots/batch2_08_promotion_uplift_table.png` |
| 6.7-6.10 | Four filters | `streamlit_app/streamlit_app.py` | Same checklist |
| 6.11 | Power BI (optional) | none | Out of scope: optional, and 6.1 is met by Streamlit |

### 7 Automation

| ID | Requirement | Implemented in | Evidence |
|---|---|---|---|
| 7.1 | Scheduled Task | `snowflake/14_task_load_raw_daily.sql` | Scheduled run 03:14:27 on 2026-12-13, `SCHEDULED_FROM = SCHEDULE`, 9 s, SUCCEEDED (loaded batch 2; the schedule was temporarily 2 minutes for that run). **Current state (SHOW TASKS 2026-12-14): SUSPENDED** with the daily 06:30 IST cron, so nothing loads automatically today (`docs/automation.md` section 1) |
| 7.2, 7.3 | `dbt build` after each load, review failures | `scripts/run_pipeline.py` | 22 unit tests for the script incl. a failure fixture (the full `scripts/tests` suite is 34 with the 12 data dictionary tests); first real refresh stopped on 2 failed tests by design (`docs/batch2_simulation_evidence.md` 2.2, 3 row C) |
| 7.4-7.7 | Batch 2, refresh, snapshots capture changes | `data/batch2/`, `snowflake/16_snapshot_backup_postbatch2.sql` | `docs/batch2_simulation_evidence.md` 2.1-2.5 |
| 7.8-7.10 | Task history, query history, credits | `snowflake/15_monitoring.sql` | Owner's ACCOUNT_USAGE results in `docs/automation.md` (about 5.2 credits in total on 2026-12-13; WH_RETAIL360 1.034 for 2026-12-13 read from ACCOUNT_USAGE while the day was still accumulating, 1.416 on a later INFORMATION_SCHEMA read: both right at their time of reading, see the credits note in `docs/automation.md`) |

### 8 Deliverables

| ID | Deliverable | Where |
|---|---|---|
| 8.1 | Datasets and generation method | `data/`, `data_generation/`, `docs/data_generation.md` |
| 8.2 | Snowflake scripts | `snowflake/` with `snowflake/README.md` (run order, role, re-runnable or record only) |
| 8.3 | dbt project | `dbt_retail360/` |
| 8.4 | Dashboard | `streamlit_app/`, `docs/dashboard.md` |
| 8.5 | ERD | `docs/erd.md` (Mermaid source for all three diagrams); images `docs/diagrams/erd_source_entities.png`, `docs/diagrams/layer_flow.png`, `docs/diagrams/marts_star_schema.png` (exported before the Mermaid labels in `docs/erd.md` were shortened on 2026-12-14; re-export pending, some labels in the current images are clipped) |
| 8.6 | Project structure | `docs/project_structure.md` |
| 8.7 | Data dictionary | `docs/data_dictionary.md` (generated by `scripts/build_data_dictionary.py`) |
| 8.8 | README | `README.md` |

## Weakly evidenced or open (listed, not hidden)

1. **Dashboard after batch 2: owner-confirmed (the owner's statement, not measured by me).** `run_queries.py` (65/65) and the first Snowsight checklist ran on the batch 1 state; the batch 2 comparison is the owner's own by-eye check (matched everything) plus eight screenshots. It was not repeated by script, and the ROLE_ANALYST view has no screenshot (the owner says it loaded).
2. **Query verification count.** 65/65 was recorded after batch 1; it was not re-run in Phase 12 (that needs a Snowflake query load and no app code changed, so it was left).
3. **dbt test count after batch 2.** The whole-project `dbt test` total of 254 is from 2026-12-12 (after batch 1). After batch 2 the evidence is the 270-node run (135 + 135, exit 0); nothing was added or removed since.
4. **Time Travel and clone** work only inside the 1-day retention window; the evidence is the Phase 4 run.
5. **`01_roles_wh_db.sql` is a record**, not an executed script; the owner checked it against their manual setup.
6. **Compute pool.** Read as SUSPENDED on 2026-12-13 (before the screenshot session); the owner states it was suspended after the session (2026-12-14). I did not re-read it; the Final checks below do not query Snowflake.

## How this was checked

- Paths: a script extracted every backticked path in this file that contains a slash or a known extension and checked it exists in the repository (result recorded in `docs/SUBMISSION.md`).
- Snowflake facts (Task, grants, counts, fingerprints, object names) were read with read-only `SHOW` and `SELECT` statements on 2026-12-13.
- Figures were taken from the evidence documents named in each row; none was recomputed for this file.
