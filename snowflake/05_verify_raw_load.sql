-- 05_verify_raw_load.sql  (READ-ONLY: only SELECT / LIST / SHOW)
-- Verifies the batch 1 load into RAW (requirements 3.7, 4.15, 4.16, 4.3). Run as ROLE_ENGINEER after 04.
-- Expected values are the data-row counts of data/batch1/*.csv and the counts in data/batch1/_defects_manifest.json.
-- The credits query is last because ROLE_ENGINEER may not be allowed to run it.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

-- a. Stage contents ------------------------------------------------------------------------------------
LIST @RETAIL360.RAW.STG_RETAIL360;
SELECT relative_path, size, last_modified FROM DIRECTORY(@RETAIL360.RAW.STG_RETAIL360) ORDER BY relative_path;

-- b. Row counts vs CSV data rows (RAW is as-is, so duplicates must still be there) ------------------------
WITH expected (table_name, csv_rows) AS (
  SELECT * FROM VALUES ('CUSTOMERS', 2040), ('PRODUCTS', 202), ('ORDERS', 25250),
                       ('ORDER_ITEMS', 60369), ('PROMOTIONS', 9)),
actual (table_name, raw_rows, files, source_files) AS (
  SELECT 'CUSTOMERS',   COUNT(*), COUNT(DISTINCT _source_file), MIN(_source_file) FROM RAW.CUSTOMERS   UNION ALL
  SELECT 'PRODUCTS',    COUNT(*), COUNT(DISTINCT _source_file), MIN(_source_file) FROM RAW.PRODUCTS    UNION ALL
  SELECT 'ORDERS',      COUNT(*), COUNT(DISTINCT _source_file), MIN(_source_file) FROM RAW.ORDERS      UNION ALL
  SELECT 'ORDER_ITEMS', COUNT(*), COUNT(DISTINCT _source_file), MIN(_source_file) FROM RAW.ORDER_ITEMS UNION ALL
  SELECT 'PROMOTIONS',  COUNT(*), COUNT(DISTINCT _source_file), MIN(_source_file) FROM RAW.PROMOTIONS)
SELECT e.table_name, e.csv_rows, a.raw_rows, a.files, a.source_files,
       IFF(e.csv_rows = a.raw_rows AND a.files = 1, 'PASS', 'FAIL') AS result
FROM expected e JOIN actual a USING (table_name)
ORDER BY e.table_name;

-- Shape guard (ERROR_ON_COLUMN_COUNT_MISMATCH is ignored when COPY uses a SELECT, so check the rows here).
-- 1) no NULL in the ID/key columns; 2) no NULL in the last business column (a short row would leave it NULL);
-- 3) the header line must not have been loaded as data.
-- order_items: promotion_id is the last column but is legitimately empty on most rows, so the last REQUIRED
-- column (unit_price) is guarded instead; a row short only by promotion_id cannot be detected this way.
SELECT 'CUSTOMERS' AS table_name,
       COUNT_IF(customer_id IS NULL) AS null_keys, COUNT_IF(loyalty_score IS NULL) AS null_last_col,
       COUNT_IF(customer_id = 'customer_id') AS header_rows,
       IFF(null_keys = 0 AND null_last_col = 0 AND header_rows = 0, 'PASS', 'FAIL') AS result FROM RAW.CUSTOMERS
UNION ALL
SELECT 'PRODUCTS', COUNT_IF(product_id IS NULL), COUNT_IF(reorder_level IS NULL), COUNT_IF(product_id = 'product_id'),
       IFF(COUNT_IF(product_id IS NULL) = 0 AND COUNT_IF(reorder_level IS NULL) = 0 AND COUNT_IF(product_id = 'product_id') = 0, 'PASS', 'FAIL') FROM RAW.PRODUCTS
UNION ALL
SELECT 'ORDERS', COUNT_IF(order_id IS NULL OR customer_id IS NULL), COUNT_IF(order_total IS NULL), COUNT_IF(order_id = 'order_id'),
       IFF(COUNT_IF(order_id IS NULL OR customer_id IS NULL) = 0 AND COUNT_IF(order_total IS NULL) = 0 AND COUNT_IF(order_id = 'order_id') = 0, 'PASS', 'FAIL') FROM RAW.ORDERS
UNION ALL
SELECT 'ORDER_ITEMS', COUNT_IF(order_item_id IS NULL OR order_id IS NULL OR product_id IS NULL), COUNT_IF(unit_price IS NULL), COUNT_IF(order_item_id = 'order_item_id'),
       IFF(COUNT_IF(order_item_id IS NULL OR order_id IS NULL OR product_id IS NULL) = 0 AND COUNT_IF(unit_price IS NULL) = 0 AND COUNT_IF(order_item_id = 'order_item_id') = 0, 'PASS', 'FAIL') FROM RAW.ORDER_ITEMS
UNION ALL
SELECT 'PROMOTIONS', COUNT_IF(promotion_id IS NULL), COUNT_IF(end_date IS NULL), COUNT_IF(promotion_id = 'promotion_id'),
       IFF(COUNT_IF(promotion_id IS NULL) = 0 AND COUNT_IF(end_date IS NULL) = 0 AND COUNT_IF(promotion_id = 'promotion_id') = 0, 'PASS', 'FAIL') FROM RAW.PROMOTIONS;

-- c. Five sample rows per table ---------------------------------------------------------------------------
SELECT * FROM RAW.CUSTOMERS   ORDER BY TRY_TO_NUMBER(customer_id)   LIMIT 5;
SELECT * FROM RAW.PRODUCTS    ORDER BY TRY_TO_NUMBER(product_id)    LIMIT 5;
SELECT * FROM RAW.ORDERS      ORDER BY TRY_TO_NUMBER(order_id)      LIMIT 5;
SELECT * FROM RAW.ORDER_ITEMS ORDER BY TRY_TO_NUMBER(order_item_id) LIMIT 5;
SELECT * FROM RAW.PROMOTIONS  ORDER BY TRY_TO_NUMBER(promotion_id)  LIMIT 5;

-- d. Injected defects: how empty fields arrived (NULL vs empty string), and a PASS/FAIL against the
--    manifest counts in data/batch1/_defects_manifest.json (blank_city 20, blank_email 20, status_case_padding 250)
SELECT 'customers.city' AS col, COUNT_IF(city IS NULL) AS nulls, COUNT_IF(city = '') AS empty_strings,
       COUNT_IF(city IS NOT NULL AND city <> '' AND TRIM(city) = '') AS spaces_only FROM RAW.CUSTOMERS
UNION ALL SELECT 'customers.email', COUNT_IF(email IS NULL), COUNT_IF(email = ''), COUNT_IF(email IS NOT NULL AND email <> '' AND TRIM(email) = '') FROM RAW.CUSTOMERS
UNION ALL SELECT 'orders.status', COUNT_IF(status IS NULL), COUNT_IF(status = ''), COUNT_IF(status IS NOT NULL AND status <> '' AND TRIM(status) = '') FROM RAW.ORDERS
UNION ALL SELECT 'order_items.promotion_id', COUNT_IF(promotion_id IS NULL), COUNT_IF(promotion_id = ''), COUNT_IF(promotion_id IS NOT NULL AND promotion_id <> '' AND TRIM(promotion_id) = '') FROM RAW.ORDER_ITEMS;

SELECT 'blank city (NULL or empty)' AS defect, 20 AS manifest, COUNT_IF(city IS NULL OR TRIM(city) = '') AS in_raw,
       IFF(manifest = in_raw, 'PASS', 'FAIL') AS result FROM RAW.CUSTOMERS
UNION ALL SELECT 'blank email (NULL or empty)', 20, COUNT_IF(email IS NULL OR TRIM(email) = ''),
       IFF(20 = COUNT_IF(email IS NULL OR TRIM(email) = ''), 'PASS', 'FAIL') FROM RAW.CUSTOMERS
UNION ALL SELECT 'non-canonical status (case/padding)', 250,
       COUNT_IF(status IS NULL OR status NOT IN ('Completed', 'Cancelled', 'Returned')),
       IFF(250 = COUNT_IF(status IS NULL OR status NOT IN ('Completed', 'Cancelled', 'Returned')), 'PASS', 'FAIL') FROM RAW.ORDERS;

SELECT '[' || status || ']' AS status_as_loaded, COUNT(*) AS orders FROM RAW.ORDERS GROUP BY status ORDER BY orders DESC;

-- e. COPY_HISTORY for the load (files, rows parsed, rows loaded, errors) ----------------------------------------
SELECT * FROM (
  SELECT table_name, file_name, status, row_parsed, row_count AS rows_loaded, error_count, first_error_message, last_load_time
  FROM TABLE(RETAIL360.INFORMATION_SCHEMA.COPY_HISTORY(TABLE_NAME => 'CUSTOMERS',   START_TIME => DATEADD('hour', -6, CURRENT_TIMESTAMP()))) UNION ALL
  SELECT table_name, file_name, status, row_parsed, row_count, error_count, first_error_message, last_load_time
  FROM TABLE(RETAIL360.INFORMATION_SCHEMA.COPY_HISTORY(TABLE_NAME => 'PRODUCTS',    START_TIME => DATEADD('hour', -6, CURRENT_TIMESTAMP()))) UNION ALL
  SELECT table_name, file_name, status, row_parsed, row_count, error_count, first_error_message, last_load_time
  FROM TABLE(RETAIL360.INFORMATION_SCHEMA.COPY_HISTORY(TABLE_NAME => 'ORDERS',      START_TIME => DATEADD('hour', -6, CURRENT_TIMESTAMP()))) UNION ALL
  SELECT table_name, file_name, status, row_parsed, row_count, error_count, first_error_message, last_load_time
  FROM TABLE(RETAIL360.INFORMATION_SCHEMA.COPY_HISTORY(TABLE_NAME => 'ORDER_ITEMS', START_TIME => DATEADD('hour', -6, CURRENT_TIMESTAMP()))) UNION ALL
  SELECT table_name, file_name, status, row_parsed, row_count, error_count, first_error_message, last_load_time
  FROM TABLE(RETAIL360.INFORMATION_SCHEMA.COPY_HISTORY(TABLE_NAME => 'PROMOTIONS',  START_TIME => DATEADD('hour', -6, CURRENT_TIMESTAMP())))
) ORDER BY table_name;

-- f. Warehouse credits used so far (may be denied for ROLE_ENGINEER; if so read it in Snowsight:
--    Admin > Cost Management). Kept last so a denial does not hide the results above.
SELECT warehouse_name, SUM(credits_used) AS credits_used, MIN(start_time) AS from_time, MAX(end_time) AS to_time
FROM TABLE(RETAIL360.INFORMATION_SCHEMA.WAREHOUSE_METERING_HISTORY(
       DATE_RANGE_START => DATEADD('day', -3, CURRENT_TIMESTAMP()), WAREHOUSE_NAME => 'WH_RETAIL360'))
GROUP BY warehouse_name;
