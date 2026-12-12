# Snowflake notes (Phase 4)

Plain-language notes on Time Travel, zero-copy clones and the load procedure.
Requirement 4.25 (how Time Travel and clones are used in this project). Demo script: `snowflake/09_time_travel_clone.sql`.

## 1. Time Travel

Snowflake keeps the old versions of a table for a short time after you change it. Here the keep time (retention) is **1 day**. During that day you can ask for the table as it was before a change:

```sql
SELECT * FROM t BEFORE(STATEMENT => '<query id of the bad change>');
SELECT * FROM t AT(TIMESTAMP => '<time>'::TIMESTAMP_LTZ);
```

What the demo showed (on a clone of `RAW.PRODUCTS`, the real table was never changed): 10 prices were set to 9999.00 and 10 rows were deleted. A `BEFORE(STATEMENT => ...)` query still returned all 202 rows with 0 bad prices, and an `EXCEPT` listed exactly the 20 affected products.

After 1 day the old versions are gone. So any use of Time Travel in this project must happen the same day.

## 2. Zero-copy clone

`CREATE TABLE new CLONE old` makes a new table straight away without copying data. Both tables point at the same stored data until one of them changes. Only the changed part is stored again.

What the demo showed:
- `SCRATCH_P4.TT_PRODUCTS`, `TT_PRODUCTS_RESTORED` and `TT_PRODUCTS_CLONE` all report the same `CLONE_GROUP_ID` (3080). That means they were cloned from the same source.
- After changing one row in `TT_PRODUCTS_CLONE`, that table had 1 changed row, `TT_PRODUCTS_RESTORED` had 0 and the real `RAW.PRODUCTS` had 0. A change to a clone does not leak back.

**What this does and does not prove.** The shared `CLONE_GROUP_ID` and the divergence test are the evidence for "clones start out sharing data and then go their own way". The storage-metrics byte numbers (`ACTIVE_BYTES`, `RETAINED_FOR_CLONE_BYTES`) were all 0 in the demo. That view lags behind real changes, and the tables are tiny, so **treat byte numbers as indicative only** and do not use them as proof of anything. I make no claim about exact storage saved.

## 3. How I would use them in this project

1. **Recover from a bad load.** Every load writes the COPY statement's `query_id` into `RAW.AUDIT_LOG`. If a load put bad rows into a RAW table, clone the table `BEFORE(STATEMENT => that query_id)`, check the clone, then swap it in. Only works within 1 day, so check each scheduled load the same day.
2. **Compare before and after the batch 2 refresh.** Note a timestamp just before loading batch 2. Afterwards, `AT(TIMESTAMP => ...)` shows the RAW and mart tables as they were, so I can count exactly what batch 2 added or changed. If I need that comparison after 1 day, I keep a clone as a permanent snapshot instead.
3. **A safe sandbox for dbt.** Clone RAW (or STAGING) into a scratch schema and point dbt at it to try new models or tests. It costs almost nothing until something changes, and the real tables are never at risk.

Two warnings:
- A clone does **not** carry over the load history that stops the same file being loaded twice. A cloned RAW table could accept a file again if someone ran a plain COPY. The procedure `SP_LOAD_RAW_FILES` is protected anyway, because it also checks `_source_file`.
- Drop clones and scratch tables when finished. A clone that is later changed starts to cost storage.

## 4. What `rows_rejected` in AUDIT_LOG can and cannot capture

The loader uses `COPY INTO ... FROM (SELECT $1, $2, ..., METADATA$FILENAME, ...)`. We need the SELECT to record which file each row came from. The side effect is that Snowflake **ignores** the file-format setting `ERROR_ON_COLUMN_COUNT_MISMATCH` for this kind of COPY.

**Can capture** (counted as errors by Snowflake, shown in `rows_rejected`):
- a quote that is opened and never closed
- stray characters after a closing quote
- text that is not valid UTF-8, or a corrupt or unreadable file

With the default `SKIP_FILE`, one such error makes the whole file fail: nothing loads, the status is `FAILED` and `error_message` holds Snowflake's first error. The `rows_rejected` number is then the errors seen before Snowflake gave up on the file, so it can be lower than the true number of bad rows. With `CONTINUE`, the good rows load, the bad ones are dropped, and the status is `PARTIAL`.

**Cannot capture** (these rows load as if they were fine):
- a row with too few fields (the missing ones become NULL)
- a row with too many fields (the extras are dropped)
- blank keys, duplicate rows, impossible values, wrong spelling

These are caught later: the shape checks in `05_verify_raw_load.sql`, then the dbt staging cleanup and dbt tests. I did not add a shape check inside the procedure.

Also: the procedure counts a file as loaded once its path is in the table's `_source_file` or in AUDIT_LOG. A `FAILED` file is retried on every run until it is fixed and re-uploaded, so the problem stays visible.

## 5. Snapshot backup (Phase 9, before batch 2)

Snapshot history cannot be rebuilt, so the two snapshot tables were zero-copy cloned on 2026-12-12 by `snowflake/13_snapshot_backup.sql` (`CREATE TABLE IF NOT EXISTS`, never `OR REPLACE`).

| Backup object | Source | Rows | Content fingerprint |
|---|---|---|---|
| `RETAIL360.INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP` | `MARTS.SNAP_CUSTOMERS` | 2000 | 1834249477094937886 |
| `RETAIL360.INTERMEDIATE.SNAP_PRODUCTS_BASELINE_BACKUP` | `MARTS.SNAP_PRODUCTS` | 200 | -3754103602830875820 |

Fingerprint = `HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to)`, the same column set as the Phase 7-8 baseline, and both values match it exactly. (`HASH_AGG(*)` over all columns gives different numbers, -7208695067904518799 and 3241978003032859947, because it includes more columns; live table and backup also match each other under it.) Both backups are permanent tables (IS_TRANSIENT = NO).

Why INTERMEDIATE: ROLE_ANALYST cannot read it, ROLE_ENGINEER can write there, and dbt only rebuilds objects it owns, so nothing overwrites the backups. Risk: dropping the whole INTERMEDIATE schema would drop them too.

How to restore (ask the project owner first; it replaces the live snapshot): stop the pipeline, then
`CREATE OR REPLACE TABLE MARTS.SNAP_CUSTOMERS CLONE INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP;` (same for products), and check that ROLE_ANALYST can still read the table (the future grants on MARTS should apply; verify).
A restore returns only the baseline: changes captured after the backup are lost, so refresh the backup (under a new name) before any risky change.
