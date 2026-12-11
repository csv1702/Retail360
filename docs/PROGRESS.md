# Retail360 Progress

## Done
- Snowflake account set up (trial) with key-pair authentication; `snow` CLI connection exists
- Database RETAIL360 with schemas RAW, STAGING, INTERMEDIATE, MARTS exist
- Warehouse WH_RETAIL360 (X-Small, auto-suspend) exists
- Roles ROLE_ENGINEER and ROLE_ANALYST exist
- Phase 0 complete: connection, schemas, roles, grants and warehouse (standard X-Small, auto-suspend 60s) verified
- Phase 1 complete (2026-12-11): docs/data_model.md with 5 entities, Mermaid ERD, KPI definitions and decisions D1-D13 all resolved. Ticked 2.1-2.8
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

## Next
- Phase 2: data generation (seeded generator for batch 1 and batch 2, profiling report) - awaiting user go-ahead

## Issues
- **RESOLVED 2026-12-10 (was conflict with 4.20):** WH_RETAIL360 is `type: ADAPTIVE` (size and auto_suspend are null), owned by ACCOUNTADMIN. Requirement says X-Small with auto-suspend enabled. ROLE_ENGINEER cannot alter it (only USAGE and OPERATE). User ran snowflake/00_warehouse_fix_accountadmin.sql; verified STANDARD, X-Small, auto_suspend 60, auto_resume true, grants OK.
- RESOLVED: connection lives in the `snow` CLI config (`~/.snowflake/config.toml`, connection `retail360`, key-pair JWT). No `.env` exists yet; create it in Phase 5 only if the dbt profile needs env vars.
- ROLE_ANALYST has future SELECT grants on MARTS tables and views (good for 4.22), but ROLE_ENGINEER's write grants were seen only at schema level (CREATE/MODIFY); table-level privileges will be confirmed in Phase 3.

## Phase 0 verification (2026-12-10)
- `snow connection test -c retail360`: OK, role ROLE_ENGINEER, warehouse WH_RETAIL360, database RETAIL360
- Schemas present: RAW, STAGING, INTERMEDIATE, MARTS (plus PUBLIC). Roles present: ROLE_ENGINEER, ROLE_ANALYST
- No tables, stages or file formats exist yet in RETAIL360
- Ticked in checklist: 4.1-4.8, 4.20-4.22 (existing objects verified). Their scripts are still to be written in Phase 3 [8.2]
