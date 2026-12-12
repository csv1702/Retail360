-- 08_backfill_and_smoke_test.sql
-- Requirements 4.19 (audit table records each run) and 4.17 (procedure loads only NEW files).
-- Run as ROLE_ENGINEER, AFTER 06 and 07, and BEFORE any scratch file is put on the stage.
--
-- Part 1: one-time backfill. Batch 1 was loaded by hand (04_load_batch1.sql) before AUDIT_LOG existed.
--         Counts come from the RAW tables (they equal COPY_HISTORY rows loaded; Phase 3 showed parsed = loaded, 0 errors).
--         Restricted to batch1/ and guarded by NOT EXISTS, so it is safe to re-run.
-- Part 2: smoke test on the REAL tables. Every staged file is already loaded, so the procedure must load nothing
--         and write one NO_NEW_FILES row.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

INSERT INTO RETAIL360.RAW.AUDIT_LOG
  (run_id, table_name, file_name, rows_parsed, rows_loaded, rows_rejected, status, load_time, error_message, load_method)
SELECT 'BACKFILL-batch1', t.table_name, t.file_name, t.n, t.n, 0, 'LOADED_MANUAL', t.first_loaded,
       'Loaded by hand with 04_load_batch1.sql before the procedure existed; counts from RAW tables; COPY_HISTORY showed 0 errors',
       'MANUAL_COPY'
FROM (
  SELECT 'RAW.CUSTOMERS' AS table_name, _source_file AS file_name, COUNT(*) AS n, MIN(_loaded_at) AS first_loaded
    FROM RETAIL360.RAW.CUSTOMERS   WHERE _source_file LIKE 'batch1/%' GROUP BY _source_file
  UNION ALL SELECT 'RAW.PRODUCTS',    _source_file, COUNT(*), MIN(_loaded_at) FROM RETAIL360.RAW.PRODUCTS    WHERE _source_file LIKE 'batch1/%' GROUP BY _source_file
  UNION ALL SELECT 'RAW.ORDERS',      _source_file, COUNT(*), MIN(_loaded_at) FROM RETAIL360.RAW.ORDERS      WHERE _source_file LIKE 'batch1/%' GROUP BY _source_file
  UNION ALL SELECT 'RAW.ORDER_ITEMS', _source_file, COUNT(*), MIN(_loaded_at) FROM RETAIL360.RAW.ORDER_ITEMS WHERE _source_file LIKE 'batch1/%' GROUP BY _source_file
  UNION ALL SELECT 'RAW.PROMOTIONS',  _source_file, COUNT(*), MIN(_loaded_at) FROM RETAIL360.RAW.PROMOTIONS  WHERE _source_file LIKE 'batch1/%' GROUP BY _source_file
) t
WHERE NOT EXISTS (SELECT 1 FROM RETAIL360.RAW.AUDIT_LOG a
                  WHERE a.table_name = t.table_name AND a.file_name = t.file_name AND a.status = 'LOADED_MANUAL');

-- Part 2
CALL RETAIL360.RAW.SP_LOAD_RAW_FILES();

SELECT run_id, table_name, file_name, rows_parsed, rows_loaded, rows_rejected, status, load_method, load_time
FROM RETAIL360.RAW.AUDIT_LOG ORDER BY load_time, table_name;

SELECT 'CUSTOMERS' AS t, COUNT(*) AS n FROM RETAIL360.RAW.CUSTOMERS
UNION ALL SELECT 'PRODUCTS', COUNT(*) FROM RETAIL360.RAW.PRODUCTS
UNION ALL SELECT 'ORDERS', COUNT(*) FROM RETAIL360.RAW.ORDERS
UNION ALL SELECT 'ORDER_ITEMS', COUNT(*) FROM RETAIL360.RAW.ORDER_ITEMS
UNION ALL SELECT 'PROMOTIONS', COUNT(*) FROM RETAIL360.RAW.PROMOTIONS;
