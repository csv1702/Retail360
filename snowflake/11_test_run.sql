-- 11_test_run.sql
-- Record of the SP_LOAD_RAW_FILES tests (requirements 4.17-4.19), run in Phase 4 as ROLE_ENGINEER.
-- Needs 10_test_setup.sql and test CSVs uploaded one at a time to @STG_RETAIL360/scratch_p4/<folder>/ with
--   snow stage copy <file> @RETAIL360.RAW.STG_RETAIL360/scratch_p4/<folder>/ -c retail360
-- Every call uses P_TARGET_SCHEMA => 'SCRATCH_P4' and an explicit P_FOLDER. NEVER call the procedure without P_FOLDER
-- while files sit under scratch_p4/ (NULL folder means the whole stage).
--
-- Test files (created in a temp folder, not committed):
--   b_happy/customers.csv      3 valid rows
--   c_error/products.csv       2 valid rows
--   c_error/orders.csv         header + 1 valid row + 1 row with an unclosed quote
--   c_error/order_items.csv    1 valid row (scratch ORDER_ITEMS table is dropped first to force a SQL error)
--   c_error/notes.txt          unknown file name
--   c_continue/customers.csv   2 valid rows + 1 row with an unclosed quote
--   corrected orders.csv       2 valid rows, uploaded over c_error/orders.csv with --overwrite (scratch only)
--
-- Results seen (2026-12-12):
--   (b)   files=1 loaded=1 rows_loaded=3                          -> LOADED, 3/3/0
--   (a)   no new files; nothing loaded, still 3 rows              -> one NO_NEW_FILES row
--   (c1)  products LOADED 2; orders FAILED (1 rejected, unclosed-quote error, 0 rows);
--         order_items FAILED (SQL error: table does not exist); notes.txt SKIPPED. Run finished normally.
--         2nd call: products not reloaded, both failures logged again, notes.txt not logged again.
--   (c2)  CONTINUE: PARTIAL, parsed 3, loaded 2, rejected 1
--   (c3)  corrected orders.csv: LOADED 2 rows; products untouched
--   invalid P_ON_ERROR => 'FORCE': rejected with BAD_INPUT -20001

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;

-- (b) happy path
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/b_happy/');
-- (a) repeat: must load nothing
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/b_happy/');
-- (c1/c1b) error path
DROP TABLE IF EXISTS RETAIL360.SCRATCH_P4.ORDER_ITEMS;
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/c_error/');
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/c_error/');
-- (c2) CONTINUE
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/c_continue/', P_ON_ERROR => 'CONTINUE');
-- (c3) after re-uploading a corrected orders.csv
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/c_error/');
-- invalid parameter (expected to raise BAD_INPUT)
-- CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4', P_FOLDER => 'scratch_p4/b_happy/', P_ON_ERROR => 'FORCE');

SELECT * FROM RETAIL360.SCRATCH_P4.AUDIT_LOG ORDER BY load_time;
