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
- [x] **[YOU]** 01_roles_wh_db.sql compared with what was run by hand: fine (owner's statement, Phase 12) [4.1]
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

## Phase 5 - dbt staging (done 2026-12-12)
- [x] dbt project setup, profiles.yml in the user .dbt folder (git-ignored, created by user), profiles.yml.example, packages.yml with dbt_utils 1.3.0 [5.1, 5.2]
- [x] Layer folders (staging, intermediate, marts, snapshots); sources.yml on RAW tables [5.3, 5.4]
- [x] Model naming prefixes followed [5.5-5.8] (stg_, int_, dim_/fct_ and snap_ all in place)
- [x] stg_ models for customers, products, orders, order items, promotions [5.9-5.13]
- [x] Cleaning: data types, casing, null handling, duplicate removal, status values [5.14]
- [x] Staging generic tests, 5 row-loss guard tests, promotion_id cast guard, unit test for stg_customers (dbt build --select staging: 60/60 pass)

## Phase 6 - dbt intermediate (done 2026-12-12)
- [x] data_model.md 3.2 updated (days_during, days_outside) and 3.3 variables note added before coding
- [x] dbt vars and macros as_of_date(), data_start_date() [D2-D4]
- [x] int_customer_ltv [5.15]
- [x] int_order_metrics [5.16]
- [x] int_product_stock_status [5.17]
- [x] int_promotion_performance [5.18]
- [x] Intermediate tests, 2 reconciliation tests, 4 unit tests (dbt build --select intermediate: 67/67 pass); pinned-vars rerun gives identical tables

## Phase 7 - dbt marts (done 2026-12-12, built together with Phase 8)
- [x] dim_customers, dim_products, dim_promotions [5.19-5.21]
- [x] fct_orders (with is_repeat_order), fct_order_items [5.22, 5.23]
- [x] ROLE_ANALYST read-only on MARTS verified; no grant was changed (the existing future grants cover the new tables) [4.22]
- [x] Naming prefixes dim_ / fct_ [5.7]; marts part of the key tests [5.26-5.29]; spec in docs/data_model.md 3.5

## Phase 8 - dbt snapshots (done 2026-12-12)
- [x] snap_customers: city, email, loyalty score [5.24] (baseline 2000 rows)
- [x] snap_products: price and category [5.25] (baseline 200 rows)
- [x] snap_ prefix [5.8]; snapshots in MARTS, permanent tables (transient: false verified)
- [x] Showing the snapshots capture batch 2 changes was done in Phase 11 [7.7] (docs/batch2_simulation_evidence.md 2.3)

## Phase 9 - dbt tests and docs (done 2026-12-12, scratch cleanup pending the user's OK)
- [x] unique, not_null, relationships, accepted_values on key columns, all layers reviewed [5.26-5.29] (docs/testing.md)
- [x] Custom business-rule tests: rules 1, 2, 3, 4, 6 (rule 5 covered by staging tests) plus 2 warn data-health checks [5.30] (tests/business_rules, tests/data_health)
- [x] Proof each custom test can fail on a broken clone, 0 rows on real data (docs/phase9_test_evidence.md)
- [x] Document models and columns: 0 missing descriptions, overview.md, exposures.yml (planned dashboard) [5.31]
- [x] `dbt docs generate` and `--static` saved as docs/dbt_docs_static.html [5.32]
- [x] Whole-project `dbt test`: 254/254 pass (docs/testing.md)
- [x] Snapshot baseline backups in INTERMEDIATE, fingerprints match Phase 7-8 (snowflake/13_snapshot_backup.sql, docs/snowflake_notes.md section 5)
- [x] Scratch schemas SCRATCH_P9 and SCRATCH_P9T dropped on 2026-12-12 at 06:27 after the user's approval at the end of Phase 9 (per query history; verified gone 2026-12-13); lineage graph screenshot saved as docs/lineage_graph.png

## Phase 10 - Streamlit in Snowflake (built and deployed 2026-12-12; the in-app review in Snowsight is [YOU])
- [x] App reading from MARTS [6.1, 6.2]
- [x] Page: Customer 360 [6.3]
- [x] Page: Sales and revenue [6.4]
- [x] Page: Inventory monitoring [6.5]
- [x] Page: Promotion impact [6.6], including a visible note that seasonal/festive peaks can raise daily averages outside promotion dates (decision D7)
- [x] Filters: date range, category, loyalty tier, promotion [6.7-6.10]
- [x] CLI deploy works (ends with a cosmetic host-format error, see docs/dashboard.md); grant USAGE to ROLE_ANALYST run. Runtime is the CONTAINER runtime (system compute pool, Streamlit 1.66.1), not the warehouse runtime planned; installs from pyproject.toml; cost to be checked in Cost Management. Lesson: never deploy with --prune unless every needed file is in the artifacts list
- [x] **[YOU]** Snowsight checklist (all four pages, filters, Refresh data, notes) passed after batch 1 (owner's statement, Phase 12); after the batch 2 refresh the dashboard matched everything and loaded for ROLE_ANALYST (owner's statement, 2026-12-14) [6.1, 8.4]
- [ ] Optional: Power BI second view [6.11] (only if user wants it)
- Notes for this phase (from the Phase 7-8 design, approved 2026-12-12; details in docs/data_model.md 3.5):
  - Promotion impact page: show the D7 seasonality note; say that uplift is computed over the WHOLE data range (the date filter only selects which promotions are listed); label numbers built from `promotion_id` / `is_promoted` as item-level (they can differ from uplift, which uses dates and category).
  - Inventory page: say it is a point-in-time view as of `as_of_date`; the date filter does not apply.
  - All pages: loyalty tier, city and category are CURRENT values (old orders appear under the current tier or category); history is in snap_customers and snap_products.
  - Revenue: always use `net_revenue` / `net_line_revenue` / `net_quantity` (Completed only), never `order_total` or `line_total`, and never `dim_products.current_price` x quantity.
  - Repeat purchase: per month from `fct_orders.is_repeat_order`; overall rate from `dim_customers.order_count` (>= 2 / >= 1).

## Phase 11 - Automation and batch-2 simulation
### Part A - automation (done 2026-12-13, no batch 2, no data changed)
- [x] TSK_LOAD_RAW_DAILY created SUSPENDED, run manually once [4.12, 7.1] (snowflake/14)
- [x] **[YOU]** GRANT EXECUTE TASK ON ACCOUNT run by the user [7.1]
- [x] **[YOU]** Decision: the Task stays SUSPENDED with its original cron (owner, Phase 12) [7.1]
- [x] scripts/run_pipeline.py: load, two-pass dbt build, summary, exit codes, redacted log [7.2, 7.3]
- [x] Proofs: Task run, 3 pipeline runs, fingerprints unchanged, failure fixture, node coverage 270 = 137 + 133 [7.2, 7.3]
- [x] docs/automation.md, snowflake/15_monitoring.sql [7.8-7.10 partly]
- [x] **[YOU]** ACCOUNT_USAGE queries run and recorded (see Part B) [7.8, 7.10]
### Part B - batch 2 (done 2026-12-13)
- [x] Load batch 2 (new orders/items, price and loyalty changes) by a genuinely scheduled Task run [7.4, 7.5] (docs/batch2_simulation_evidence.md 2.1)
- [x] Refresh pipeline: pass 1 and pass 2 run separately, then a full idempotency run, 270 nodes, exit 0 [7.6]
- [x] Show snapshots captured the changes: counts, version chain, reconciliation 0 mismatches, post-batch-2 backups [7.7] (snowflake/16)
- [x] Fix pass selection (`--indirect-selection cautious`) after 2 cross-layer tests failed in pass 1; unit tests and node coverage proof (135 + 135 = 270)
- [x] Task history (SCHEDULED_FROM) and query history read as ROLE_ENGINEER [7.8, 7.9]
- [x] **[YOU]** ACCOUNT_USAGE results (D1-D4) pasted 2026-12-13 and recorded in docs/automation.md; 7.8-7.10 ticked. D4 re-run with SCHEDULED_FROM done: 03:14:27 SCHEDULE, 02:20:14 EXECUTE_TASK (underscore in ACCOUNT_USAGE, space in INFORMATION_SCHEMA)
- [x] Runbook rule added: run SHOW COMPUTE POOLS after every dashboard session and suspend SYSTEM_COMPUTE_POOL_CPU if ACTIVE (stopping the app did not suspend it; docs/automation.md, docs/dashboard.md)
- [x] **[YOU]** Dashboard started, Refresh data pressed and compared with docs/batch2_simulation_evidence.md 2.4: matched everything (owner's statement, 2026-12-14); compute pool suspended afterwards (owner's statement)

## Phase 12 - Final documentation (done 2026-12-14)
- [x] ERD: docs/erd.md (3 Mermaid diagrams) and the exported images docs/diagrams/erd_source_entities.png, layer_flow.png, marts_star_schema.png [8.5] (some labels clipped by the exporter, kept as exported)
- [x] Project structure: docs/project_structure.md, snowflake/README.md [8.6]
- [x] Data dictionary: scripts/build_data_dictionary.py + docs/data_dictionary.md, --check = 0 problems [8.7]
- [x] README.md with every number labelled by batch state; batch 2 screenshots as the final results, batch 1 screenshots kept as earlier evidence [8.8]
- [x] requirements.txt (pinned, validated with pip install --dry-run); README states Python 3.12 and snow 3.35.0
- [x] docs/requirements_traceability.md with the KPI map; 1.1-1.7, 8.2, 8.3, 8.5-8.8 ticked (114 of 115; only 6.11 optional open)
- [x] docs/object_inventory.md, docs/lessons_and_viva_notes.md, docs/SUBMISSION.md
- [x] Read-only checks: fresh clone, secret scan of tree and history, Snowflake state, screenshots reviewed
- [x] Screenshots: 8 batch1_* kept, 8 batch2_01..08 renamed (no ROLE_ANALYST screenshot exists)
- [ ] **[YOU]** Before any public push: set a no-reply git email (history not rewritten)
- Optional, out of scope: Power BI [6.11]; a ROLE_ANALYST screenshot
