-- 04_load_batch1.sql
-- Requirement 4.16 (load the datasets into RAW using COPY INTO) and 3.7 (CSVs in a Snowflake stage).
-- Run as ROLE_ENGINEER, AFTER 02 and 03.
--
-- STEP 0 (shell, not SQL) - upload the five CSVs from the project root. No --overwrite, no --auto-compress,
-- so file names stay exactly as they are and existing files are never replaced (Snowflake tracks loaded
-- files by name + ETag; a changed file with the same name could be treated as new). Copying the five CSVs by
-- name keeps the two _*.json helper files out of the stage. (A quoted glob "data/batch1/*.csv" was tried
-- first but the CLI on Windows rejected it with "unexpected extra arguments", so one command per file is used.)
--
--   snow stage copy data/batch1/customers.csv   @RETAIL360.RAW.STG_RETAIL360/batch1/ -c retail360
--   snow stage copy data/batch1/products.csv    @RETAIL360.RAW.STG_RETAIL360/batch1/ -c retail360
--   snow stage copy data/batch1/orders.csv      @RETAIL360.RAW.STG_RETAIL360/batch1/ -c retail360
--   snow stage copy data/batch1/order_items.csv @RETAIL360.RAW.STG_RETAIL360/batch1/ -c retail360
--   snow stage copy data/batch1/promotions.csv  @RETAIL360.RAW.STG_RETAIL360/batch1/ -c retail360
--
-- Double-load protection: for 64 days Snowflake remembers, per target table, every file it loaded (name + ETag).
-- Re-running a COPY on an unchanged file loads 0 rows. FORCE is deliberately NOT used.
-- ON_ERROR = ABORT_STATEMENT: a bad file fails that statement and loads nothing. All RAW columns are VARCHAR,
-- so type errors cannot happen; only structural problems (broken quote, unreadable file) can, and for the
-- first load we want to stop and look. The Phase 4 load procedure will use a softer setting and record
-- rejected rows in AUDIT_LOG.
-- Note: ERROR_ON_COLUMN_COUNT_MISMATCH is ignored by Snowflake when COPY uses a SELECT, so row shape is
-- checked after the load (05_verify_raw_load.sql).

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

ALTER STAGE RETAIL360.RAW.STG_RETAIL360 REFRESH;     -- internal stages need a manual directory-table refresh

COPY INTO RETAIL360.RAW.CUSTOMERS
  (customer_id, name, email, city, registration_date, loyalty_score, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @RETAIL360.RAW.STG_RETAIL360/batch1/)
FILES = ('customers.csv')
FILE_FORMAT = (FORMAT_NAME = 'RETAIL360.RAW.FF_CSV_RAW')
ON_ERROR = ABORT_STATEMENT;

COPY INTO RETAIL360.RAW.PRODUCTS
  (product_id, name, category, price, stock_quantity, reorder_level, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @RETAIL360.RAW.STG_RETAIL360/batch1/)
FILES = ('products.csv')
FILE_FORMAT = (FORMAT_NAME = 'RETAIL360.RAW.FF_CSV_RAW')
ON_ERROR = ABORT_STATEMENT;

COPY INTO RETAIL360.RAW.ORDERS
  (order_id, customer_id, order_date, status, order_total, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @RETAIL360.RAW.STG_RETAIL360/batch1/)
FILES = ('orders.csv')
FILE_FORMAT = (FORMAT_NAME = 'RETAIL360.RAW.FF_CSV_RAW')
ON_ERROR = ABORT_STATEMENT;

COPY INTO RETAIL360.RAW.ORDER_ITEMS
  (order_item_id, order_id, product_id, quantity, unit_price, promotion_id, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @RETAIL360.RAW.STG_RETAIL360/batch1/)
FILES = ('order_items.csv')
FILE_FORMAT = (FORMAT_NAME = 'RETAIL360.RAW.FF_CSV_RAW')
ON_ERROR = ABORT_STATEMENT;

COPY INTO RETAIL360.RAW.PROMOTIONS
  (promotion_id, discount_pct, applicable_category, start_date, end_date, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @RETAIL360.RAW.STG_RETAIL360/batch1/)
FILES = ('promotions.csv')
FILE_FORMAT = (FORMAT_NAME = 'RETAIL360.RAW.FF_CSV_RAW')
ON_ERROR = ABORT_STATEMENT;
