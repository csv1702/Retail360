# Batch 2 simulation: evidence (Phase 11 part B)

Requirements 7.4 (second batch loaded), 7.5 (new orders and items, price and loyalty changes), 7.6 (pipeline refreshed),
7.7 (snapshots captured the changes), 7.8-7.10 (monitoring). No account identifier, user name or URL is in this file.
Times are in the account time zone (UTC-08:00).

## 1. Predictions (written BEFORE anything from batch 2 was loaded)

Source: `data/batch2/*.csv` read-only, `_generator_meta.json`, `_defects_manifest.json`. The five CSVs were hashed first
(SHA-256 below) so it can be shown later that they were not edited.

| File | SHA-256 |
|---|---|
| customers.csv | b75b68c7834bfe0c38f4118d04cf971f23ece833983545159c3542df89ba279e |
| products.csv | 8e6898d0f9916be05966bd4adf4b56032ce7c9a24d6dedb37eb9ba9b299bd147 |
| orders.csv | 4c9e321a2fb992cf8d37916feba4d74839dcd69565a502bbbfcc7658e92d8111 |
| order_items.csv | 63a8cc79b30ae46209db459c549474621cd08da36c589ef9cf0304b6f8cc7c4d |
| promotions.csv | d33ed6e8f2a8ef28b3399b5dcfe12cc2bfc0bee47a9b620820308d6d96363828 |

### Preflight state (2026-12-13, before the load, Time Travel reference T0 = 2026-12-13 03:06:46 -08:00)
- Snapshots: snap_customers 2000 rows (2000 open), fingerprint 1834249477094937886; snap_products 200 (200 open), -3754103602830875820.
  The two baseline backups are identical (same counts, same fingerprints). Fingerprint = HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to).
- RAW 2040 / 202 / 25250 / 60369 / 9; staging 2000 / 200 / 25000 / 59771 / 8; intermediate 2000 / 12805 / 200 / 8;
  marts dim_customers 2000, dim_products 200, dim_promotions 8, fct_orders 25000, fct_order_items 59771.
- as_of_date 2025-12-31; net revenue 7,152,291.73; tiers Bronze/Silver/Gold 1194/588/218; LOW_STOCK 10; HIGH_DEMAND 10; 8 promotions.
- `LIST` of `batch2/` on the stage: empty; directory table: 0 batch2 rows. Task TSK_LOAD_RAW_DAILY: suspended, schedule `USING CRON 30 6 * * * Asia/Kolkata`.
- Earlier manual `EXECUTE TASK` run, read from task history: SCHEDULED_FROM = `EXECUTE TASK` (not the word MANUAL).

### Rows per file and expected load

| File | Rows in file | Distinct keys | Notes |
|---|---|---|---|
| customers.csv | 115 | 115 | 100 loyalty-score changes (36 cross a tier boundary: 18 up, 18 down), 10 city changes, 5 email changes, no customer twice, no defects |
| products.csv | 30 | 30 | 30 price changes (24 up 5-15%, 6 down 5-12%); category and stock unchanged |
| orders.csv | 1010 | 1000 (ids 25001-26000) | 10 exact duplicate rows + 10 status case/padding defects. After cleaning: Completed 895, Cancelled 65, Returned 40. Dates 2026-01-01 to 2026-01-31 |
| order_items.csv | 2376 | 2352 (ids 59772-62123) | 24 exact duplicates; 280 distinct items carry a promotion_id; every item belongs to a new order |
| promotions.csv | 1 | 1 | promotion 9: Home, 20%, 2026-01-12 to 2026-01-21 |

- **AUDIT_LOG** (load run): 5 new rows, status LOADED, rows_loaded 115 / 30 / 1010 / 2376 / 1, rows_rejected 0, file_name `batch2/<name>.csv`. A scheduled tick after the load would add a NO_NEW_FILES row.
- **RAW after load:** customers 2155, products 232, orders 26260, order_items 62745, promotions 10.
- **Staging:** customers 2000, products 200, orders 26000, order_items 62123, promotions 9. Latest `_loaded_at` wins, so the 30 new prices, 100 new loyalty scores, 10 cities and 5 emails appear in stg_.
- **Intermediate / marts:** as_of_date 2026-01-31; fct_orders 26000; fct_order_items 62123; dim_customers 2000; dim_products 200; dim_promotions 9.
- **Net revenue:** 7,152,291.73 + 281,097.72 (sum of order_total of the 895 Completed January orders) = **7,433,389.45**.
- **Tiers:** the 36 crossings are 18 up and 18 down, and my calculation from the files gives tier counts **unchanged at 1194 / 588 / 218**. This is an arithmetic result (flows cancel), not an assumption, but it looks unusual: the real result will be checked against it.
- **Promotion 9 uplift:** about +89.8% (the figure in data_profile_batch2.md, which uses a **January-2026-only** baseline; the dbt model uses the whole data range, so it later gave +73.2%, see section 3 row A). Unit uplift is also stored.
- **30-day window** for the stock flags: 2026-01-02 to 2026-01-31 (as_of_date minus 29 days). LOW_STOCK stays 10 (stock and reorder level did not change); HIGH_DEMAND may move.
- **Snapshots:** snap_customers 2115 total, 2000 current, 115 closed; snap_products 230 total, 200 current, 30 closed. Every unchanged key (1885 customers, 170 products) keeps exactly 1 version.
  Closed versions equal the number of changed rows because every changed row in batch 2 contains a genuine change (the generator picks defect-free rows).
- **Hard-coded values in custom tests:** none depend on the row counts. The data-health checks use bands (cancel 5-8%, return 3-5%, top 20% share >= 60%); January cancel 6.5% and return 4.0% keep them in band. There is no test on the promotion uplift value.

### How the dbt passes are run (so nothing is missed or run twice)
The script's own selections, run separately with its `--select` option, which runs ONE dbt build with exactly that selection:
- Pass 1: `run_pipeline.py --skip-load --select path:models/staging path:models/intermediate` (137 nodes)
- Pass 2: `run_pipeline.py --skip-load --select` is not usable for "everything except pass 1" (the script only builds `--select` lists), so pass 2 is run with
  `dbt build --exclude path:models/staging path:models/intermediate` directly from the dbt project folder (133 nodes). This is the identical selection the script uses for pass 2.
- The node counts (137 + 133 = 270, none in both) were proven in part A. After pass 2 the two `run_results.json` node sets are compared for overlap.

## 2. Results (2026-12-13)

Everything in section 1 above is unchanged from before the load. This section records what happened.

### 2.1 Upload and scheduled load
- Five CSVs uploaded to `batch2/` with `snow stage copy` (no overwrite, no auto-compress). Stage sizes and MD5 hashes equal the local files
  (7750 / 1219 / 38627 / 59009 / 101 bytes). One upload printed a read-timeout retry and then finished normally. The two JSON files were not staged.
- Task `TSK_LOAD_RAW_DAILY` (suspended) got `SET SCHEDULE = '2 MINUTE'`, was resumed at 03:12:27, and **ran from the schedule** at 03:14:27,
  finished at 03:14:36 (about 9 seconds, SUCCEEDED, `SCHEDULED_FROM = SCHEDULE`). It was suspended at 03:15:22, before the next tick (03:16:27), so only one scheduled run fired.
  Original schedule `USING CRON 30 6 * * * Asia/Kolkata` restored; `SHOW TASKS` says suspended.
- `SCHEDULED_FROM` was read from history first: the earlier manual run says `EXECUTE TASK`, a scheduled one says `SCHEDULE`.
- AUDIT_LOG: 5 rows, all LOADED, rows_rejected 0, rows_loaded **115 / 30 / 1010 / 2376 / 1**, each with a query_id. Equal to the prediction.
- RAW counts: 2155 / 232 / 26260 / 62745 / 10. Time Travel at T0 (2026-12-13 03:06:46 -08:00): 2040 / 202 / 25250 / 60369 / 9. Equal to the prediction.

### 2.2 Pipeline
- **Pass 1** (staging and intermediate, 137 nodes as then selected): 135 pass, **2 failed** (details in section 3, row C). Pass 1 was stopped there and pass 2 was held for review.
- Staging checks after pass 1: customers 2000, products 200, orders 26000 (Completed 23270, Cancelled 1690, Returned 1040), order_items 62123, promotions 9.
  Compared with the live snapshot rows: 30 prices, 100 loyalty scores, 10 cities and 5 emails differ, exactly the predicted counts. Snapshots were untouched (fingerprints unchanged).
- **Pass 2** (`dbt build --exclude path:models/staging path:models/intermediate`): 133 pass, 0 warn, 0 error (1 NO-OP: the dashboard exposure).
- The two failed tests were then re-run once: both passed against the rebuilt marts. No other node failed or warned.

### 2.3 Snapshot proof

| | snap_customers | snap_products |
|---|---|---|
| Total / open / closed | 2115 / 2000 / 115 | 230 / 200 / 30 |
| Keys with 1 version / 2 versions | 1885 / 115 | 170 / 30 |
| Fingerprint (after batch 2) | 2959156430262323637 | 710202166542055668 |

- **Version chain:** for every changed key the old `dbt_valid_to` equals the new `dbt_valid_from`: 0 gaps or overlaps, 0 keys without exactly one open version, 0 intervals that end before they start.
- **Reconciliation against the files:** for every changed key the open version has the batch 2 value and the closed version has the batch 1 value: 0 mismatches in the new version, 0 in the old version, for both tables. No closed version belongs to a key that is not in the batch 2 file.
- **Examples:** product 2 price 46.43 to 49.53; customer 77 loyalty score 67 to 73 (Silver to Gold, and `dim_customers` shows 73 and Gold);
  customer 1693 city Mumbai to Indore; customer 1166 email `hritikmandal1166@yahoo.com` to `hritikmandal1166.updated@yahoo.com`.
- **Tier changes (corrected query):** 36 customers changed tier: **Bronze to Silver 9, Silver to Gold 9, Gold to Silver 9, Silver to Bronze 9**. `dim_customers` shows the new tier and score for all 36.
  The first run of this query printed 0 for "Silver to Gold" because of a string comparison written wrongly (it compared the tier names as text with `>`). The move table above uses plain `old -> new` pairs and is the correct figure.
  Tier totals stay 1194 / 588 / 218 because the same number of customers moved in each direction (9 + 9 in and 9 + 9 out of Silver), as the prediction said.
- **`dbt_valid_from` is a run time, not a business date, and it is in UTC.** The baseline versions carry 2026-12-12 11:16 and the batch 2 versions 2026-12-13 11:27. The account clock at that moment read 03:27 (-08:00), so the stored time is **8 hours ahead of the account clock** (it is UTC).
  Batch 2 describes January 2026, yet the new versions say December 2026, because the source has no reliable "changed on" date. The `check` strategy only notices that a value differs and stamps the time the snapshot command ran.
  So the history says "we saw this change at this moment", not "this change happened at this moment". (The script's own log lines use the PC's local clock, a third time zone, so log times and database times differ.)
- **Backups:** post-batch-2 clones `INTERMEDIATE.SNAP_CUSTOMERS_POSTBATCH2_BACKUP` and `SNAP_PRODUCTS_POSTBATCH2_BACKUP` (`snowflake/16_snapshot_backup_postbatch2.sql`, `IF NOT EXISTS`) equal the live snapshots (2115 / 230 rows, same fingerprints), permanent tables.
  The baseline backups are unchanged: 2000 and 200 rows, fingerprints 1834249477094937886 and -3754103602830875820 (checked right after the load and again after the idempotency run).

### 2.4 Cross-layer numbers (after the refresh)

| Item | Predicted | Result |
|---|---|---|
| as_of_date | 2026-01-31 | 2026-01-31 |
| fct_orders / fct_order_items | 26000 / 62123 | 26000 / 62123 |
| dim_customers / dim_products / dim_promotions | 2000 / 200 / 9 | 2000 / 200 / 9 |
| Net revenue (Completed) | 7,433,389.45 | 7,433,389.45 (January alone 281,097.72) |
| Tiers Bronze / Silver / Gold | 1194 / 588 / 218 | 1194 / 588 / 218 |
| LOW_STOCK / HIGH_DEMAND | 10 / 10 (HIGH_DEMAND may move) | 10 / 10; lists equal the batch 2 profile |
| January cancel / return rate | 6.5% / 4.0% | 6.50% / 4.00% (overall also 6.50 / 4.00) |
| Promotion 9 uplift | about +89.8% (profile report, January-only baseline) | **+73.2%** (dbt model and dashboard, whole-range baseline, D7; see section 3, row A) |

Other values: top customer 1297 with 138,863.02; overall AOV (Completed) 319.44; overall repeat rate (2+ / 1+ Completed orders) 86.0%.
Promotion 9 (Home, 20%): average daily revenue during 2,485.29, outside 1,435.17, 10 days during, 745 outside; unit uplift +131.7%.

### 2.5 Selection fix and idempotency run
- **Fix:** both dbt passes now use `--indirect-selection cautious`, so a test that reads a mart waits for pass 2. Tests that moved: exactly the 2 that failed. See section 3, row C, and `docs/automation.md`.
- **Node coverage, by type** (`dbt ls`): whole project 276 = 14 models + 2 snapshots + 249 tests + 5 unit tests + 5 sources + 1 exposure.
  Pass 1 = 140 listed (9 models, 121 tests, 5 unit tests, 5 sources); pass 2 = 136 listed (5 models, 2 snapshots, 128 tests, 1 exposure). In both: 0. In neither: 0.
  The script does not execute sources or exposures, so executed nodes are 135 + 135 = **270**; the difference of 6 to the `dbt ls` count is exactly the 5 sources and the 1 exposure (checked as a set, not only as a number).
  With the old selection the same detector finds the 2 mart-reading tests in pass 1; with the fix it finds none.
- **Idempotency run** (`run_pipeline.py`, full default run, fixed script): the load step said "no new files; nothing loaded" (one NO_NEW_FILES audit row), pass 1 135/135, pass 2 135/135,
  270 nodes, none twice, exit 0. Both snapshots wrote 0 rows. Fingerprints equal the post-batch-2 values (2959156430262323637 and 710202166542055668) and equal the post-batch-2 backups.
  RAW counts unchanged (2155 / 232 / 26260 / 62745 / 10), net revenue unchanged (7,433,389.45).

## 3. Differences and explanations

| # | What differed from the prediction | Explanation | Effect |
|---|---|---|---|
| A | Promotion 9 uplift is **+73.2%**, predicted about +89.8% | The prediction copied the batch 2 profile report, which compares the promotion days with the other days of **January 2026 only** (outside average 1,309). The dbt model compares with the **whole data range** 2024-01-01 to 2026-01-31 (outside average 1,435), as decision D7 defines and as the dashboard notes say. Both figures were reproduced from the marts: 2,485.29 / 1,435.17 = +73.2%, and 2,485.29 / 1,309.17 = +89.8%. | None on the model. The prediction used the wrong baseline. See the D7 note in `docs/data_model.md` (seasonal and festive peaks can raise the outside-window average, so uplift is a comparison, not proof of cause) |
| B | Uplifts of promotions 1 to 8 moved slightly: promo 1 56.1 to 56.5, 2 51.1 to 52.5, 3 53.6 to 53.9, 4 139.2 to 139.8, 5 41.4 to 42.2, 6 42.3 to 42.9, 7 124.1 to 126.2, 8 54.9 to 55.5 | The whole-range "outside" baseline now includes the 31 January 2026 days, so each category's outside average changed a little. It was not listed in the predictions. | Expected, small, and the same direction logic for every promotion |
| C | **Pass 1 had 2 failed tests** (not predicted). `assert_marts_row_counts_match_staging` returned 3 rows (fct_orders 25000 vs 26000, fct_order_items 59771 vs 62123, dim_promotions 8 vs 9). `assert_fct_orders_repeat_months_match_int_order_metrics` returned 513 rows | Cause: both tests read a mart **and** a staging or intermediate table, and the path selection of pass 1 pulled them in. In pass 1 the new staging data already existed but the marts were still the old ones, so the comparison had to fail. All 513 rows were customer-months of 2026-01 (none older), all "only in int_order_metrics". Part A did not show it because no data changed then. Not a data problem. | Pass 1 stopped by design before the marts and snapshots were touched. After pass 2 both tests passed once (re-run, 2 of 2 pass). **Fix:** `--indirect-selection cautious` in both passes plus unit tests (`scripts/tests`) that fail if a mart-reading test is in pass 1 |
| D | Node counts: the script now runs 135 + 135, earlier documentation said 137 + 133 | The two moved tests changed sides (pass 1 loses 2, pass 2 gains 2). Whole project is still 270 executed nodes | Documentation updated in `docs/automation.md` |
| E | Time of a snapshot version is not a business date, and is in UTC | See section 2.3. Not a difference from a prediction, but easy to misread: new versions say 2026-12-13 for changes that belong to January 2026 | Explained here. Not checked: whether the dashboard text already says it |
| F | First tier-change query printed 0 for "Silver to Gold" | A wrong string comparison in my query (tier names compared as text). Re-run with plain old-to-new pairs gives 9 | Corrected figures in section 2.3, noted in `docs/PROGRESS.md` |

No other difference: row counts per layer, audit rows, snapshot counts, net revenue, tier totals, flags, as_of_date and rates all equal their predictions.

## 4. Monitoring (7.8-7.10)
Final numbers are recorded in `docs/automation.md` (section 5, "Monitoring, final numbers"); that is the single place for them. Summary:
- **Task history (7.8):** two SUCCEEDED runs, 02:20:14 (3 s, manual) and 03:14:27 (9 s, scheduled), no errors. In `ACCOUNT_USAGE.TASK_HISTORY` the column `SCHEDULED_FROM` reads `EXECUTE_TASK` and `SCHEDULE`;
  `INFORMATION_SCHEMA.TASK_HISTORY` writes the manual value with a space (`EXECUTE TASK`), so the two sources spell it differently.
- **Query history (7.9):** the five COPY statements took 0.5 to 0.7 s each; the scheduled `CALL` took 7.8 s; about 1,900 dbt statements in the two hours of the build, none failed.
- **Credits (7.10):** WH_RETAIL360 1.034 on Dec 13 (0.499 before part B), all services about 5.2 credits in total. Part B added about 0.54 warehouse credits and about 0.58 compute-pool credits.
  The compute pool was still ACTIVE after the app was stopped; see the runbook rule at the top of `docs/automation.md`.
