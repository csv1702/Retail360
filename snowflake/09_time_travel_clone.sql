-- 09_time_travel_clone.sql
-- Requirements 4.23 (Time Travel query), 4.24 (zero-copy clone) and 4.25 (note: docs/snowflake_notes.md).
-- Run as ROLE_ENGINEER in ONE session and ONE sitting (Time Travel retention is 1 day).
-- The real RAW.PRODUCTS is only ever READ (it is the source of a CLONE). All damage is done to the clone.
-- Everything lives in scratch schema SCRATCH_P4, dropped by 12_cleanup_phase4_scratch.sql.
-- The clone has 8 columns (6 business + _source_file + _loaded_at), so comparisons use SELECT * on both sides.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;

CREATE SCHEMA IF NOT EXISTS RETAIL360.SCRATCH_P4 COMMENT = 'Phase 4 scratch - safe to drop';

-- 0. zero-copy clone of a real project table (metadata only, no data copied)
CREATE OR REPLACE TABLE RETAIL360.SCRATCH_P4.TT_PRODUCTS CLONE RETAIL360.RAW.PRODUCTS;

-- 1. state before the damage
SELECT COUNT(*) AS rows_before, COUNT_IF(price = '9999.00') AS bad_prices FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS;
SET ts_before = (SELECT CURRENT_TIMESTAMP()::VARCHAR);

-- 2. damage the CLONE on purpose
UPDATE RETAIL360.SCRATCH_P4.TT_PRODUCTS SET price = '9999.00' WHERE TRY_TO_NUMBER(product_id) BETWEEN 1 AND 10;
SET upd_qid = LAST_QUERY_ID();
DELETE FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS WHERE TRY_TO_NUMBER(product_id) BETWEEN 11 AND 20;
SELECT COUNT(*) AS rows_now, COUNT_IF(price = '9999.00') AS bad_prices FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS;

-- 3. Time Travel queries: the earlier state of the clone
SELECT COUNT(*) AS rows_then, COUNT_IF(price = '9999.00') AS bad_prices
  FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS BEFORE(STATEMENT => $upd_qid);
SELECT COUNT(*) AS rows_at_timestamp
  FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS AT(TIMESTAMP => $ts_before::TIMESTAMP_LTZ);
-- rows that were lost or changed (then vs now)
SELECT 'lost_or_changed' AS kind, product_id, category, price
  FROM (SELECT * FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS BEFORE(STATEMENT => $upd_qid)
        EXCEPT SELECT * FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS)
  ORDER BY TRY_TO_NUMBER(product_id);

-- 4. restore: clone the table as it was before the damage, then prove it equals the real table both ways
CREATE OR REPLACE TABLE RETAIL360.SCRATCH_P4.TT_PRODUCTS_RESTORED CLONE RETAIL360.SCRATCH_P4.TT_PRODUCTS
  BEFORE(STATEMENT => $upd_qid);
SELECT (SELECT COUNT(*) FROM (SELECT * FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS_RESTORED
                              EXCEPT SELECT * FROM RETAIL360.RAW.PRODUCTS)) AS only_in_restored,
       (SELECT COUNT(*) FROM (SELECT * FROM RETAIL360.RAW.PRODUCTS
                              EXCEPT SELECT * FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS_RESTORED)) AS only_in_raw;   -- expect 0 and 0

-- 5. clone of the restored table, then make it diverge
CREATE OR REPLACE TABLE RETAIL360.SCRATCH_P4.TT_PRODUCTS_CLONE CLONE RETAIL360.SCRATCH_P4.TT_PRODUCTS_RESTORED;
SELECT table_name, clone_group_id, active_bytes, retained_for_clone_bytes
  FROM RETAIL360.INFORMATION_SCHEMA.TABLE_STORAGE_METRICS
  WHERE table_schema = 'SCRATCH_P4' AND table_name LIKE 'TT_PRODUCTS%' ORDER BY table_name;
UPDATE RETAIL360.SCRATCH_P4.TT_PRODUCTS_CLONE SET category = 'CLONE_ONLY' WHERE TRY_TO_NUMBER(product_id) = 1;
SELECT 'restored' AS t, COUNT_IF(category = 'CLONE_ONLY') AS changed_rows FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS_RESTORED
UNION ALL SELECT 'clone', COUNT_IF(category = 'CLONE_ONLY') FROM RETAIL360.SCRATCH_P4.TT_PRODUCTS_CLONE
UNION ALL SELECT 'raw_products (real)', COUNT_IF(category = 'CLONE_ONLY') FROM RETAIL360.RAW.PRODUCTS;
SELECT table_name, clone_group_id, active_bytes, retained_for_clone_bytes
  FROM RETAIL360.INFORMATION_SCHEMA.TABLE_STORAGE_METRICS
  WHERE table_schema = 'SCRATCH_P4' AND table_name LIKE 'TT_PRODUCTS%' ORDER BY table_name;

-- 6. real table untouched
SELECT COUNT(*) AS raw_products_rows, COUNT_IF(price = '9999.00') AS bad_prices FROM RETAIL360.RAW.PRODUCTS;
