# Automation (Phase 11 part A)

Requirements: 4.12 (TSK_ naming), 7.1 (scheduled Task), 7.2 (dbt build from the command line after each load),
7.3 (review test results before publishing the marts), 7.8-7.10 (monitoring).
Batch 2 is NOT part of this document's proofs (that is Phase 11 part B).

## 1. The Task `RETAIL360.RAW.TSK_LOAD_RAW_DAILY`

Script: `snowflake/14_task_load_raw_daily.sql` (re-runnable, creates the Task SUSPENDED).

| Setting | Value | Why |
|---|---|---|
| Owner / warehouse | ROLE_ENGINEER / WH_RETAIL360 | the same role and X-Small warehouse as the rest of the pipeline |
| Schedule | `USING CRON 30 6 * * * Asia/Kolkata` | 06:30 India time every day (no daylight saving) |
| ALLOW_OVERLAPPING_EXECUTION | FALSE | a new run never starts while the last one still runs |
| USER_TASK_TIMEOUT_MS | 600000 | a run is cancelled after 10 minutes |
| SUSPEND_TASK_AFTER_NUM_FAILURES | 3 | three failed runs in a row suspend the Task by itself |
| Statement | `CALL RETAIL360.RAW.SP_LOAD_RAW_FILES();` | default call: all stage folders, RAW schema, SKIP_FILE |

Two things to know:
- The Task only LOADS files into RAW. It does not run dbt. The marts change only when `scripts/run_pipeline.py` runs.
- The procedure catches file errors and returns normally, so a bad file does NOT make the Task fail. It writes a
  FAILED row to `RAW.AUDIT_LOG`. The "3 failures" rule therefore only reacts to a procedure crash. Check AUDIT_LOG
  (`snowflake/15_monitoring.sql`, section A) or let the pipeline script do it (it stops when a file FAILED).

### Privileges
The one-time admin step, run by the project owner (never by the pipeline):
```sql
USE ROLE ACCOUNTADMIN;
GRANT EXECUTE TASK ON ACCOUNT TO ROLE ROLE_ENGINEER;
```
ROLE_ENGINEER already had CREATE TASK on RAW and USAGE/OPERATE on WH_RETAIL360 (checked with SHOW GRANTS).
Task history of its own Task is readable through `INFORMATION_SCHEMA.TASK_HISTORY`. Credit views in
`SNOWFLAKE.ACCOUNT_USAGE` need ACCOUNTADMIN; no extra grant was given for them.

### Run, resume, suspend
```sql
EXECUTE TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY;          -- run once now (works while suspended)
ALTER TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY RESUME;     -- start the daily schedule
ALTER TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY SUSPEND;    -- stop it (a suspended Task costs nothing)
```
State on delivery: SUSPENDED. It has been run manually once (SUCCEEDED, no new files). The schedule is not resumed.

## 2. The pipeline script `scripts/run_pipeline.py`

Python, standard library only, no credentials. Snowflake access uses the `snow` CLI connection `retail360`, dbt uses
the user's own dbt profile. Account hosts and URLs are redacted from console and log (unit tested).

```
.venv\Scripts\python.exe scripts\run_pipeline.py                 # everything (load, two dbt passes, review)
.venv\Scripts\python.exe scripts\run_pipeline.py --skip-load     # only dbt
.venv\Scripts\python.exe scripts\run_pipeline.py --single-pass   # one plain dbt build
.venv\Scripts\python.exe scripts\run_pipeline.py --select <dbt selection>
.venv\Scripts\python.exe scripts\run_pipeline.py --allow-failed-load --strict-warn
.venv\Scripts\python.exe scripts\run_pipeline.py --summarize-only <run_results.json>   # parse only, runs nothing
```
`--full-refresh` is refused (exit 4): it would rebuild the snapshots and delete their history.

Steps:
1. Call `SP_LOAD_RAW_FILES()`, parse its summary. If any file FAILED the script stops (exit 2) unless `--allow-failed-load`.
2. `dbt build` in two passes (models, tests, snapshots and unit tests together):
   - pass 1: `--select path:models/staging path:models/intermediate`
   - pass 2: `--exclude` the same two paths (marts, snapshots, all custom tests), only if pass 1 is clean
3. After each pass read `target/run_results.json` (deleted before each pass, so an old file is never read), print a table
   (model, snapshot, test, unit_test x pass, warn, fail, error, skipped) and list every failed, errored, skipped or warned node.
   Exposures and dbt NO-OP/REUSED are not counted.
4. Exit codes: 0 ok, 1 dbt failure or skipped nodes, 2 load failed, 3 tool problem (snow/dbt missing, no results file), 4 bad usage.
5. Log: `logs/pipeline_YYYYMMDD_HHMMSS.log` (git-ignored), timestamped lines.

### Same ground as one `dbt build` (checked 2026-12-13 with `dbt ls`)
| Selection | Models | Snapshots | Data tests | Unit tests | Total |
|---|---|---|---|---|---|
| Whole project | 14 | 2 | 249 | 5 | 270 |
| Pass 1 | 9 | 0 | 123 | 5 | 137 |
| Pass 2 | 5 | 2 | 126 | 0 | 133 |

Nodes in both passes: 0. Nodes in neither: 0. My first selection (`staging intermediate`, then `marts snapshots`) was wrong:
18 snapshot tests and both snapshots were in neither pass, and 2 mart-reconciliation tests (which depend on staging and a mart) were
in both. Path selectors fixed it. The real run executed 270 nodes, none twice (the script also counts this itself).

### "Publish the marts only after the tests pass"
`dbt build` builds a model, then runs its tests. If a model or a test fails, everything downstream is SKIPPED, so a bad staging
table stops the marts from being rebuilt and the old marts stay. That is the gate.

Where it is weaker: a test on a mart runs AFTER that mart was rebuilt in place. If it fails, the bad mart is already visible to
the dashboard. dbt can only skip what comes after it.

What we do about it: the two passes. Almost all data problems show up in staging or intermediate (pass 1), and pass 2 only starts
if pass 1 is clean. If a mart-level test fails in pass 2, the script prints "MARTS ARE BUILT BUT SOME TESTS FAILED", exits 1 and
logs it. Review before anyone uses the dashboard. A stronger fix (build marts in a scratch schema, test, then swap) is more
machinery than this project needs and is not built.

## 3. How to read a failure
1. Exit code: 2 = a file failed to load (see `RAW.AUDIT_LOG`, status FAILED, `error_message`); 1 = dbt (look at the list under the table:
   FAIL/ERROR is the cause, SKIPPED nodes are only victims); 3 = environment (snow or dbt missing, connection).
2. Open the newest `logs/pipeline_*.log`; the failing node name is listed. Details: `dbt_retail360/target/run_results.json` and
   `dbt_retail360/logs/dbt.log`.
3. For a custom test the SQL is under `dbt_retail360/tests/`; run it with `dbt test --select <name> --store-failures` only after asking, since that writes a table.
4. Do not "fix" by re-running with `--full-refresh` and do not drop snapshot tables.

## 4. Roll back a bad load (every step needs the owner's approval BEFORE it is run)
1. Suspend the Task and stop any pipeline run.
2. Find the file: `SELECT * FROM RAW.AUDIT_LOG WHERE status IN ('LOADED','PARTIAL') ORDER BY load_time DESC;`
3. Delete its rows: `DELETE FROM RAW.<TABLE> WHERE _source_file = '<path>';` for each of the five tables, and record why (a new AUDIT_LOG row or a note).
   Snowflake remembers a loaded file name for 64 days, so re-loading the same name needs a deliberate decision (never FORCE without asking).
4. Rebuild with `scripts/run_pipeline.py --skip-load` (no `--full-refresh`).
5. Snapshots: if a bad version was captured, the only copy is the baseline backup
   (`INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP`, `SNAP_PRODUCTS_BASELINE_BACKUP`, see `docs/snowflake_notes.md` section 5).
   `CREATE OR REPLACE TABLE MARTS.SNAP_CUSTOMERS CLONE INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP;` returns the 2026-12-12 baseline
   and loses everything captured since. Before any risky load, clone the live snapshots under a NEW name.
6. Time Travel: retention is 1 day on all objects here, so `AT`/`BEFORE` recovery only works within 24 hours of the change (and not for dropped-and-recreated objects without UNDROP).

## 5. Cost notes
- A no-op Task run is a few seconds of compute, but a cold X-Small warehouse bills at least 60 seconds on resume and auto-suspends after 60 s,
  so about 2 minutes of X-Small, roughly 0.03 credit (X-Small is 1 credit per hour). That is an ESTIMATE, not a measurement.
- Measured hourly figures (INFORMATION_SCHEMA, 2026-12-12 and 13) are 0.02 to 0.34 credit per hour and mix many things (dbt builds, tests,
  Streamlit queries), so the cost of the Task alone cannot be read from them. The authoritative figures are the ACCOUNT_USAGE queries
  (`snowflake/15_monitoring.sql` section D), run by the owner as ACCOUNTADMIN. Results to be added here once pasted back.
- A full pipeline run is about 2.5 minutes of dbt work (pass 1 about 70 s, pass 2 about 60 s) plus warehouse resume.
- Keep the Task SUSPENDED unless you need it. A suspended Task uses no credits.
- The Streamlit app runs on a compute pool, which can cost more than the warehouse. Stop the app when idle: in Snowsight open the app and
  switch the Active control off (see `docs/dashboard.md`).

## 6. Running unattended later (described, not set up)
Windows Task Scheduler could run the venv python on `scripts\run_pipeline.py` (start in the repo folder) a little after the Snowflake Task
time, for example 07:00 IST, so the load has finished. It needs the PC to be on and the `snow` connection key file to be readable by that
user. It would write the same `logs/` files and its exit code shows in Task Scheduler. Not configured.
