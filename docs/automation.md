# Automation (Phase 11 parts A and B)

Requirements: 4.12 (TSK_ naming), 7.1 (scheduled Task), 7.2 (dbt build from the command line after each load),
7.3 (review test results before publishing the marts), 7.8-7.10 (monitoring).
Part A (sections 1-4) has no batch 2. The batch 2 run is documented in the "Scheduled-run evidence" block of section 5 and in
`docs/batch2_simulation_evidence.md`.

> **RUNBOOK RULE (read before every dashboard session): after you finish, run `SHOW COMPUTE POOLS` and check `SYSTEM_COMPUTE_POOL_CPU`.
> If its state is still ACTIVE, suspend it: `ALTER COMPUTE POOL SYSTEM_COMPUTE_POOL_CPU SUSPEND;` (needs a role that may operate the pool, e.g. the
> project owner as ACCOUNTADMIN).**
> Why: on 2026-12-13 the app had been stopped, but the pool was still ACTIVE with 1 service and 1 node, `resumed_on` still 2026-12-12 06:56, so it
> had never suspended and ran continuously at about 0.11 credit per hour. The 300 s auto-suspend does not fire while a service is running on the pool,
> and stopping the app did not, by itself, suspend the pool. Auto-resume is on, so a suspended pool starts again when the app is next opened.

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
**Current state (SHOW TASKS, read 2026-12-14): SUSPENDED**, schedule `USING CRON 30 6 * * * Asia/Kolkata` (daily 06:30 IST), warehouse WH_RETAIL360, statement `CALL RETAIL360.RAW.SP_LOAD_RAW_FILES()`, last suspended 2026-12-13 03:15:22 (account time zone). What that means for a reader: the daily schedule is defined but NOT running, so no file is loaded automatically; new files on the stage wait until someone calls the procedure, runs `EXECUTE TASK`, or resumes the Task (the owner decided to keep it suspended; a suspended Task uses no credits). It has had two successful runs: one manual (`EXECUTE TASK`, 02:20:14 on 2026-12-13) and one genuinely scheduled run (`SCHEDULED_FROM = SCHEDULE`, 03:14:27 on 2026-12-13, which loaded batch 2; see "Scheduled-run evidence" in section 5).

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
   - pass 1: `--select path:models/staging path:models/intermediate --indirect-selection cautious`
   - pass 2: `--exclude` the same two paths, same `--indirect-selection cautious` (marts, snapshots, every test that reads a mart), only if pass 1 is clean
3. After each pass read `target/run_results.json` (deleted before each pass, so an old file is never read), print a table
   (model, snapshot, test, unit_test x pass, warn, fail, error, skipped) and list every failed, errored, skipped or warned node.
   Exposures and dbt NO-OP/REUSED are not counted.
4. Exit codes: 0 ok, 1 dbt failure or skipped nodes, 2 load failed, 3 tool problem (snow/dbt missing, no results file), 4 bad usage.
5. Log: `logs/pipeline_YYYYMMDD_HHMMSS.log` (git-ignored), timestamped lines.

### Same ground as one `dbt build` (re-checked 2026-12-13 with `dbt ls`, after the selection fix)
| Selection | Models | Snapshots | Data tests | Unit tests | Executed total | Also listed by `dbt ls` (not executed) |
|---|---|---|---|---|---|---|
| Whole project | 14 | 2 | 249 | 5 | 270 | 5 sources + 1 exposure = 276 listed |
| Pass 1 | 9 | 0 | 121 | 5 | 135 | 5 sources |
| Pass 2 | 5 | 2 | 128 | 0 | 135 | 1 exposure |

Nodes in both passes: 0. Nodes in neither: 0. `dbt ls` shows 276 nodes and the script executes 270: the difference is exactly the 5 sources and the
1 exposure (checked as a set, by node type). The script ignores both types.

History of the selection, so the reason for each rule is not lost:
1. My first selection (`staging intermediate`, then `marts snapshots`) was wrong: 18 snapshot tests and both snapshots were in neither pass, and 2
   mart-reconciliation tests were in both. Path selectors fixed it (part A, no data changed).
2. **Found in the batch 2 run (part B):** with plain path selectors, two tests that read a mart AND a staging or intermediate table
   (`assert_marts_row_counts_match_staging`, `assert_fct_orders_repeat_months_match_int_order_metrics`) landed in pass 1 (137 + 133 nodes). On a real refresh
   they compared the NEW staging data with the OLD marts and failed (3 and 513 rows), although nothing was wrong with the data. Part A could not show it
   because no data had changed. Fix: `--indirect-selection cautious` selects a test only when ALL its parents are selected, so these two tests moved to pass 2
   (after the marts are rebuilt). They are the only two nodes that changed side. Pass 1 is now 135 nodes and pass 2 is 135 nodes.
3. Guard: `scripts/tests/test_run_pipeline.py` fails if any test that reads a mart or snapshot is selected in pass 1, and if pass 1 + pass 2 differ from the whole
   project (needs dbt and a parsed project, skipped otherwise). An offline test of the detector uses a small fake manifest, so the detector itself is proven able to fail.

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
### Scheduled-run evidence (2026-12-13, batch 2 load; times in the account time zone, -08:00)
Proof that the batch 2 files were loaded by a genuinely scheduled Task run (Phase 11 part B, requirement 7.1 and 7.4):

| Step | Time | Result |
|---|---|---|
| Earlier manual `EXECUTE TASK` (part A) | 02:20:14 | SUCCEEDED in 3 s, `SCHEDULED_FROM = EXECUTE TASK`, no new files |
| Five batch 2 CSVs uploaded (no overwrite) | about 03:08 to 03:11 | stage sizes and MD5 equal the local files |
| `ALTER TASK ... SET SCHEDULE = '2 MINUTE'` while suspended, then `RESUME` | 03:12:27 | task started |
| **Scheduled run** | 03:14:27 | **SUCCEEDED in about 9 s (03:14:36), `SCHEDULED_FROM = SCHEDULE`**; AUDIT_LOG 5 x LOADED (115 / 30 / 1010 / 2376 / 1 rows, 0 rejected) |
| `SUSPEND` | 03:15:22 | before the next tick (03:16:27), so exactly one scheduled run fired |
| Schedule restored | right after | `USING CRON 30 6 * * * Asia/Kolkata`; `SHOW TASKS` says suspended |

- The value in the history is `SCHEDULE` for a run by the schedule and `EXECUTE TASK` for a manual run (read from the history, not assumed).
- This was a real schedule trigger (`SCHEDULED_FROM = SCHEDULE`), but with a temporary 2-minute test interval, not the 06:30 India cron. The Task is suspended again with its original 06:30 IST cron (SHOW TASKS 2026-12-14); the daily schedule is NOT running.
- The Task only loads. dbt ran afterwards from the command line (`docs/batch2_simulation_evidence.md`). One extra NO_NEW_FILES audit row per later script run is expected.

### Monitoring baseline (recorded 2026-12-13, before batch 2; times in the account time zone, UTC-08:00)
Figures read by the project owner in Snowsight (Cost Management and ACCOUNT_USAGE), before Phase 11 part B changed anything.

| Day | Container services (compute pool) | Warehouse (all warehouses) | WH_RETAIL360 alone |
|---|---|---|---|
| Dec 10 | - | 0.062 | 0.060 |
| Dec 12 | 1.875 | 1.277 | 1.110 |
| Dec 13 (partial day) | 0.286 | 0.594 | 0.499 |

- Total so far: about 4.1 credits, about $13.4 in Cost Management.
- Task history: `TSK_LOAD_RAW_DAILY` SUCCEEDED in 3 seconds (the manual run of part A).
- `SHOW COMPUTE POOLS`: `SYSTEM_COMPUTE_POOL_CPU` was ACTIVE with 1 service, resumed on Dec 12 at 06:56, auto-suspend 300 s. The dashboard
  service keeps the pool running, so it ran continuously and is more than half of the credits so far.
- **Finding:** the container runtime's compute pool costs more than the warehouse unless the app is stopped when idle. The app was stopped on
  Dec 13 and will be started again only at the end of Phase 11 part B.
- Requirements 7.8-7.10: baseline recorded here, final numbers in the next block.

### Monitoring, final numbers (read by the project owner as ACCOUNTADMIN after batch 2, 2026-12-13; account time zone -08:00)
Source: `SNOWFLAKE.ACCOUNT_USAGE` queries D1-D4 of `snowflake/15_monitoring.sql`, plus `SHOW COMPUTE POOLS`. Numbers are credits and are as pasted by the owner.

**D1, WH_RETAIL360 alone, per day**

| Day | Credits | Of which compute | Baseline before part B |
|---|---|---|---|
| Dec 10 | 0.060 | 0.058 | |
| Dec 12 | 1.110 | 1.085 | |
| Dec 13 | 1.034 | 1.005 | 0.499 |

**D2, all metered services, per day**

| Day | Service | Credits |
|---|---|---|
| Dec 10 | Warehouse metering | 0.062 |
| Dec 10 | Snowsight AI | 0.018 |
| Dec 12 | Container services (compute pool) | 1.875 |
| Dec 12 | Warehouse metering | 1.277 |
| Dec 13 | Warehouse metering | 1.129 |
| Dec 13 | Container services (compute pool) | 0.867 |
| Dec 13 | Query acceleration | 0.001 |

Total over the project so far: about **5.2 credits** (0.062 + 0.018 + 1.875 + 1.277 + 1.129 + 0.867 + 0.001 = 5.229). At the baseline the total was about 4.1.

**Which figure came from where, and when.** The tables above (D1 and D2: 1.110, 1.034, 1.129 and the 5.2 total) were read by the owner from `SNOWFLAKE.ACCOUNT_USAGE` as ACCOUNTADMIN on 2026-12-13, after batch 2. The figure 1.416 for the same day (2026-12-13) was read on 2026-12-14 from `INFORMATION_SCHEMA.WAREHOUSE_METERING_HISTORY` as ROLE_ENGINEER. The exact clock time of either read was not recorded. The day 2026-12-13 was still accumulating when the owner read 1.034 (the warehouse kept being used after that read, and metering views also lag), so 1.034 was right at the time it was read and 1.416 was right at the later read; treat the later figure as the better estimate of the full day. The two sources are different views, so small differences on other days are not reconciled here (for example 2026-12-10: 0.060 from ACCOUNT_USAGE, 0.044 from INFORMATION_SCHEMA; 2026-12-12 is 1.110 in both).

**D3, compute pool at the time of the check:** `SYSTEM_COMPUTE_POOL_CPU` ACTIVE, 1 service, 1 active node, auto-suspend 300 s, `resumed_on` still Dec 12 06:56, so it never
suspended and ran continuously, about 0.11 credit per hour. The owner then suspended it by hand (`ALTER COMPUTE POOL ... SUSPEND`; auto-resume is on). I did not run that command.

**D4, task history (re-run by the owner with `SCHEDULED_FROM`, from `ACCOUNT_USAGE.TASK_HISTORY`):**

| Run | Seconds | State | SCHEDULED_FROM (ACCOUNT_USAGE) | SCHEDULED_FROM (INFORMATION_SCHEMA, read by me as ROLE_ENGINEER) | Error |
|---|---|---|---|---|---|
| 02:20:14 | 3 | SUCCEEDED | `EXECUTE_TASK` | `EXECUTE TASK` | none |
| 03:14:27 | 9 | SUCCEEDED | `SCHEDULE` | `SCHEDULE` | none |

**Spelling differs between the two sources:** ACCOUNT_USAGE writes the manual value with an underscore (`EXECUTE_TASK`), INFORMATION_SCHEMA with a space (`EXECUTE TASK`).
Any filter on this column must allow for both. The scheduled value is `SCHEDULE` in both. The two sources agree on the runs, states, durations and the absence of errors.
Query history as ROLE_ENGINEER (4 hours around the load): the five COPY statements took 0.5 to 0.7 s each, the scheduled `CALL` 7.8 s, and about 1,900 dbt statements in the hours 02:00 and 03:00 had none failed.

**Part B compared with the baseline** (Dec 13, owner's figures, derived by subtraction, so "same hours" is approximate):

| | Baseline (before part B) | Final | Part B added |
|---|---|---|---|
| WH_RETAIL360 | 0.499 | 1.034 | about **0.54** (load, two dbt passes, proofs, idempotency run, test runs) |
| Container services (compute pool) | 0.286 | 0.867 | about **0.58** |

The compute pool used **more credits than all of part B's warehouse work**, although the app was not being used. The task itself is cheap (a 9 s scheduled run on a
warehouse that bills a minimum of 60 s on resume). The dashboard's compute pool is the main cost of this project. See the runbook rule at the top of this file.

- Keep the Task SUSPENDED unless you need it. A suspended Task uses no credits.
- The Streamlit app runs on a compute pool, which can cost more than the warehouse (measured: about 0.11 credit per hour while it stays ACTIVE, and in part B
  more than all the warehouse work). Stopping the app is NOT enough: **run `SHOW COMPUTE POOLS` after every session and suspend
  `SYSTEM_COMPUTE_POOL_CPU` if it is still ACTIVE** (runbook rule at the top of this file; see also `docs/dashboard.md`).

## 6. Running unattended later (described, not set up)
Windows Task Scheduler could run the venv python on `scripts\run_pipeline.py` (start in the repo folder) a little after the Snowflake Task
time, for example 07:00 IST, so the load has finished. It needs the PC to be on and the `snow` connection key file to be readable by that
user. It would write the same `logs/` files and its exit code shows in Task Scheduler. Not configured.
