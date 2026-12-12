# Phase 4 test evidence

Captured 2026-12-12 as ROLE_ENGINEER, before the scratch objects were dropped. Scripts: `snowflake/06` to `12`.
Requirements 4.17, 4.18, 4.19 (procedure, errors, audit) and 4.23, 4.24 (Time Travel, clone).
All procedure tests used scratch tables (`SCRATCH_P4`) and an explicit `P_FOLDER`. The five real RAW tables were not changed (2040 / 202 / 25250 / 60369 / 9).

## Real-table smoke test (file 08)
`CALL SP_LOAD_RAW_FILES()` on the real tables returned:
`run 79ec7a34-...: no new files; nothing loaded`
It wrote one NO_NEW_FILES row to the real AUDIT_LOG, next to the 5 LOADED_MANUAL backfill rows (2040 / 202 / 25250 / 60369 / 9 rows).

## Test (b): happy path
Call on `scratch_p4/b_happy/`:
`run 069a7037-...: files=1 loaded=1 failed=0 skipped=0 rows_loaded=3`
Scratch CUSTOMERS got customers 9001, 9002 and 9003, with `_source_file = scratch_p4/b_happy/customers.csv`. Audit row 1.

## Test (a): nothing new
Same call again:
`run 6ee98eb7-...: no new files; nothing loaded`
Still 3 rows. Audit row 2 (NO_NEW_FILES).

## Test (c1, c1b): one run, four files
Call on `scratch_p4/c_error/`:
`run f44b7452-...: files=4 loaded=1 failed=2 skipped=1 rows_loaded=2`
- products.csv: LOADED, 2 rows (audit row 6)
- orders.csv: FAILED, 2 parsed, 0 loaded, 1 rejected, unclosed quote (audit row 5)
- order_items.csv: FAILED, scratch table dropped first, SQL error caught by the EXCEPTION block (audit row 4)
- notes.txt: SKIPPED, unknown file name (audit row 3)

Second call: `run ee1d7201-...: files=2 loaded=0 failed=2 skipped=0 rows_loaded=0`. products.csv was not loaded again (still 2 rows), both failures were logged again (rows 7 and 8), and notes.txt was not logged again.

## Test (c2): ON_ERROR = CONTINUE
Call on `scratch_p4/c_continue/` with `P_ON_ERROR => 'CONTINUE'`:
`run 2de271fb-...: files=1 loaded=1 failed=0 skipped=0 rows_loaded=2`
PARTIAL: 3 parsed, 2 loaded, 1 rejected. Customers 9101 and 9102 loaded, the broken row did not (audit row 9).
(The summary line counts a PARTIAL file as loaded. The audit status is the precise one.)

## Test (c3): corrected file
Corrected `orders.csv` uploaded over the bad one (scratch folder only), then the same call on `scratch_p4/c_error/`:
`run 4bb66efa-...: files=2 loaded=1 failed=1 skipped=0 rows_loaded=2`
orders.csv is now LOADED, 2 rows (audit row 11). products.csv was untouched (still 2 rows). order_items.csv failed again (audit row 10), as expected.

## Invalid parameter
`P_ON_ERROR => 'FORCE'` was rejected before any work: `-20001 ... BAD_INPUT: SP_LOAD_RAW_FILES: invalid parameter (schema must be A-Z0-9_, on_error SKIP_FILE or CONTINUE)`.

## Scratch AUDIT_LOG (all 11 rows)
Error text shortened. Times are 2026-12-12, local.

| # | time | status | table | file | parsed | loaded | rejected | error |
|---|---|---|---|---|---|---|---|---|
| 1 | 00:40:49 | LOADED | SCRATCH_P4.CUSTOMERS | scratch_p4/b_happy/customers.csv | 3 | 3 | 0 | |
| 2 | 00:41:21 | NO_NEW_FILES | - | - | | | | No new files found under scratch_p4/b_happy/ |
| 3 | 00:43:49 | SKIPPED | - | scratch_p4/c_error/notes.txt | | | | File name not recognised (...); not loaded |
| 4 | 00:43:49 | FAILED | SCRATCH_P4.ORDER_ITEMS | scratch_p4/c_error/order_items.csv | | 0 | | SQL compilation error: object does not exist or not authorized |
| 5 | 00:43:50 | FAILED | SCRATCH_P4.ORDERS | scratch_p4/c_error/orders.csv | 2 | 0 | 1 | matching enclosing character '"' not found before end of file |
| 6 | 00:43:51 | LOADED | SCRATCH_P4.PRODUCTS | scratch_p4/c_error/products.csv | 2 | 2 | 0 | |
| 7 | 00:43:53 | FAILED | SCRATCH_P4.ORDER_ITEMS | scratch_p4/c_error/order_items.csv | | 0 | | SQL compilation error: object does not exist or not authorized |
| 8 | 00:43:54 | FAILED | SCRATCH_P4.ORDERS | scratch_p4/c_error/orders.csv | 2 | 0 | 1 | matching enclosing character '"' not found before end of file |
| 9 | 00:44:50 | PARTIAL | SCRATCH_P4.CUSTOMERS | scratch_p4/c_continue/customers.csv | 3 | 2 | 1 | matching enclosing character '"' not found before end of file |
| 10 | 00:45:34 | FAILED | SCRATCH_P4.ORDER_ITEMS | scratch_p4/c_error/order_items.csv | | 0 | | SQL compilation error: object does not exist or not authorized |
| 11 | 00:45:35 | LOADED | SCRATCH_P4.ORDERS | scratch_p4/c_error/orders.csv | 2 | 2 | 0 | |

## Time Travel and clone (file 09)
The working table `SCRATCH_P4.TT_PRODUCTS` is a zero-copy clone of the real `RAW.PRODUCTS` (202 rows). The damage was done to the clone only: 10 prices set to 9999.00 and 10 rows deleted. The real table was only read.

The numbers below come from read-only queries run just before the drop, on the state left by the last run of 09 (the same statements and results as that run).

| Query | n_rows | bad_prices |
|---|---|---|
| clone now (damaged) | 192 | 10 |
| clone `BEFORE(STATEMENT => the UPDATE)` | 202 | 0 |
| real `RAW.PRODUCTS` | 202 | 0 |

An `EXCEPT` of the earlier state against the current clone returned the 20 affected products, product_id 1 to 20 (original prices, e.g. 1 Electronics 140.39, 2 Fashion 46.43, ... 20 Fashion 95.16).
An `AT(TIMESTAMP => before the damage)` query also returned 202 rows in the run of 09.

**Restore check.** `TT_PRODUCTS_RESTORED` is a clone taken `BEFORE` the damage. Compared with the real `RAW.PRODUCTS` on all 8 columns in both directions: `only_in_restored = 0`, `only_in_raw = 0`.

**Clone diverges.** One row of `TT_PRODUCTS_CLONE` was changed to category `CLONE_ONLY`:

| table | rows with CLONE_ONLY |
|---|---|
| TT_PRODUCTS_RESTORED | 0 |
| TT_PRODUCTS_CLONE | 1 |
| RAW.PRODUCTS (real) | 0 |

**Storage metrics.** All three tables report `CLONE_GROUP_ID` 3080, so they were cloned from the same source. `ACTIVE_BYTES` and `RETAINED_FOR_CLONE_BYTES` were 0 for every table, before and after the change. That view lags and the tables are tiny, so the byte numbers are indicative only and prove nothing. Each table appears twice in the output; I did not find out why.
The evidence for "clones share data, then diverge" is the shared clone group id plus the divergence test above, nothing more.
