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

## Next
- **User:** check snowflake/01_roles_wh_db.sql against what you ran by hand; optionally look at the stage and RAW tables in Snowsight
- Phase 4: AUDIT_LOG table, SP_ load procedure with error handling, Time Travel and zero-copy clone (4.23-4.25) - awaiting user go-ahead

## Issues
- **RESOLVED 2026-12-10 (was conflict with 4.20):** WH_RETAIL360 is `type: ADAPTIVE` (size and auto_suspend are null), owned by ACCOUNTADMIN. Requirement says X-Small with auto-suspend enabled. ROLE_ENGINEER cannot alter it (only USAGE and OPERATE). User ran snowflake/00_warehouse_fix_accountadmin.sql; verified STANDARD, X-Small, auto_suspend 60, auto_resume true, grants OK.
- RESOLVED: connection lives in the `snow` CLI config (`~/.snowflake/config.toml`, connection `retail360`, key-pair JWT). No `.env` exists yet; create it in Phase 5 only if the dbt profile needs env vars.
- RESOLVED in Phase 3: ROLE_ENGINEER created the file format, stage and 5 tables in RAW and loaded them, so its write access to RAW is proven. Write access to STAGING/INTERMEDIATE/MARTS is still to be proven in Phases 5-7.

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

