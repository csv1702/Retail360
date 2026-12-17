# Retail360 Progress

## Done
- Snowflake account set up (trial) with key-pair authentication; `snow` CLI connection exists
- Database RETAIL360 with schemas RAW, STAGING, INTERMEDIATE, MARTS exist
- Warehouse WH_RETAIL360 (X-Small, auto-suspend) exists
- Roles ROLE_ENGINEER and ROLE_ANALYST exist
- Phase 0 complete: connection, schemas, roles, grants and warehouse (standard X-Small, auto-suspend 60s) verified
- Phase 1 complete (2026-12-11): docs/data_model.md with 5 entities, Mermaid ERD, KPI definitions and decisions D1-D13 all resolved. Ticked 2.1-2.8
- Phase 2 complete (2026-12-11): data_generation/{config,generate_data,profile_data}.py; data/batch1 and data/batch2; docs/data_generation.md and docs/data_profile_batch{1,2}.md. Profile checks: batch 1 57/57, batch 2 48/48. Two clean runs of both batches gave identical SHA-256 for all 14 files. Ticked 3.1-3.6, 3.8-3.14, 8.1
- Phase 3 complete (2026-12-11, except the [YOU] review of 01): snowflake/01-05 scripts; FF_CSV_RAW, STG_RETAIL360 (internal, directory table), 5 RAW tables; batch 1 uploaded and loaded with COPY INTO, 0 errors. Ticked 3.7, 4.9, 4.10, 4.14, 4.15, 4.16 and recorded scripts for 4.2-4.8, 4.20-4.22 (checklist now 39 of 115)
- Phase 4 complete (2026-12-12): snowflake/06-12, docs/snowflake_notes.md, docs/phase4_test_evidence.md. AUDIT_LOG, SP_LOAD_RAW_FILES, batch 1 backfill, real-table smoke run, Time Travel and clone demo, tests (a), (b), (c1/c1b/c2/c3) and an invalid-parameter call all run; scratch objects dropped and verified gone. Ticked 4.11, 4.13, 4.17-4.19, 4.23-4.25 (checklist now 47 of 115). The five RAW tables are unchanged (2040 / 202 / 25250 / 60369 / 9)
- Phase 6 complete (2026-12-12): dbt_retail360/models/intermediate/ (4 int_ models, _intermediate.yml, _intermediate_unit_tests.yml), macros/as_of_date.sql and data_start_date.sql, vars in dbt_project.yml, 2 reconciliation tests in tests/. `dbt build --select intermediate` = 4 models + 59 data tests + 4 unit tests, 67/67 pass. Rows 2000 / 12,805 / 200 / 8. All checks against the profile matched except one rounding display (p95 56.05 vs 56.0). Ticked 5.6, 5.15-5.18; 5.26-5.29 carry an "intermediate part done" note and stay open for Phase 9
- Phase 7 and 8 complete (2026-12-12, built together): dbt_retail360/models/marts/ (5 models + _marts.yml), snapshots/_snapshots.yml (snap_customers, snap_products), 4 reconciliation tests and 2 integrity tests in tests/. `dbt build --select marts` = 5 models + 110 data tests, 115/115 pass; both snapshots built (first run = baseline). Rows 2000 / 200 / 8 / 25000 / 59771; snapshots 2000 and 200, all current. Second `dbt snapshot` = 0 new rows, same HASH_AGG fingerprint. ROLE_ANALYST reads all 7 tables, is denied RAW, STAGING, INTERMEDIATE, DELETE and CREATE TABLE. Ticked 5.7, 5.8, 5.19-5.25 (checklist now 72 of 115); 5.26-5.29, 4.22, 6.2 carry notes
- Phase 9 complete (2026-12-12; scratch schemas SCRATCH_P9 and SCRATCH_P9T were dropped on 2026-12-12 at 06:27 after the user's approval at the end of Phase 9, per Snowflake query history; verified gone on 2026-12-13): 7 custom tests in dbt_retail360/tests/business_rules (5, severity error) and tests/data_health (2, warn), descriptions in tests/_custom_tests.yml; each proven to fail on a broken zero-copy clone and return 0 rows on real data (docs/phase9_test_evidence.md); 0 missing descriptions; models/overview.md and models/exposures.yml (planned dashboard); docs/testing.md; docs/dbt_docs_static.html (3.6 MB); whole-project `dbt test` 254/254 pass; snapshot backups SNAP_CUSTOMERS_BASELINE_BACKUP (2000) and SNAP_PRODUCTS_BASELINE_BACKUP (200) in INTERMEDIATE, fingerprints match. Ticked 5.26-5.32 (checklist now 79 of 115)
- Phase 10 built and deployed (2026-12-12; in-app review by the user pending): streamlit_app/ (snowflake.yml, pyproject.toml, .streamlit/config.toml, streamlit_app.py, app_pages/ x4, common/ x5, tests/run_queries.py), docs/dashboard.md, exposures.yml now BUILT, docs/dbt_docs_static.html refreshed. App RETAIL360.MARTS.RETAIL360_DASHBOARD, owner ROLE_ENGINEER, container runtime on SYSTEM_COMPUTE_POOL_CPU, query warehouse WH_RETAIL360. tests/run_queries.py: 65/65 MATCH, static checks PASS. One grant run: USAGE on the app to ROLE_ANALYST (verified with SHOW GRANTS). Ticked 6.1-6.10, 8.4 (6.11 out of scope)
- Phase 11 part A complete (2026-12-13; no batch 2, no data changed): snowflake/14_task_load_raw_daily.sql (TSK_LOAD_RAW_DAILY, RAW schema, WH_RETAIL360, 06:30 Asia/Kolkata, no overlap, 10 min timeout, suspend after 3 failures; SUSPENDED), snowflake/15_monitoring.sql, scripts/run_pipeline.py, scripts/tests/ (17 unit tests, failure fixture), docs/automation.md. User ran GRANT EXECUTE TASK ON ACCOUNT. Task run manually: SUCCEEDED in 3 s, one NO_NEW_FILES row. Pipeline run 3 times: 270 nodes all pass (137 + 133), 0 run twice; RAW counts, snapshot rows (2000/200) and fingerprints (1834249477094937886 / -3754103602830875820) unchanged and equal to the backup clones. Ticked 4.12, 7.1, 7.2, 7.3; 7.8-7.10 stay open
- Phase 12 written (2026-12-13; documentation and read-only checks only, no pipeline code, dbt model, test or Snowflake object changed): README.md, requirements.txt, docs/{requirements_traceability,data_dictionary,erd,project_structure,object_inventory,lessons_and_viva_notes,SUBMISSION}.md, snowflake/README.md, scripts/build_data_dictionary.py (+ 12 unit tests; scripts/tests now 34, all pass). Dictionary: 21 dbt objects / 206 columns + AUDIT_LOG and 4 backup tables / 59 columns, --check with live INFORMATION_SCHEMA = 0 problems. Ticked 1.1-1.7, 8.2, 8.3, 8.6, 8.7, 8.8 (checklist now 113 of 115; open: 6.11 optional, 8.5 until the diagram images are exported or confirmed rendering). Dashboard screenshots renamed batch1_01..08 (git mv)
- Phase 12 completed (2026-12-14; still documentation and read-only checks only): 8 batch 2 screenshots renamed batch2_01..08 (plain mv, no ROLE_ANALYST screenshot exists), 3 diagram images in docs/diagrams/ (kept as exported, some labels clipped), README final results now show the batch 2 screenshots with "after batch 2" captions and keep batch1_* as earlier evidence, erd.md embeds the images. Owner's statements: dashboard matched everything after the batch 2 refresh, app loaded for ROLE_ANALYST, compute pool suspended. Ticked 8.5 (checklist now 114 of 115; only 6.11, optional, open)
- Python virtual environment `.venv` with dbt-core, dbt-snowflake, pandas, numpy, faker, streamlit
- docs/requirements.md created (verbatim copy of capstone assignment)
- docs/REQUIREMENTS_CHECKLIST.md created (115 items)
- CLAUDE.md, docs/PLAN.md, docs/PROGRESS.md, .gitignore, .env.example created

## Decisions
- requirements.md is the source of truth; conflicts are flagged before proceeding
- Snowflake auth via the `snow` CLI config; `.env` (git-ignored) only for tools needing env vars such as dbt; `.env.example` holds placeholders only
- 2026-12-10: Warehouse recreated as a standard X-Small (user chose this) to satisfy 4.20; done and verified; script is snowflake/00_warehouse_fix_accountadmin.sql
- 2026-12-10: Use the snow CLI config for Snowflake auth; `.env` only for tools needing env vars (dbt). CLAUDE.md and .env.example updated
- Existing account objects were created by the user outside the repo; Phase 3 scripts will still be written to be re-runnable so they are included as deliverables [8.2]
- 2026-12-11: **Data model FINAL.** User approved the recommended defaults for D1-D13 (details in docs/data_model.md section 4):
  - D1 only Completed orders count toward revenue, LTV, AOV, units sold; Cancelled/Returned kept for order-health metrics
  - D2 loyalty tier from loyalty_score: Bronze 0-39, Silver 40-69, Gold 70-100
  - D3 as_of_date = latest order_date, held in a dbt variable
  - D4 HIGH_DEMAND = last-30-day units >= 95th percentile and > 0 (percentile is a dbt variable)
  - D5 LOW_STOCK = stock_quantity < reorder_level; days of stock left NULL when no recent sales
  - D6 promotion_id set when category matches and date in window; unit_price = discounted price charged; order_total = sum(quantity x unit_price); same-category promotion windows never overlap
  - D7 uplift baseline = average daily sales on days outside any window for that category. **Addition:** Streamlit Promotion impact page and README must note that seasonal peaks can raise outside-window averages
  - D8 rates use all orders (every status) as denominator
  - D9 repeat flag = customer-month with a Completed order that is not the customer's first Completed order; repeat rate = customers with 2+ Completed / customers with 1+
  - D10 6 categories; ~2,000 customers, 200 products, 25,000 orders (~60,000 items), 2024-01-01 to 2025-12-31, ~8 promotions of 7-14 days; batch 2 = ~1,000 orders in Jan 2026 + ~30 price changes + ~100 loyalty-score changes
  - D11 integer IDs, DATE type for all dates
  - D12 RAW business columns VARCHAR plus _source_file and _loaded_at; staging casts types
  - D13 ~1% controlled defects injected (duplicates, mixed-case/padded status and category, blank city/email)
- 2026-12-11 (Phase 2): blank emails are injected only on a duplicate copy of a customer row (user chose option A), so stg_customers.email stays NOT NULL; staging dedup must prefer the row with an email
- 2026-12-11 (Phase 2): ~1% defects means ~1% per defect type per file (user approved)
- 2026-12-11 (Phase 2): `data/` is committed, not git-ignored (datasets are a deliverable, 2.8 MB); CLAUDE.md updated
- 2026-12-11 (Phase 2): batch 2 = 1,000 Jan-2026 orders, 30 price changes, 100 loyalty-score changes (36 cross a tier), 10 city changes, 5 email changes (user added emails), plus new promotion 9 (Home, 20%, 2026-01-12..21). No category changes, no new customers or products
- 2026-12-11 (Phase 2): Phase 5 staging must pick the LATEST batch version of a changed customer/product row (batch 1 and 2 rows sit side by side in RAW)
- 2026-12-11 (Phase 2): hot products are set to 8x the average product weight (first attempt used 8x their own random weight and one hot product missed HIGH_DEMAND; fixed)

- 2026-12-11 (Phase 3): **Column-count conflict, option A chosen by user.** Snowflake ignores ERROR_ON_COLUMN_COUNT_MISMATCH when COPY uses a SELECT (needed for METADATA$FILENAME), so the option stays TRUE in FF_CSV_RAW as documented intent and row shape is checked after loading by 05_verify_raw_load.sql (no NULL keys, no NULL last required column, no header row loaded). Limit: for order_items the last column promotion_id is legitimately empty, so unit_price is guarded instead; a row short only by promotion_id would go unnoticed
- 2026-12-11 (Phase 3): FF_CSV_RAW uses CREATE OR REPLACE (holds no data); stage and RAW tables use IF NOT EXISTS only. Table names RAW.CUSTOMERS, PRODUCTS, ORDERS, ORDER_ITEMS, PROMOTIONS; stage RAW.STG_RETAIL360; format RAW.FF_CSV_RAW
- 2026-12-11 (Phase 3): empty CSV fields load as SQL NULL, not '' (EMPTY_FIELD_AS_NULL = TRUE, verified: 0 empty strings, 0 space-only values). Staging should use NULLIF(TRIM(x), '') which handles both
- 2026-12-11 (Phase 3): COPY uses ON_ERROR = ABORT_STATEMENT for the first load (RAW is all VARCHAR so only structural errors are possible); the Phase 4 procedure will use a softer setting and record rejected rows in AUDIT_LOG. FORCE is never used: Snowflake's 64-day per-table load metadata (file name + ETag) prevents the same file loading twice
- 2026-12-11 (Phase 3): `_source_file` holds the path relative to the stage root (batch1/customers.csv); `_loaded_at` is TIMESTAMP_LTZ
- 2026-12-11 (Phase 3): `snow stage copy` rejected a quoted glob on Windows ("unexpected extra arguments"), so the 5 CSVs are uploaded one command per file; no --overwrite and no --auto-compress, so names stay exact and the _*.json helper files are not staged
- 2026-12-11 (Phase 3): 01_roles_wh_db.sql is a record only (reconstructed from SHOW GRANTS, `<your_user>` placeholder), never run by Claude; user will check it against what they ran by hand. No real username or account identifier is in any file (grep-verified)
- 2026-12-11 (Phase 3): added 05_verify_raw_load.sql (read-only checks) as a separate file; Time Travel and zero-clone (4.23-4.25) moved from Phase 3 to Phase 4 in PLAN.md at the user's request. Time Travel retention is 1 day on all objects, so run the demo right after a change
- 2026-12-11 (Phase 3): the STAGE was created with ENCRYPTION = SNOWFLAKE_SSE (type shows "INTERNAL NO CSE"); creation and directory-table listing worked without error

- 2026-12-12 (Phase 4): **ON_ERROR default is SKIP_FILE** (user approved). All RAW columns are VARCHAR, so only structural errors can occur; with CONTINUE a file counts as loaded forever and dropped rows would be lost silently. SKIP_FILE is all-or-nothing, the audit row says FAILED with the reason, and the file is retried on every run until fixed. CONTINUE is available through `P_ON_ERROR` and was tested (PARTIAL)
- 2026-12-12 (Phase 4): **EXECUTE AS CALLER** (user approved). A Task runs with its owner's rights, so caller and owner behave the same for the Task; CALLER never gives anyone more access than they have
- 2026-12-12 (Phase 4): procedure parameters P_TARGET_SCHEMA (default RAW), P_FOLDER (default NULL = whole stage), P_ON_ERROR; the first and last exist so tests can use scratch tables. Never call it without P_FOLDER while scratch files sit on the stage
- 2026-12-12 (Phase 4): a file counts as already loaded if its path is in the table's `_source_file` or in AUDIT_LOG (LOADED, LOADED_MANUAL, PARTIAL). Already-loaded files write no audit row; a run with nothing to do writes one NO_NEW_FILES row; unknown file names are logged SKIPPED once
- 2026-12-12 (Phase 4): AUDIT_LOG has extra columns beyond the six required: run_id, rows_parsed, error_message, query_id, load_method. No identity column
- 2026-12-12 (Phase 4): batch 1 backfill rows use status LOADED_MANUAL and load_method MANUAL_COPY, counts taken from the RAW tables
- 2026-12-12 (Phase 4): the real-table smoke call wrote one NO_NEW_FILES row to the real AUDIT_LOG (user approved)
- 2026-12-12 (Phase 4): `rows_rejected` only counts records Snowflake cannot parse (e.g. unclosed quote). Rows with too few or too many fields still load because ERROR_ON_COLUMN_COUNT_MISMATCH is ignored in a transforming COPY; those are left to 05_verify_raw_load.sql and dbt (docs/snowflake_notes.md section 4). No shape check was added to the procedure
- 2026-12-12 (Phase 4): the Time Travel demo works on a zero-copy clone of RAW.PRODUCTS in a scratch schema; the real table was only read. The "clones share data" claim rests on the shared CLONE_GROUP_ID and the divergence test only; storage-metrics bytes were 0 and are indicative only
- 2026-12-12 (Phase 4): the procedure summary line counts a PARTIAL file as "loaded"; the audit status is the precise one
- 2026-12-12 (Phase 4): scratch test files were created in an OS temp folder (not committed) and the scratch stage folder, schema and temp folder were deleted afterwards

- Phase 5 complete (2026-12-12): dbt_retail360/ project (dbt_project.yml, packages.yml, profiles.yml.example, macros, models/staging with _sources.yml, _staging.yml, _staging_unit_tests.yml and 5 stg_ models, 6 singular tests). `dbt debug` OK; `dbt build --select staging` = 5 models + 54 data tests + 1 unit test, 60/60 pass. Staging rows 2000 / 200 / 25000 / 59771 / 8 = distinct keys in RAW. Ticked 5.1-5.5, 5.9-5.14; 5.26-5.29 have a "staging part done" note and stay open for Phase 9 (checklist now 58 of 115)

## Phase 5 decisions
- All layers materialize as TABLE; dbt-snowflake creates them as TRANSIENT (default), so they have 1 day Time Travel and no fail-safe. Fine for rebuildable data
- generate_schema_name override: the custom schema name is used exactly (STAGING, INTERMEDIATE, MARTS), so there is no STAGING_STAGING (verified: schema list has none)
- Dedup order in every stg_ model: latest `_loaded_at`, then latest `_source_file`, then most complete row. Completeness is only a tie-breaker inside one load; a later load always wins, even if it has a blank where the older row had a value (batch 2 changes are full rows, so this is expected to be fine)
- Safe casts (TRY_CAST / TRY_TO_DATE) never fail a model. A failed cast would give NULL, which is caught by not_null tests on required columns, by the promotion_id cast guard test (the only nullable cast column), and by one `assert_stg_<name>_no_dropped_keys` test per model (distinct non-blank RAW keys must equal staging rows, so a row dropped because its key failed to cast fails the build). These guards also run after batch 2
- dbt_utils 1.3.0 `expression_is_true` puts the column in front of the expression, so the argument is only the operator part (`> 0`, `like '%@%'`). The first build had 5 test errors from writing the full expression; fixed. discount_pct is checked with accepted_range 0-100 plus `> 0`
- `config: where` for the promotion_id relationships test sits beside `arguments:`, not inside it (dbt 1.10+ syntax)
- dbt unit tests can mock `source()` in dbt 1.12: stg_customers has one covering an exact duplicate, a blank-email copy (the row with the email wins), a later-loaded changed city (later wins), a blank city to NULL, and email trim and lower-case
- dbt_utils 1.4.2 exists; the pin stays at 1.3.0 (works, no reason to move)
- dbt does not read `.env`; the real profiles.yml holds the values (or exported SNOWFLAKE_* variables). No username or absolute local path is in any repo file (grep-verified)
- `dbt_project.yml` printed a "Configuration paths ... do not apply to any resources" warning because intermediate and marts have no models yet; it goes away in Phases 6-7

## Phase 5 model notes
- `stg_customers`: customer_id, name, email (lower), city (NULL if blank), registration_date, loyalty_score, lineage. 2040 RAW rows -> 2000; the 20 blank-email copies resolved to the row with an email; 20 blank cities are NULL
- `stg_products`: category title-cased (fixes `beauty`, ` Grocery `); 202 -> 200
- `stg_orders`: status title-cased and trimmed (13 raw variants -> Completed 22375, Cancelled 1625, Returned 1000); 25250 -> 25000
- `stg_order_items`: promotion_id stays NULL when no promotion; 60369 -> 59771
- `stg_promotions`: category trimmed and title-cased; 9 -> 8

## Phase 6 decisions
- 2026-12-12: docs/data_model.md updated BEFORE coding: 3.2 gains `days_during`, `days_outside` on int_promotion_performance; new 3.3 variables table and 3.4 change log. No D1-D13 decision changed
- as_of_date and data_start_date are macros returning a SQL date literal. Pinned with `--vars` they use the value directly; otherwise they run `select max/min(order_date)` on stg_orders and log the value. Verified: a pinned run gives the same fingerprint (HASH_AGG) for all four tables and the lookup log line disappears. Compiled SQL shows `date '2025-12-31'` in int_customer_ltv, int_product_stock_status and int_promotion_performance
- The `as_of_date` macro runs its lookup query at compile time, so every model that calls it triggers one small query; fine at this size
- Variables: as_of_date, data_start_date, high_demand_percentile (0.95), loyalty_silver_min (40), loyalty_gold_min (70). LOW_STOCK has no variable (fixed rule) and the 30-day window is fixed by the column name
- HIGH_DEMAND percentile is taken over all 200 products including zero-sellers (user approved). Model p95 is 56.05 (PERCENTILE_CONT interpolates); the profile report's 56.0 is the same figure rounded, and the flagged product list is identical
- Promotion baseline is per category, so two promotions of the same category (1 and 4 Electronics; 2 and 7 Fashion) share one outside average, as in the profile report
- Promotion revenue uses item-level quantity x unit_price of Completed items by product category and order date; it does not use the item's promotion_id tag (D6/D7)
- Reconciliation tests compare totals only; the per-order rule (order_total = sum of its lines) is left to Phase 9 (5.30, still open)
- Unit tests pin `as_of_date` / `data_start_date` through `overrides: vars`, so they never read real tables

## Phase 6 model notes
- `int_customer_ltv` (2000 rows): all customers; zero-order customers (289) have LTV 0, count 0, NULL aov/last purchase/days. Tiers 1194 / 588 / 218 = profile. Top customer 1297 with 134,546.18
- `int_order_metrics` (12,805 rows = distinct customer x month in stg_orders): overall cancelled 6.50%, returned 4.00% (= profile). 10,633 customer-months flagged repeat. Overall repeat purchase rate (customers with 2+ Completed / 1+) is 1466 / 1711 = 85.7%, computed from int_customer_ltv, not stored as a column
- `int_product_stock_status` (200 rows): LOW_STOCK 10 (identical list to profile); HIGH_DEMAND 10 (identical list), all 5 planted hot products (13, 55, 102, 122, 195) flagged; no product has zero 30-day sales, so days-left is never NULL on real data (the NULL case is covered by a unit test)
- `int_promotion_performance` (8 rows): all 8 uplifts equal the profile report to 0.1 (56.1, 51.1, 53.6, 139.2, 41.4, 42.3, 124.1, 54.9); day counts clipped to 2024-01-01..2025-12-31 (731 days); unit uplift is also stored

## Phase 7-8 decisions
- 2026-12-12: user approved the design incl. extra columns (as_of_date, current_price, promotion_label, has_promoted_item, net_quantity), natural integer keys (no surrogates; dims are Type 1 and history is in the snapshots), snapshots in MARTS, Phases 7 and 8 together
- is_repeat_order added to fct_orders at the user's request (D9, ordered by order_date then order_id). A singular test compares the SET of (customer, month) with repeat_purchase_flag in int_order_metrics (10,633 both), not only the counts
- CLAUDE.md gained a snapshot safety rule: never `--full-refresh` snapshots and never drop or replace snap_customers or snap_products without asking, because that deletes the history
- Snapshots use the dbt 1.12 YAML form (`relation: ref(...)` in snapshots/_snapshots.yml), strategy `check`: the source has no business updated_at and `_loaded_at` is the file load time, so `timestamp` would create false versions. They read the deduplicated stg_ tables, so one row per key per run. check_cols: city, email, loyalty_score; price, category. A change in name or stock alone is not versioned
- **transient: false is honoured for snapshots (verified):** SHOW and INFORMATION_SCHEMA say IS_TRANSIENT = NO for SNAP_CUSTOMERS and SNAP_PRODUCTS and YES for the 5 marts. Note: retention_time is still 1 day (account default), so Time Travel is not a backup; the permanent table only adds fail-safe. Reading the adapter source first looked inconclusive for snapshots, only the live check settled it
- dim_customers and dim_products call as_of_date(), which reads stg_orders inside a macro, so each file starts with `-- depends_on: {{ ref('stg_orders') }}`. The first build failed on exactly this (2 compile errors, 41 tests skipped); fixed and rebuilt, nothing else changed
- No grant was changed. ROLE_ANALYST is granted to ROLE_ENGINEER, so `USE ROLE` works. The existing future SELECT grants on MARTS gave the analyst SELECT on all 7 new tables automatically. The access test ran with `USE SECONDARY ROLES NONE`
- Dashboard limits are written into the column descriptions, docs/data_model.md 3.5 and PLAN.md Phase 10 notes: Promotion page = D7 seasonality note, uplift is over the whole data range, label item-level promotion numbers; Inventory page = point-in-time view; tier, city and category are CURRENT values
- Baseline caveat for Phase 11: load batch 2 into RAW only now that the baseline snapshot exists; dbt_valid_from is the snapshot run time, not the business date of the change

## Phase 7-8 model notes
- `dim_customers` (2000): stg_customers + int_customer_ltv; blank city shown as 'Unknown'. Top customer 1297, 134,546.18, Gold
- `dim_products` (200): stg_products + int_product_stock_status; price renamed current_price. Top 30-day seller 122 (154 units), LOW_STOCK and HIGH_DEMAND
- `dim_promotions` (8): stg_promotions + int_promotion_performance; promotion_label for dropdowns. Promotion 1 uplift 56.1 (matches Phase 6)
- `fct_orders` (25,000): every status; net_revenue = order_total for Completed; is_repeat_order; has_promoted_item. Total net revenue 7,152,291.73
- `fct_order_items` (59,771): customer_id, order_date, status and category copied on; line_total, net_line_revenue, net_quantity; no list price by design
- `snap_customers` (2000 versions, all current) and `snap_products` (200): baseline taken 2026-12-12 11:16 run time; second run added 0 rows
- Reconciliation: row counts equal staging for all 5; net_revenue orders = items = dim_customers.total_spend = 7,152,291.73 (difference 0)

## Phase 9 decisions
- Custom tests are singular tests reading the stg_ models; business rules severity error, data health severity warn and labelled as such. Rule 5 not duplicated: already covered by `> 0` and not_null tests on stg_order_items
- H2 (top 20% share >= 60%) uses customers with at least one Completed order (1711, top 343 = 67.35%). The profile report used all 2000 customers (top 400 = 71.6%; same query gives 71.58%). User approved the 1711 denominator
- Rule 3 compares with the current product category (no category changes in batch 2)
- Proof clones needed a TRANSIENT scratch schema (SCRATCH_P9T): staging tables are transient and cannot be cloned into a permanent schema. The first permanent schema SCRATCH_P9 stayed empty. Both were dropped on 2026-12-12 at 06:27 after the user's approval at the end of Phase 9 (query history). H1 and H2 were proven with bulk updates on the clone (one row cannot move a share); a first H2 attempt did not fail and was replaced
- Fixed an existing deprecation: `loaded_at_field` moved into `config` in _sources.yml. Added column descriptions for the RAW source tables
- Backup schema INTERMEDIATE (analysts cannot see it; dbt does not rebuild it). Fingerprint comparison uses HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to), the column set the Phase 7-8 values came from; HASH_AGG(*) gives different numbers for the same data
- Exposure retail360_dashboard has a neutral owner name, no email or URL, and says PLANNED

## Phase 9 test summary (dbt test, 254 total, all pass)
staging 48 generic + 7 singular + 1 unit; intermediate 58 + 1 + 4; marts 106 + 4; snapshots 17 + 1; custom 5 business rule + 2 data health

## Phase 10 decisions
- 2026-12-12: owner ROLE_ENGINEER and caps 500 (order history) / 50 (customer search) approved. Smoke test in Snowsight: Streamlit 1.66.1, owner-rights query OK, st.navigation and pages/ both work
- 2026-12-12: **RUNTIME CORRECTION (decision: stay on the container runtime, option A, user approved).** The plan said warehouse runtime, but the CLI deploy created the app on the container runtime (DESCRIBE STREAMLIT: runtime_name SYSTEM$ST_CONTAINER_RUNTIME_PY3_11, compute_pool SYSTEM_COMPUTE_POOL_CPU). I did not check DESCRIBE after the smoke test, so the mismatch went unnoticed; this also explains Streamlit 1.66.1 (above the 1.52.2 warehouse-runtime channel list). Reason for staying: it is the configuration the smoke test ran on, and the smallest change. The container runtime installs from pyproject.toml, not environment.yml
- Cost difference: the app runs on the shared system compute pool (CPU_X64_S, 1-2 nodes, auto-suspend 300 s) as well as WH_RETAIL360 queries. Credit use is not known; to be checked in Snowsight, Admin, Cost Management. Cache is shared between viewers on this runtime (per the docs, not tested)
- Incident: the Phase 10 deploy used `--replace --prune`, which deleted the Snowflake-created pyproject.toml and .streamlit/config.toml from the stage, and the app failed to start ("pyproject.toml does not exist"). Fix: both files restored into the repo exactly as Snowflake created them (`streamlit[snowflake]` only) and listed in the artifacts; environment.yml deleted (not used on this runtime). **Lesson: never deploy with --prune unless every file the runtime needs is in the artifacts list; check DESCRIBE STREAMLIT after the first deploy.**
- No External Access Integration and no new account-level objects: charts use only st.bar_chart and st.dataframe
- st.navigation with page files in app_pages/ (not pages/, so no legacy auto-discovery); sidebar filters drawn once in streamlit_app.py so selections persist across pages
- Data access: one function per query in common/data_access.py (bound parameters, MARTS only, no SELECT *), cache wrapper common/cached.py (ttl 1 h), Refresh data button clears the cache and shows the load time
- Deployed files (explicit artifacts list): streamlit_app.py, pyproject.toml, .streamlit/config.toml, app_pages/*.py (4), common/*.py (5). tests/, output/ and snowflake.yml are not uploaded
- Packages: only pyproject.toml with `streamlit[snowflake]` (Snowflake's default, unpinned); pandas arrives with it. The earlier environment.yml note was wrong (it assumed the warehouse runtime) and environment.yml is deleted
- The deploy command ends with a "connection host was missing or not in the expected format" error after upload and restart; files and object are in place. Treated as cosmetic; no cheap fix found; host text is not in any repo file
- Only grant run: GRANT USAGE ON STREAMLIT RETAIL360.MARTS.RETAIL360_DASHBOARD TO ROLE ROLE_ANALYST (after static checks and query verification passed). No schemas created
- Sequence of the one grant (from Snowflake query history and SHOW GRANTS, 2026-12-12, account time zone): 06:51 smoke-test deploy created the app (no grant run; ROLE_ANALYST had none). Then the real code was built, tests/run_queries.py passed 65/65 with static checks PASS, and the `--replace --prune` deploy ran. **07:24:12 `GRANT USAGE ON STREAMLIT RETAIL360.MARTS.RETAIL360_DASHBOARD TO ROLE ROLE_ANALYST` ran, once, by ROLE_ENGINEER**, after those checks, as approved, but before the user had opened the app (the app failed to start later because of the deleted pyproject.toml). Two more ROLE_ANALYST grants carry the same timestamp (USAGE on the app's backing service and its STREAMLIT_VIEWER service role, 07:24:12.214 and .244): they were not run by me and appeared with the grant, so they look like Snowflake side effects of it (an UNVERIFIED INFERENCE from the timestamps, not documented; the user accepted the sequence on 2026-12-13). The earlier statement "no grant has been run" was true only for the smoke-test turn. No other grant was run in Phase 10
- 2026-12-13: user opened the app as ROLE_ENGINEER after the pyproject.toml fix: it loads; Customer 360 shows as-of 2025-12-31, range 2024-01-01 to 2025-12-31, the filter notes and top customer 1297 with LTV 134,546.xx. The other three pages, the filters, Refresh data and the ROLE_ANALYST view are still to be checked by the user (checklist given 2026-12-13)
- Stop/start: the Active dropdown in Snowsight (user-described, untested by me) stops the app; keep it stopped when not in use because of the compute pool cost (documented in docs/dashboard.md)
- Local checks cannot render the pages (snowflake-snowpark-python is not installed in .venv); pages are compile-checked and their queries verified, the rendering check is the user's Snowsight checklist

## Phase 11 part A decisions
- 2026-12-13: Task schedule 06:30 Asia/Kolkata, timeout 10 min, suspend after 3 failures, no overlap (user approved). The Task is left SUSPENDED
- A file error does not fail the Task (the procedure catches it and writes FAILED to AUDIT_LOG), so the 3-failure rule only reacts to a crash; the pipeline script checks the procedure result and stops on failed files
- Two-pass dbt build is the default (user approved). Pass 1 `--select path:models/staging path:models/intermediate`, pass 2 `--exclude` the same paths. **Selection bug found and fixed by the node comparison the user asked for:** my first selection (`staging intermediate` then `marts snapshots`) left 20 nodes in neither pass (2 snapshots + 18 snapshot tests) and ran 2 tests twice. With path selectors: whole project 270 = 137 + 133, 0 in both, 0 in neither
- The script ignores exposures and dbt NO-OP/REUSED statuses (the first run wrongly flagged the dashboard exposure as an error; fixed, unit tested). Exit codes 0/1/2/3/4; `--full-refresh` is refused with exit 4
- Redaction of hosts and URLs is in the logger, so console and log are covered; unit tested. The only `snowflakecomputing` text in the repo is the regex and fake hosts in the tests
- Weak spot kept as is: a failing test on a mart that is already built. The banner and exit code 1 warn; a scratch-schema swap was not built
- INFORMATION_SCHEMA.QUERY_HISTORY refuses windows over 7 days (used 6); the monitoring query excludes itself and RUNNING statements (it first showed a negative time for itself)
- Each Task or pipeline run writes one NO_NEW_FILES row to the real AUDIT_LOG (now 10 rows: 5 LOADED_MANUAL + 5 NO_NEW_FILES: Phase 4 smoke run, Task run, 3 pipeline runs)

- Phase 11 part B complete (2026-12-13; 7.8-7.10 wait for the owner's ACCOUNT_USAGE results): batch 2 uploaded (5 CSVs, MD5 equal) and loaded by a scheduled run of TSK_LOAD_RAW_DAILY (2-minute test interval, SCHEDULED_FROM = SCHEDULE, 9 s, then suspended and the 06:30 cron restored). AUDIT_LOG 5 x LOADED (115/30/1010/2376/1, 0 rejected). RAW 2155/232/26260/62745/10. dbt pass 1 then pass 2 (+ the 2 failed tests re-run), then a full idempotency run: 270 nodes, none twice, 0 new snapshot rows. snap_customers 2115 (115 closed), snap_products 230 (30 closed); version chain and file reconciliation 0 problems. Net revenue 7,433,389.45; as_of_date 2026-01-31; promotion 9 uplift 73.2%. Evidence: docs/batch2_simulation_evidence.md. Ticked 7.4-7.7. Monitoring finished the same day with the owner's ACCOUNT_USAGE results: ticked 7.8-7.10 (checklist now 7.4-7.10 done)

## Phase 11 part B decisions and findings
- 2026-12-13: **Pass 1 failed 2 tests on the first real refresh** (assert_marts_row_counts_match_staging 3 rows, assert_fct_orders_repeat_months_match_int_order_metrics 513 rows, all in 2026-01). Cause: both read a mart and a staging/intermediate table, the path selection put them in pass 1, where new staging met the old marts. Part A could not show it (no data change). Pass 1 stopped by design, nothing downstream was built. Fix (user approved): `--indirect-selection cautious` in both passes, so these 2 tests run in pass 2; new tests in scripts/tests (offline fake-manifest test, and dbt ls based coverage tests, skipped without dbt). Coverage by type: whole 276 listed = 270 executed + 5 sources + 1 exposure; pass 1 135, pass 2 135, none in both or neither
- Promotion 9 uplift is +73.2% (whole data range, D7), not the +89.8% I predicted from the batch 2 profile (January-only baseline 1309 vs 1435). Uplifts of promotions 1-8 moved by 0.3 to 2.1 points because the baseline now includes January days. Both explained in the evidence doc; the predictions were left as written
- Snapshot `dbt_valid_from` is the dbt run time in UTC (8 hours ahead of the account clock), not the business date of the change
- **My own bug, fixed:** a first tier-change query printed 0 for "Silver to Gold" because it compared tier names as text with `>`. The corrected move table is 9 / 9 / 9 / 9 (Bronze to Silver, Silver to Gold, Gold to Silver, Silver to Bronze); tier totals stay 1194/588/218 because flows in and out of Silver cancel
- Post-batch-2 snapshot backups (snowflake/16): INTERMEDIATE.SNAP_CUSTOMERS_POSTBATCH2_BACKUP 2115 rows fingerprint 2959156430262323637, SNAP_PRODUCTS_POSTBATCH2_BACKUP 230 rows 710202166542055668; baseline backups unchanged (1834249477094937886, -3754103602830875820)
- Extra AUDIT_LOG rows: 6 NO_NEW_FILES rows now (part A runs, the pipeline runs and this idempotency run); the Task is SUSPENDED with its original cron
- `dbt ls --output-keys` does not accept resource_type (prints `{}`); the node type is read from the unique_id prefix
- Warehouse credits read as ROLE_ENGINEER: 0.18 / 0.38 / 0.41 in the hours 01:00, 02:00, 03:00 on 2026-12-13 (mixed workloads); the authoritative figures are the owner's ACCOUNT_USAGE results below
- **Final monitoring numbers (owner, ACCOUNTADMIN, 2026-12-13):** WH_RETAIL360 0.060 (Dec 10), 1.110 (Dec 12), 1.034 (Dec 13; baseline before part B 0.499). All services: Dec 12 container services 1.875 + warehouse 1.277; Dec 13 warehouse 1.129 + container services 0.867 + query acceleration 0.001; total about 5.2 credits (about 4.1 at the baseline). Part B added about 0.54 warehouse credits and about 0.58 compute-pool credits
- D4 re-run by the owner with SCHEDULED_FROM (ACCOUNT_USAGE.TASK_HISTORY): 03:14:27 (9 s) SUCCEEDED `SCHEDULE`; 02:20:14 (3 s) SUCCEEDED `EXECUTE_TASK`; no errors. **ACCOUNT_USAGE spells the manual value with an underscore, INFORMATION_SCHEMA with a space** (`EXECUTE TASK`): filters must allow for both
- **Finding, compute pool cost:** SYSTEM_COMPUTE_POOL_CPU was still ACTIVE (1 service, 1 node, resumed_on Dec 12 06:56, never suspended, about 0.11 credit per hour) although the app had been stopped. The 300 s auto-suspend does not fire while a service runs. The owner suspended the pool by hand (auto-resume is on); I did not run that. **Runbook rule (docs/automation.md top, docs/dashboard.md): run SHOW COMPUTE POOLS after every dashboard session and suspend the pool if ACTIVE.** docs/dashboard.md only said "keep the app stopped" (and that the pool can stay up while the app runs); I added the check-and-suspend rule above that paragraph and did not rewrite the old text

## Phase 12 decisions and findings
- 2026-12-13: git history NOT rewritten. Finding: the Snowflake username is in the author and committer EMAIL of 11 of 12 commits (not in any file or message). README security note says to set a no-reply email before publishing. No account identifier, key file name or path, private key marker or Windows user folder in tree or history; `.p8` only as placeholder text in 5 files; the 4 files that mention `snowflakecomputing` checked against the real account identifier: no match (nothing printed)
- Fresh clone: all 5 batch 1 CSVs and both JSON files byte-identical to the originals; git shows them modified only because core.autocrlf=true converts LF to CRLF in the working folder. README and docs/data_generation.md say to clone with core.autocrlf=false to compare hashes. `python -I` breaks generate_data.py and profile_data.py (they import config.py from their folder), so docs use plain python
- Scratch schemas SCRATCH_P9 and SCRATCH_P9T were already dropped on 2026-12-12 at 06:27 (query history), so no DROP was run; stale wording fixed in PLAN, PROGRESS and phase9_test_evidence.md
- The dictionary check found snapshot columns without yml descriptions (name, registration_date, stock_quantity ...); the script inherits them from the upstream staging model and labels dbt's dbt_updated_at
- requirements.txt: dbt-core 1.12.8, dbt-snowflake 1.12.6, pandas, numpy, Faker, snowflake-connector-python (imported by run_queries.py, missing in the first draft), streamlit (local tests only)
- The Streamlit app's files are not in a named stage (SHOW STAGES in MARTS lists none); object_inventory.md says so
- docs/CapstoneA.pdf is the assignment PDF: 3 pages, title only, no author metadata (text itself could not be rendered here: no PDF tool)
- Open, user-owned, nothing ticked on them: batch 2 dashboard comparison, batch 2 screenshots, compute pool suspension confirmation after the screenshot session, diagram image export, git email
- 2026-12-14: screenshots checked before renaming: none shows an account identifier, username, URL, address bar or billing figure. Three of the eight show the as-of date 2026-01-31 in the header; the other five are scrolled so only the date filter (ending 2026-01-31), the 2026-01 chart bar or promotion 9 show it is batch 2. The role in the images is not visible (toolbar suggests the owner's view; inference). The owner kept the diagram images as exported despite clipped labels
- 2026-12-14: items closed only on the owner's own statements (not measured by me): dashboard matched batch 2 evidence 2.4, ROLE_ANALYST view loaded, compute pool suspended after the session. I did not re-read the pool or run `run_queries.py`

## Next
- **User:** before any public push set a no-reply git email (`git config user.email`); history was not rewritten and 11 of 12 commits carry the Snowflake username in the author and committer email
- **User (optional):** a ROLE_ANALYST screenshot; re-export the diagram images if the clipped labels matter; resume the Task (decision: stays suspended)
- Commit the Phase 12 work when you are ready (message suggested in the final report; nothing was committed)
- Out of scope: Power BI (6.11)

## Issues
- **RESOLVED 2026-12-10 (was conflict with 4.20):** WH_RETAIL360 is `type: ADAPTIVE` (size and auto_suspend are null), owned by ACCOUNTADMIN. Requirement says X-Small with auto-suspend enabled. ROLE_ENGINEER cannot alter it (only USAGE and OPERATE). User ran snowflake/00_warehouse_fix_accountadmin.sql; verified STANDARD, X-Small, auto_suspend 60, auto_resume true, grants OK.
- RESOLVED: connection lives in the `snow` CLI config (`~/.snowflake/config.toml`, connection `retail360`, key-pair JWT). No `.env` exists yet; create it in Phase 5 only if the dbt profile needs env vars.
- RESOLVED in Phase 3: ROLE_ENGINEER created the file format, stage and 5 tables in RAW and loaded them, so its write access to RAW is proven. Write access to STAGING/INTERMEDIATE/MARTS is still to be proven in Phases 5-7.

- **Bugs found and fixed while running Phase 4:** (1) the first version of SP_LOAD_RAW_FILES declared its file cursor in DECLARE with a bind variable (`:P_FOLDER`), which Snowflake rejected ("Bind variable not set"); the query is now a RESULTSET built in the body. (2) 09 used a `ROW_COUNT` column that INFORMATION_SCHEMA.TABLE_STORAGE_METRICS does not have; replaced by `retained_for_clone_bytes`. Both diffs were shown to and approved by the user before re-running
- Open observation: TABLE_STORAGE_METRICS listed every scratch table twice; not investigated (the schema is dropped)

## How each Phase 4 script works
- `06_audit_log.sql`: creates RAW.AUDIT_LOG (IF NOT EXISTS) with the six required columns plus run_id, rows_parsed, error_message, query_id, load_method
- `07_sp_load_raw_files.sql`: header documents call syntax, parameters and statuses. Refreshes the stage, lists files in the directory table, maps customers/products/orders/order_items/promotions .csv to their RAW table and column list, skips files already loaded, runs one COPY per new file with the same column pattern as 04, and writes one audit row per file. Per-file EXCEPTION block; returns a one-line summary
- `08_backfill_and_smoke_test.sql`: inserts 5 LOADED_MANUAL rows for the batch 1 files (guarded by NOT EXISTS), then calls the procedure on the real tables (nothing new, so one NO_NEW_FILES row) and prints the audit log and row counts
- `09_time_travel_clone.sql`: scratch schema; clones RAW.PRODUCTS, damages the clone, queries the earlier state with BEFORE/AT, restores by cloning BEFORE the damage, checks it against RAW both ways, clones again and diverges the clone, shows clone group ids. Run in one session
- `10_test_setup.sql`: scratch copies (LIKE) of the five RAW tables and AUDIT_LOG in SCRATCH_P4
- `11_test_run.sql`: record of the test calls and their results (the CSV files are not committed)
- `12_cleanup_phase4_scratch.sql`: drops SCRATCH_P4 and removes @STG_RETAIL360/scratch_p4/
- Evidence: docs/phase4_test_evidence.md. Notes for the requirement 4.25 and rows_rejected: docs/snowflake_notes.md

## Phase 4 verification (2026-12-12)
- After cleanup: no SCRATCH schema, LIST of scratch_p4/ empty, 0 scratch entries in the directory table (5 batch1/ files remain), local temp folder deleted
- RAW row counts 2040 / 202 / 25250 / 60369 / 9 (unchanged); real AUDIT_LOG 5 LOADED_MANUAL + 1 NO_NEW_FILES; SP_LOAD_RAW_FILES present

## Phase 0 verification (2026-12-10)
- `snow connection test -c retail360`: OK, role ROLE_ENGINEER, warehouse WH_RETAIL360, database RETAIL360
- Schemas present: RAW, STAGING, INTERMEDIATE, MARTS (plus PUBLIC). Roles present: ROLE_ENGINEER, ROLE_ANALYST
- No tables, stages or file formats exist yet in RETAIL360
- Ticked in checklist: 4.1-4.8, 4.20-4.22 (existing objects verified). Their scripts are still to be written in Phase 3 [8.2]

## How each script works (Phase 3)
- `01_roles_wh_db.sql`: record only. Creates ROLE_ENGINEER/ROLE_ANALYST, the standard X-Small WH_RETAIL360, database RETAIL360 and four schemas, and the grants (engineer all; analyst read-only on MARTS). Written with IF NOT EXISTS so it is re-runnable, but it needs ACCOUNTADMIN and is never part of the pipeline
- `02_file_formats_stage.sql`: creates FF_CSV_RAW (header skipped, comma, optional quotes, empty field -> NULL, no trimming, no escape handling, UTF-8) and the internal stage STG_RETAIL360 with a directory table
- `03_raw_tables.sql`: five all-VARCHAR tables in CSV column order plus `_source_file` and `_loaded_at`, no keys or NOT NULL, so duplicates and blanks load as-is
- `04_load_batch1.sql`: header lists the five `snow stage copy` upload commands; then refreshes the directory table and runs five `COPY INTO ... FROM (SELECT $1.., METADATA$FILENAME, CURRENT_TIMESTAMP())` statements, one per file
- `05_verify_raw_load.sql`: read-only. Stage listing, row counts vs CSV with PASS/FAIL, shape guard, five sample rows per table, defect counts vs manifest, COPY_HISTORY, warehouse credits

## Phase 3 verification results (2026-12-11)
- Stage: 5 files in batch1/ (customers 135,417 bytes; products 7,922; orders 953,196; order_items 1,453,878; promotions 417), also listed in the directory table; batch2/ empty
- Row counts (CSV data rows = RAW rows, 1 source file each): customers 2,040; products 202; orders 25,250; order_items 60,369; promotions 9; total 87,870. **5/5 PASS**, so duplicates are still in RAW
- Shape guard: 0 NULL keys, 0 NULL last-column values, 0 header rows loaded in all 5 tables. **5/5 PASS**
- COPY_HISTORY: 5 files, status Loaded, rows parsed = rows loaded for each, 0 errors
- Defects (data/batch1/_defects_manifest.json vs RAW), all **PASS**:
  | Defect | Manifest | In RAW |
  |---|---|---|
  | blank city (customers) | 20 | 20 (all NULL, 0 empty strings) |
  | blank email (customers, on duplicate copies) | 20 | 20 (all NULL, 0 empty strings) |
  | non-canonical status (orders, case/padding) | 250 | 250 (13 variants, e.g. `[completed ]`, `[COMPLETED]`, `[ Completed ]`) |
  Also: order_items.promotion_id NULL = 57,935 (matches the 57,935 empty fields counted in the CSV beforehand)
- Credits: the query was allowed for ROLE_ENGINEER; WH_RETAIL360 shows **0.000155 credits** over the last 3 days (the figure can lag; the user can confirm in Snowsight, Admin > Cost Management)

