# Retail360: retail analytics data platform

An end-to-end data engineering project on Snowflake: synthetic retail data -> Snowflake RAW -> dbt (staging, intermediate, marts, snapshots) -> Streamlit in Snowflake dashboard,
loaded and refreshed with a stored procedure, a Task and a pipeline script. Built for the Retail360 capstone assignment ([docs/requirements.md](docs/requirements.md)).

**Business goal.** Give a retailer one trusted view of customers, orders, products, promotions and revenue: customer lifetime value and loyalty tier, sales by product and category,
order health (cancellations, returns, AOV, repeat purchases), low-stock and high-demand alerts, and the real uplift of promotions.

## State labels used in this README

Every number says which data state it describes:
- **after batch 1**: the first load, orders from 2024-01-01 to 2025-12-31, as-of date 2025-12-31.
- **after batch 2** (the **final** state): batch 1 plus the January 2026 refresh (1,000 new orders, price, loyalty, city and email changes, one new promotion), as-of date 2026-01-31.

## Architecture

```mermaid
flowchart LR
    GEN["generate_data.py<br/>(seeded)"] --> CSV["data/batch1, batch2<br/>CSV files"]
    CSV -- "snow stage copy" --> STG[("@STG_RETAIL360")]
    TSK["TSK_LOAD_RAW_DAILY<br/>(suspended)"] --> SP["SP_LOAD_RAW_FILES"]
    STG --> SP
    SP -- "COPY INTO" --> RAW["RAW<br/>(as loaded)"]
    SP --> AUD[("AUDIT_LOG")]
    RAW -- "dbt" --> STGL["STAGING<br/>stg_*"] --> INT["INTERMEDIATE<br/>int_*"] --> MARTS["MARTS<br/>dim_*, fct_*"]
    STGL --> SNAP["snap_customers<br/>snap_products"]
    MARTS --> APP["Streamlit in Snowflake<br/>dashboard"]
```

Diagram images (exported from the Mermaid source in [docs/erd.md](docs/erd.md)): source entities ERD ![Source entities](docs/diagrams/erd_source_entities.png)
layer flow ![Layer flow](docs/diagrams/layer_flow.png) marts star schema ![Marts star schema](docs/diagrams/marts_star_schema.png)
(the images currently in the repository were exported before the Mermaid labels were shortened and some labels are clipped by the exporter, for example `CUSTOMER` for CUSTOMERS; re-exporting from the updated `docs/erd.md` is pending; the Mermaid source is exact). Folder tree: [docs/project_structure.md](docs/project_structure.md).

## Tech stack

Snowflake (trial account) with the Snowflake CLI (`snow`, used for the command-line work the assignment calls SnowSQL; see the line under this paragraph), key-pair authentication; dbt Core 1.12.8 + dbt-snowflake 1.12.6 + dbt_utils 1.3.0; Python (pandas, numpy, Faker) for data generation;
Streamlit in Snowflake (container runtime) for the dashboard; Snowflake Task and Snowflake Scripting for loading.

**SnowSQL and the Snowflake CLI.** The assignment names SnowSQL for command-line work. This project used the Snowflake CLI (`snow`), the current successor to SnowSQL; SnowSQL itself was not used. The commands map one to one: `snowsql -c <connection> -q "<sql>"` = `snow sql -c retail360 -q "<sql>"`; `snowsql -f file.sql` = `snow sql -c retail360 -f file.sql`; SnowSQL `PUT file @stage` = `snow stage copy file @stage`.

## Prerequisites

- A Snowflake trial account with ACCOUNTADMIN access for the one-time admin setup.
- **Python 3.12** (developed with 3.12.10) and `git`.
- **Snowflake CLI (`snow`), version 3.35.0 used.** It is installed separately from the Python virtual environment (it is not in `requirements.txt`). Check with `snow --version`.
- A key pair for key-pair authentication (see step 3 below).

## Setup from zero

1. **Clone and create the environment** (PowerShell shown; use `source .venv/bin/activate` on macOS or Linux):
   ```
   git clone <your repository url> retail360
   cd retail360
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Create the Snowflake trial account.** In Snowsight, as ACCOUNTADMIN, create the objects documented in [snowflake/01_roles_wh_db.sql](snowflake/01_roles_wh_db.sql)
   (roles `ROLE_ENGINEER` and `ROLE_ANALYST`, warehouse `WH_RETAIL360`, database `RETAIL360`, schemas `RAW`, `STAGING`, `INTERMEDIATE`, `MARTS`, grants).
   Replace the `<your_user>` placeholder. If the new warehouse comes out as an ADAPTIVE warehouse, run [snowflake/00_warehouse_fix_accountadmin.sql](snowflake/00_warehouse_fix_accountadmin.sql) so it is a standard X-Small with auto-suspend.
   Script order and who runs each: [snowflake/README.md](snowflake/README.md).
3. **Key-pair authentication.** Generate an RSA key pair, store the private key **outside the repository**, and attach the public key to your Snowflake user. Then add a connection named `retail360`
   to the Snowflake CLI config (`~/.snowflake/config.toml`, role `ROLE_ENGINEER`, warehouse `WH_RETAIL360`, database `RETAIL360`). Test it: `snow connection test -c retail360`.
4. **dbt profile outside the repo.** Copy [dbt_retail360/profiles.yml.example](dbt_retail360/profiles.yml.example) to your user `.dbt` folder as `profiles.yml` and fill in the values (or export the `SNOWFLAKE_*` variables listed in `.env.example`).
   dbt does not read `.env` by itself. Then, from `dbt_retail360/`: `dbt deps` and `dbt debug`.
5. **Keep secrets out of the repo.** `.env`, `*.p8` and `profiles.yml` are git-ignored; never commit them. `dbt` and the Python scripts need the virtual environment active; `snow` does not (it is installed separately).

## Run end to end

Run from the repository root with the virtual environment active. Use plain `python` (not `python -I`) for the data scripts: they import `config.py` from their own folder.

```
# 1. Generate and profile the data (seeded; same files every time)
python data_generation/generate_data.py --batch 1
python data_generation/profile_data.py --batch 1

# 2. Create the Snowflake objects (as ROLE_ENGINEER)
snow sql -c retail360 -f snowflake/02_file_formats_stage.sql
snow sql -c retail360 -f snowflake/03_raw_tables.sql

# 3. Upload batch 1 and load it (the five snow stage copy commands are in the header of 04_load_batch1.sql)
snow sql -c retail360 -f snowflake/04_load_batch1.sql
snow sql -c retail360 -f snowflake/05_verify_raw_load.sql
snow sql -c retail360 -f snowflake/06_audit_log.sql
snow sql -c retail360 -f snowflake/07_sp_load_raw_files.sql
snow sql -c retail360 -f snowflake/08_backfill_and_smoke_test.sql

# 4. Build everything with dbt (models, tests, snapshots)
cd dbt_retail360
dbt deps
dbt build
cd ..

# 5. Back up the snapshot history before the refresh
snow sql -c retail360 -f snowflake/13_snapshot_backup.sql

# 6. Deploy the dashboard (from streamlit_app/; do NOT add --prune)
cd streamlit_app
snow streamlit deploy --replace -c retail360
```

Notes: the deploy prints a cosmetic "connection host" error at the end although the app is deployed ([docs/dashboard.md](docs/dashboard.md)). A dashboard viewer needs `GRANT USAGE ON STREAMLIT RETAIL360.MARTS.RETAIL360_DASHBOARD TO ROLE ROLE_ANALYST`.
Never run `dbt build --full-refresh` or `dbt snapshot --full-refresh`: it deletes snapshot history, which cannot be rebuilt.

## Run the batch 2 simulation

1. `python data_generation/generate_data.py --batch 2` and `python data_generation/profile_data.py --batch 2`.
2. Upload the five `data/batch2/*.csv` files to `@RETAIL360.RAW.STG_RETAIL360/batch2/` with `snow stage copy` (one command per file, no `--overwrite`).
3. Load them with the procedure, either by `CALL RETAIL360.RAW.SP_LOAD_RAW_FILES();` or by letting the Task run ([snowflake/14_task_load_raw_daily.sql](snowflake/14_task_load_raw_daily.sql); it is created suspended; a one-time `GRANT EXECUTE TASK ON ACCOUNT` is needed).
4. Run the pipeline: `python scripts/run_pipeline.py` (load step, two dbt passes, summary, exit code; `--help` lists the options).
5. Back up the new snapshot state with [snowflake/16_snapshot_backup_postbatch2.sql](snowflake/16_snapshot_backup_postbatch2.sql).
6. Evidence of exactly what happened in this project, with predictions written before the load: [docs/batch2_simulation_evidence.md](docs/batch2_simulation_evidence.md).

## Run the tests

| What | Command |
|---|---|
| dbt tests (generic, singular, custom, unit) | `cd dbt_retail360` then `dbt test` (details: [docs/testing.md](docs/testing.md)) |
| Everything in one go | `dbt build` |
| Script unit tests | `python -m unittest discover -s scripts/tests -v` (34 tests, takes about a minute) |
| Data dictionary check | `python scripts/build_data_dictionary.py --check` (after `dbt docs generate`) |
| Dashboard queries against Snowflake | `python streamlit_app/tests/run_queries.py` |
| Data profile gate | `python data_generation/profile_data.py --batch 1` (exit code 1 if a target is missed) |

**Reproducibility check.** The generator is seeded (`SEED = 360`): the same files come out every time. A Windows `git clone` with `core.autocrlf true` turns the committed LF line endings into CRLF, so hashes
of the checked-out files differ from freshly generated ones. To compare SHA-256 hashes, clone with `git clone -c core.autocrlf=false` (or compare after normalising line endings).
In a fresh clone on 2026-12-13 the five batch 1 CSVs and both JSON files were byte-identical to the originals.

## Results

### Row counts

| Layer / table | after batch 1 | after batch 2 (final) |
|---|---|---|
| RAW customers / products / orders / order_items / promotions | 2,040 / 202 / 25,250 / 60,369 / 9 (duplicates still present) | 2,155 / 232 / 26,260 / 62,745 / 10 |
| STAGING (deduplicated) | 2,000 / 200 / 25,000 / 59,771 / 8 | 2,000 / 200 / 26,000 / 62,123 / 9 |
| MARTS dim_customers / dim_products / dim_promotions | 2,000 / 200 / 8 | 2,000 / 200 / 9 |
| MARTS fct_orders / fct_order_items | 25,000 / 59,771 | 26,000 / 62,123 |
| Snapshots snap_customers / snap_products | 2,000 / 200 (baseline) | 2,115 / 230 (115 and 30 closed versions) |
| AUDIT_LOG | 10 rows just before batch 2 was loaded (5 manual backfill rows + 5 NO_NEW_FILES runs) | 16 rows on 2026-12-13 (adds the 5 LOADED batch 2 files and 1 more NO_NEW_FILES run) |

### Key metrics

| Metric | after batch 1 | after batch 2 (final) |
|---|---|---|
| Net revenue (Completed orders only) | 7,152,291.73 | **7,433,389.45** |
| Orders: Completed / Cancelled / Returned | 22,375 / 1,625 / 1,000 | 23,270 / 1,690 / 1,040 |
| Cancellation rate / return rate (all orders as denominator) | 6.50% / 4.00% | 6.50% / 4.00% |
| Average order value (Completed) | 319.66 | **319.44** |
| Repeat purchase rate (customers with 2+ Completed orders / 1+) | 85.7% (1,466 / 1,711) | **86.0%** |
| Loyalty tiers Bronze / Silver / Gold | 1,194 / 588 / 218 | 1,194 / 588 / 218 (36 customers changed tier, 9 in each direction, so totals are unchanged) |
| LOW_STOCK / HIGH_DEMAND products | 10 / 10 | 10 / 10 |
| Top customer (id 1297) lifetime value | 134,546.18 | **138,863.02** |
| Promotion uplift (promotions 1 to 8) | 56.1, 51.1, 53.6, 139.2, 41.4, 42.3, 124.1, 54.9 % | moved by 0.3 to 2.1 points |
| Promotion 9 uplift (Home, 20%, January 2026) | not in the data | **+73.2%** (the model's figure: baseline = every day outside the Home windows over 2024-01-01 to 2026-01-31, D7). The +89.8% I predicted came from the batch 2 profile report, whose baseline is January 2026 only; see the caveat below |

### Test totals

| What | after batch 1 | after batch 2 (final) |
|---|---|---|
| Whole-project `dbt test` | 254 / 254 pass (249 data tests + 5 unit tests) | not re-run as `dbt test` alone |
| Full pipeline run (models, snapshots, tests, unit tests) | not applicable | **270 / 270 nodes pass, exit 0** (135 + 135 over two passes), plus an idempotency run that wrote 0 new snapshot rows |
| Script unit tests | | 34 pass (2026-12-13) |
| Dashboard query check (`run_queries.py`) | 65 / 65 MATCH | not re-run by script; the owner compared the dashboard by eye with the batch 2 evidence after "Refresh data": everything matched |

On the first real refresh two cross-layer tests failed in pass 1, by design stopping the run; the cause and the fix (`--indirect-selection cautious`) are in the evidence file and in [docs/lessons_and_viva_notes.md](docs/lessons_and_viva_notes.md).

### Credit cost summary (read by the project owner from ACCOUNT_USAGE on 2026-12-13, after batch 2)

| Item | Credits |
|---|---|
| WH_RETAIL360 warehouse: Dec 10 / Dec 12 / Dec 13 (Dec 13 as read on 2026-12-13; a later read gave 1.416, see below) | 0.060 / 1.110 / 1.034 |
| Compute pool for the dashboard (container services): Dec 12 / Dec 13 | 1.875 / 0.867 |
| **All services, whole project so far** | **about 5.2 credits** |

A live INFORMATION_SCHEMA read on 2026-12-14 shows 1.416 credits for Dec 13: the owner's 1.034 was read from ACCOUNT_USAGE earlier, while that day was still accumulating, so both figures are right at their time of reading (explained in [docs/automation.md](docs/automation.md)). Batch 2 work added about 0.54 warehouse credits and about 0.58 compute-pool credits. The compute pool, not the warehouse, is the main cost. Details: [docs/automation.md](docs/automation.md).

### Screenshots, final state: dashboard after batch 2 (as-of 2026-01-31)

Taken in Snowsight after the batch 2 refresh and "Refresh data". The owner compared the dashboard with [docs/batch2_simulation_evidence.md](docs/batch2_simulation_evidence.md) section 2.4: everything matched
(for example net revenue 7,433,389.45, 23,270 Completed orders, AOV 319.44, repeat rate 86.0%, top customer 1297 with 138,863.02, LOW_STOCK 10, HIGH_DEMAND 10, promotion 9 in the uplift chart).
The app also loaded for ROLE_ANALYST (no screenshot of that view was taken).

| Page (after batch 2) | Screenshot |
|---|---|
| Customer 360, filters and notes, as-of 2026-01-31 | ![Customer 360 after batch 2](docs/screenshots/batch2_01_customer360.png) |
| Customer 360, tiers 1194 / 588 / 218 and top 10 customers | ![Customer 360 tiers and top 10 after batch 2](docs/screenshots/batch2_05_customer360_tiers_top10.png) |
| Sales and revenue, KPIs | ![Sales KPIs after batch 2](docs/screenshots/batch2_02_sales.png) |
| Sales and revenue, trend to 2026-01 and top products | ![Sales trend after batch 2](docs/screenshots/batch2_06_sales_trend_top_products.png) |
| Inventory monitoring, counts and as-of date | ![Inventory after batch 2](docs/screenshots/batch2_03_inventory.png) |
| Inventory monitoring, LOW_STOCK and HIGH_DEMAND tables | ![Inventory alert tables after batch 2](docs/screenshots/batch2_07_inventory_alert_tables.png) |
| Promotion impact, notes and seasonality caveat | ![Promotion impact after batch 2](docs/screenshots/batch2_04_promotion.png) |
| Promotion impact, uplift chart and table including promotion 9 | ![Promotion uplift after batch 2](docs/screenshots/batch2_08_promotion_uplift_table.png) |

### Screenshots, earlier state: dashboard after batch 1 (as-of 2025-12-31)

Kept as the "after batch 1" evidence; compare with the table above to see the refresh.

| Page (after batch 1) | Screenshot |
|---|---|
| Customer 360, filters | ![Customer 360 filters](docs/screenshots/batch1_01_customer360_filters.png) |
| Customer 360, tiers and top customers | ![Customer 360 overview](docs/screenshots/batch1_02_customer360_overview.png) |
| Sales and revenue, KPIs | ![Sales KPIs](docs/screenshots/batch1_03_sales_kpis.png) |
| Sales and revenue, trend | ![Revenue trend](docs/screenshots/batch1_04_sales_revenue_trend.png) |
| Sales and revenue, top products | ![Top products](docs/screenshots/batch1_05_sales_top_products.png) |
| Inventory monitoring | ![Inventory alerts](docs/screenshots/batch1_06_inventory_alerts.png) |
| Promotion impact, notes | ![Promotion caveat](docs/screenshots/batch1_07_promotion_caveat.png) |
| Promotion impact, uplift | ![Promotion uplift](docs/screenshots/batch1_08_promotion_uplift.png) |
| dbt lineage graph (saved before batch 2; the model graph is unchanged) | ![Lineage](docs/lineage_graph.png) |

## Key decisions (D1 to D13, full text in [docs/data_model.md](docs/data_model.md) section 4)

| ID | Decision |
|---|---|
| D1 | Only Completed orders count toward revenue, LTV, AOV and units sold. Cancelled and Returned orders are kept for order-health metrics |
| D2 | Loyalty tier from loyalty_score: Bronze 0-39, Silver 40-69, Gold 70-100 |
| D3 | `as_of_date` = the latest order date, held in a dbt variable (so batch 2 moves it forward) |
| D4 | HIGH_DEMAND = last-30-day units at or above the 95th percentile of all products, and above 0 |
| D5 | LOW_STOCK = stock below reorder level; days of stock left is NULL when there were no recent sales |
| D6 | A promotion is tagged on an item when the category matches and the date is in the window; `unit_price` is the discounted price; same-category windows never overlap |
| D7 | Uplift baseline = average daily sales on days outside any window for that category (see the caveat below) |
| D8 | Cancellation and return rates use all orders as the denominator |
| D9 | Repeat flag = a customer-month with a Completed order that is not the customer's first; repeat rate = customers with 2+ Completed orders / customers with 1+ |
| D10 | 6 categories, about 2,000 customers, 200 products, 25,000 orders, 2024-01-01 to 2025-12-31, 8 promotions; batch 2 = about 1,000 January 2026 orders and some changes |
| D11 | Integer ids and DATE type for dates |
| D12 | RAW business columns are all VARCHAR plus `_source_file` and `_loaded_at`; staging casts types |
| D13 | About 1% controlled defects injected (duplicates, mixed-case or padded status and category, blank city or email) |

## Known limitations

- **The dashboard runs with its owner's rights.** The app runs as `ROLE_ENGINEER`, which can read RAW, STAGING and INTERMEDIATE too. "MARTS only" is enforced by code and by `streamlit_app/tests/run_queries.py`, not by Snowflake. A production setup would use a dedicated role with SELECT on MARTS only ([docs/dashboard.md](docs/dashboard.md)).
- **Transient marts versus permanent snapshots.** dbt creates staging, intermediate and mart tables as TRANSIENT (1 day of Time Travel, no fail-safe), which is fine because they can be rebuilt. The two snapshot tables are permanent and have zero-copy backup clones in INTERMEDIATE, because snapshot history cannot be rebuilt.
- **Time Travel is 1 day** on every object, so it is a short-term safety net, not a backup. The snapshot backups are the real protection for history.
- **Current-values caveat.** Loyalty tier, city and product category on every dashboard page are the CURRENT values: old orders appear under the customer's current tier and the product's current category. History is in the snapshots and is not shown in the dashboard.
- **Snapshot dates are run times.** `dbt_valid_from` is the UTC time the snapshot command ran, not the business date of the change, because the source has no reliable "changed on" date.
- **Uplift baseline (D7).** Uplift compares promotion days with other days of the same category over the whole data range. Festive peaks also raise sales on non-promotion days, so uplift is a comparison and not proof that the promotion caused the lift. The Promotion impact page says so. Promotion 9 has two figures with two baselines: **+73.2%** is the dbt model and dashboard figure (whole data range, 2024-01-01 to 2026-01-31, D7); **+89.8%** is the figure in `docs/data_profile_batch2.md`, which compares the promotion days only with the other days of January 2026. Both are correct for their own definition; the dashboard and this README use +73.2%.
- **Container runtime and the compute pool cost.** The app runs on the container runtime on the system compute pool. Stopping the app does NOT suspend the pool, and an active pool costs about 0.11 credit per hour. **Rule: after every dashboard session run `SHOW COMPUTE POOLS` and, if `SYSTEM_COMPUTE_POOL_CPU` is ACTIVE, suspend it** (`ALTER COMPUTE POOL SYSTEM_COMPUTE_POOL_CPU SUSPEND;`, auto-resume is on).
- **Never deploy the app with `--prune`** unless every file the runtime needs is in the artifacts list; one such deploy deleted `pyproject.toml` and the app failed to start.
- **The Task is suspended (read with SHOW TASKS on 2026-12-14).** `TSK_LOAD_RAW_DAILY` has the schedule `USING CRON 30 6 * * * Asia/Kolkata` (daily 06:30 IST) and calls `SP_LOAD_RAW_FILES()`, but it is SUSPENDED by decision (last suspended 2026-12-13 03:15:22, account time zone), so **nothing loads on its own today**: a file placed on the stage is loaded only by `CALL RETAIL360.RAW.SP_LOAD_RAW_FILES();`, `EXECUTE TASK` or after `ALTER TASK ... RESUME`. A suspended Task uses no credits. The batch 2 files WERE loaded by a genuinely scheduled run (`SCHEDULED_FROM = SCHEDULE`, 2026-12-13 03:14:27, 9 s, SUCCEEDED); for that one run the schedule was temporarily set to every 2 minutes, then the task was suspended and the 06:30 cron restored.
- **Row-shape limit in loading.** `ERROR_ON_COLUMN_COUNT_MISMATCH` is ignored when COPY transforms with a SELECT, so rows with too few or many fields still load; they are caught by verification and by dbt, not by the procedure ([docs/snowflake_notes.md](docs/snowflake_notes.md)).
- **Out of scope:** the optional Power BI view (requirement 6.11).

## Security notes

- **No credentials, account identifier, key file or key path is stored in any file in this repository or in any commit.** The private key (`*.p8`), `.env` and the dbt `profiles.yml` are git-ignored and kept outside the repo. The Snowflake connection lives in the CLI config in the user's home folder.
- The scripts and the pipeline log redact hosts and URLs. `.env.example` and `profiles.yml.example` hold placeholders only.
- **One known exposure in git metadata:** the author and committer **email** in the commit metadata contains the project owner's Snowflake username. It is not in any file or commit message. Git history was deliberately **not rewritten**.
  **Before publishing the repository publicly,** set a no-reply address for future commits (`git config user.email "<your-no-reply-address>"`) and decide whether to rewrite or publish a fresh history.
- A secret scan of the working tree and the full git history (2026-12-13) found no account identifier, key file name, key path, private key marker or Windows user folder.

## Documentation index

[docs/requirements_traceability.md](docs/requirements_traceability.md) (every requirement -> file -> evidence, KPI map) | [docs/data_dictionary.md](docs/data_dictionary.md) | [docs/erd.md](docs/erd.md) |
[docs/project_structure.md](docs/project_structure.md) | [snowflake/README.md](snowflake/README.md) | [docs/object_inventory.md](docs/object_inventory.md) | [docs/data_model.md](docs/data_model.md) |
[docs/data_generation.md](docs/data_generation.md) | [docs/testing.md](docs/testing.md) | [docs/dashboard.md](docs/dashboard.md) | [docs/automation.md](docs/automation.md) |
[docs/batch2_simulation_evidence.md](docs/batch2_simulation_evidence.md) | [docs/lessons_and_viva_notes.md](docs/lessons_and_viva_notes.md) | [docs/SUBMISSION.md](docs/SUBMISSION.md) | dbt docs: [docs/dbt_docs_static.html](docs/dbt_docs_static.html)
