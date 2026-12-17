# Snowflake scripts (run order)

Satisfies deliverable 8.2. Run with the Snowflake CLI connection `retail360`: `snow sql -c retail360 -f snowflake/<file>.sql`.
Every script sets its own role at the top. "Re-runnable" means a second run does no harm (IF NOT EXISTS, or OR REPLACE on an object that holds no data).

| # | Script | Run as | Kind | What it does |
|---|---|---|---|---|
| 00 | `00_warehouse_fix_accountadmin.sql` | ACCOUNTADMIN (in Snowsight) | one-time fix, re-runnable but **replaces** the warehouse | Replaces the original ADAPTIVE `WH_RETAIL360` by a standard X-Small with auto-suspend 60 s and re-applies its grants (4.20). Do not re-run on a working account: OR REPLACE drops and recreates the warehouse |
| 01 | `01_roles_wh_db.sql` | ACCOUNTADMIN | **record only**, never run by the pipeline or by Claude | Documents the manual admin setup: `ROLE_ENGINEER`, `ROLE_ANALYST`, `WH_RETAIL360`, database `RETAIL360`, 4 schemas, grants. Written with IF NOT EXISTS so it can rebuild an empty account. Replace `<your_user>` first |
| 02 | `02_file_formats_stage.sql` | ROLE_ENGINEER | re-runnable | `FF_CSV_RAW` (OR REPLACE, holds no data) and internal stage `STG_RETAIL360` with directory table (IF NOT EXISTS, holds files) |
| 03 | `03_raw_tables.sql` | ROLE_ENGINEER | re-runnable (IF NOT EXISTS) | The 5 RAW tables, all VARCHAR plus `_source_file`, `_loaded_at` |
| 04 | `04_load_batch1.sql` | ROLE_ENGINEER | **one-time** (batch 1 first load). A second run loads nothing because Snowflake remembers loaded files | Header lists the 5 `snow stage copy` upload commands; then 5 `COPY INTO` statements |
| 05 | `05_verify_raw_load.sql` | ROLE_ENGINEER | read-only, re-runnable | Row counts vs the CSVs (PASS/FAIL), shape guard, defect counts, COPY_HISTORY |
| 06 | `06_audit_log.sql` | ROLE_ENGINEER | re-runnable (IF NOT EXISTS) | `RAW.AUDIT_LOG`. Never OR REPLACE: it holds history |
| 07 | `07_sp_load_raw_files.sql` | ROLE_ENGINEER | re-runnable (OR REPLACE a procedure) | `SP_LOAD_RAW_FILES`: loads new stage files into RAW, per-file error handling, one audit row per file |
| 08 | `08_backfill_and_smoke_test.sql` | ROLE_ENGINEER | **one-time**, guarded by NOT EXISTS (the backfill part is safe to repeat; the CALL part adds one NO_NEW_FILES audit row per run) | Audit rows for the manual batch 1 load, then a smoke call on the real tables |
| 09 | `09_time_travel_clone.sql` | ROLE_ENGINEER | **demo / test**, run in one session, creates a scratch schema | Time Travel query and zero-copy clone on a clone of `RAW.PRODUCTS` (4.23-4.25) |
| 10 | `10_test_setup.sql` | ROLE_ENGINEER | **test**, scratch objects only | Scratch copies of the RAW tables for testing the procedure |
| 11 | `11_test_run.sql` | ROLE_ENGINEER | **record only** of the procedure tests (needs test CSVs that are not committed) | The test calls and their results (4.17-4.19) |
| 12 | `12_cleanup_phase4_scratch.sql` | ROLE_ENGINEER | **cleanup**, drops only the Phase 4 scratch schema and stage folder | Run after 09-11 |
| 13 | `13_snapshot_backup.sql` | ROLE_ENGINEER | **one-time, before batch 2**, re-runnable (IF NOT EXISTS never overwrites) | Baseline backup clones of the 2 snapshot tables in INTERMEDIATE |
| 14 | `14_task_load_raw_daily.sql` | ROLE_ENGINEER (needs `GRANT EXECUTE TASK ON ACCOUNT` by ACCOUNTADMIN once) | re-runnable (OR REPLACE a task), creates the task **SUSPENDED** | `TSK_LOAD_RAW_DAILY`, 06:30 Asia/Kolkata, calls the procedure |
| 15 | `15_monitoring.sql` | sections A-C ROLE_ENGINEER; section D ACCOUNTADMIN | read-only, re-runnable | Task history, query history, warehouse credits |
| 16 | `16_snapshot_backup_postbatch2.sql` | ROLE_ENGINEER | **one-time, after batch 2**, re-runnable (IF NOT EXISTS) | Post-batch-2 backup clones of the 2 snapshot tables |

## Order to build an account from zero
`01` (as ACCOUNTADMIN, after replacing `<your_user>`; use `00` only if the warehouse came out ADAPTIVE) -> `02` -> `03` -> upload and `04` -> `05` -> `06` -> `07` -> `08` -> (optional demos `09`-`12`)
-> dbt build and snapshots (see the root README) -> `13` before loading batch 2 -> `14` -> batch 2 upload and load -> `16` after the snapshots captured batch 2 -> `15` any time.

## Safety rules
- Never `CREATE OR REPLACE` or drop a table that holds data: RAW tables, `AUDIT_LOG`, the stage, the snapshot tables and their backups.
- Snapshot history cannot be rebuilt. Do not run `dbt snapshot --full-refresh`, and do not restore a backup over a live snapshot without the owner's approval (steps: `docs/snowflake_notes.md` section 5).
- No script contains an account identifier, a user name or a key path. The only placeholder is `<your_user>` in `01`.
