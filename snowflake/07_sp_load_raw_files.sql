-- 07_sp_load_raw_files.sql
-- Requirements 4.11 (SP_ naming), 4.17 (loads new files from the stage into RAW), 4.18 (error handling),
-- 4.19 (one audit row per file). Run as ROLE_ENGINEER, AFTER 02, 03 and 06.
--
-- CALL SYNTAX
--   CALL RETAIL360.RAW.SP_LOAD_RAW_FILES();                                   -- production: all folders, RAW schema, SKIP_FILE
--   CALL RETAIL360.RAW.SP_LOAD_RAW_FILES('RAW', 'batch2/');                   -- only files under batch2/
--   CALL RETAIL360.RAW.SP_LOAD_RAW_FILES(P_TARGET_SCHEMA => 'SCRATCH_P4',     -- tests: scratch tables + scratch AUDIT_LOG
--                                        P_FOLDER => 'scratch_p4/b_happy/',
--                                        P_ON_ERROR => 'CONTINUE');
--
-- PARAMETERS
--   P_TARGET_SCHEMA  default 'RAW'       Schema (in RETAIL360) that holds the five tables and its own AUDIT_LOG.
--                                        Only A-Z, 0-9, _ are accepted. Tests use SCRATCH_P4.
--   P_FOLDER         default NULL        Only look at stage paths starting with this text (e.g. 'batch2/').
--                                        NULL or '' means EVERY folder on the stage.
--   P_ON_ERROR       default 'SKIP_FILE' 'SKIP_FILE': a file with any bad record loads nothing and is logged FAILED
--                                        (all-or-nothing; fix and re-upload, the next run retries it).
--                                        'CONTINUE': good rows load, bad rows are dropped, file logged PARTIAL.
--                                        FORCE is never used.
--
-- AUDIT_LOG STATUS VALUES
--   LOADED         every row of the file reached the table
--   PARTIAL        some rows loaded, some rejected (only possible with CONTINUE)
--   FAILED         nothing loaded; error_message says why (COPY error or SQL error). Retried on every run until fixed
--   SKIPPED        file name is not one of customers/products/orders/order_items/promotions .csv; never loaded, logged once
--   NO_NEW_FILES   the run found nothing to load (heartbeat row, so you can see a scheduled run happened)
--   LOADED_MANUAL  batch 1 files loaded by hand before this procedure existed (08_backfill_and_smoke_test.sql)
--
-- Files already loaded (path found in the table's _source_file, or in AUDIT_LOG as LOADED/PARTIAL/LOADED_MANUAL)
-- are ignored and write no audit row. EXECUTE AS CALLER: the procedure never has more rights than whoever calls it
-- (a Task owned by ROLE_ENGINEER behaves the same as a manual call). Names are fully qualified.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

CREATE OR REPLACE PROCEDURE RETAIL360.RAW.SP_LOAD_RAW_FILES(
    P_TARGET_SCHEMA VARCHAR DEFAULT 'RAW',
    P_FOLDER        VARCHAR DEFAULT NULL,
    P_ON_ERROR      VARCHAR DEFAULT 'SKIP_FILE')
  RETURNS VARCHAR
  LANGUAGE SQL
  EXECUTE AS CALLER
AS
$$
DECLARE
  bad_input EXCEPTION (-20001, 'SP_LOAD_RAW_FILES: invalid parameter (schema must be A-Z0-9_, on_error SKIP_FILE or CONTINUE)');
  v_run_id   VARCHAR DEFAULT UUID_STRING();
  v_schema   VARCHAR;
  v_on_error VARCHAR;
  v_audit    VARCHAR;
  v_label    VARCHAR;
  v_table    VARCHAR;
  v_path     VARCHAR;
  v_cols     VARCHAR;
  v_sel      VARCHAR;
  v_sql      VARCHAR;
  v_n        NUMBER;
  v_status   VARCHAR;
  v_parsed   NUMBER;
  v_loaded   NUMBER;
  v_rejected NUMBER;
  v_msg      VARCHAR;
  v_qid      VARCHAR;
  n_files NUMBER DEFAULT 0;
  n_ok NUMBER DEFAULT 0;
  n_failed NUMBER DEFAULT 0;
  n_skipped NUMBER DEFAULT 0;
  n_rows NUMBER DEFAULT 0;
BEGIN
  v_schema   := UPPER(TRIM(P_TARGET_SCHEMA));
  v_on_error := UPPER(TRIM(P_ON_ERROR));
  IF (NOT REGEXP_LIKE(v_schema, '[A-Z0-9_]+') OR v_on_error NOT IN ('SKIP_FILE', 'CONTINUE')) THEN
    RAISE bad_input;
  END IF;
  v_audit := 'RETAIL360.' || v_schema || '.AUDIT_LOG';

  ALTER STAGE RETAIL360.RAW.STG_RETAIL360 REFRESH;

  LET rs_files RESULTSET := (
    SELECT d.relative_path, m.table_name, m.col_list, m.sel_list
    FROM DIRECTORY(@RETAIL360.RAW.STG_RETAIL360) d
    LEFT JOIN (SELECT * FROM VALUES
      ('customers.csv',   'CUSTOMERS',   'customer_id, name, email, city, registration_date, loyalty_score',      '$1, $2, $3, $4, $5, $6'),
      ('products.csv',    'PRODUCTS',    'product_id, name, category, price, stock_quantity, reorder_level',      '$1, $2, $3, $4, $5, $6'),
      ('orders.csv',      'ORDERS',      'order_id, customer_id, order_date, status, order_total',                '$1, $2, $3, $4, $5'),
      ('order_items.csv', 'ORDER_ITEMS', 'order_item_id, order_id, product_id, quantity, unit_price, promotion_id', '$1, $2, $3, $4, $5, $6'),
      ('promotions.csv',  'PROMOTIONS',  'promotion_id, discount_pct, applicable_category, start_date, end_date', '$1, $2, $3, $4, $5')
    ) AS m(file_base, table_name, col_list, sel_list)
      ON LOWER(SPLIT_PART(d.relative_path, '/', -1)) = m.file_base
    WHERE COALESCE(:P_FOLDER, '') = '' OR STARTSWITH(d.relative_path, :P_FOLDER)
    ORDER BY d.relative_path);
  LET c_files CURSOR FOR rs_files;
  FOR f IN c_files DO
    v_path := f.relative_path;
    v_cols := f.col_list;
    v_sel  := f.sel_list;
    v_label := IFF(f.table_name IS NULL, NULL, v_schema || '.' || f.table_name);
    v_table := IFF(f.table_name IS NULL, NULL, 'RETAIL360.' || v_label);
    v_status := NULL;
    v_parsed := NULL;
    v_loaded := NULL;
    v_rejected := NULL;
    v_msg := NULL;
    v_qid := NULL;

    BEGIN
      IF (v_table IS NULL) THEN
        SELECT COUNT(*) INTO :v_n FROM IDENTIFIER(:v_audit) WHERE file_name = :v_path AND status = 'SKIPPED';
        IF (v_n = 0) THEN
          v_status := 'SKIPPED';
          v_msg := 'File name not recognised (expected customers, products, orders, order_items or promotions .csv); not loaded';
        END IF;
      ELSE
        SELECT COUNT(*) INTO :v_n FROM IDENTIFIER(:v_table) WHERE _source_file = :v_path;
        IF (v_n = 0) THEN
          SELECT COUNT(*) INTO :v_n FROM IDENTIFIER(:v_audit)
            WHERE table_name = :v_label AND file_name = :v_path AND status IN ('LOADED', 'LOADED_MANUAL', 'PARTIAL');
        END IF;
        IF (v_n = 0) THEN
          v_sql := 'COPY INTO ' || v_table || ' (' || v_cols || ', _source_file, _loaded_at) '
                || 'FROM (SELECT ' || v_sel || ', METADATA$FILENAME, CURRENT_TIMESTAMP() FROM @RETAIL360.RAW.STG_RETAIL360) '
                || 'FILES = (''' || REPLACE(v_path, '''', '''''') || ''') '
                || 'FILE_FORMAT = (FORMAT_NAME = ''RETAIL360.RAW.FF_CSV_RAW'') '
                || 'ON_ERROR = ' || v_on_error;
          LET rs RESULTSET := (EXECUTE IMMEDIATE :v_sql);
          v_qid := SQLID;
          LET cur CURSOR FOR rs;
          FOR r IN cur DO
            v_parsed   := r."rows_parsed";
            v_loaded   := r."rows_loaded";
            v_rejected := r."errors_seen";
            v_msg      := r."first_error";
            v_status   := CASE r."status" WHEN 'LOADED' THEN 'LOADED' WHEN 'PARTIALLY_LOADED' THEN 'PARTIAL' ELSE 'FAILED' END;
          END FOR;
        END IF;
      END IF;
    EXCEPTION
      WHEN OTHER THEN
        v_status := 'FAILED';
        v_loaded := 0;
        v_msg := SQLERRM;
        v_qid := SQLID;
    END;

    IF (v_status IS NOT NULL) THEN
      INSERT INTO IDENTIFIER(:v_audit)
        (run_id, table_name, file_name, rows_parsed, rows_loaded, rows_rejected, status, error_message, query_id, load_method)
      VALUES (:v_run_id, :v_label, :v_path, :v_parsed, :v_loaded, :v_rejected, :v_status, :v_msg, :v_qid, 'SP_LOAD_RAW_FILES');
      n_files := n_files + 1;
      IF (v_status IN ('LOADED', 'PARTIAL')) THEN
        n_ok := n_ok + 1;
        n_rows := n_rows + v_loaded;
      ELSEIF (v_status = 'FAILED') THEN
        n_failed := n_failed + 1;
      ELSE
        n_skipped := n_skipped + 1;
      END IF;
    END IF;
  END FOR;

  IF (n_files = 0) THEN
    INSERT INTO IDENTIFIER(:v_audit) (run_id, status, error_message, load_method)
      VALUES (:v_run_id, 'NO_NEW_FILES', 'No new files found' || IFF(COALESCE(:P_FOLDER, '') = '', '', ' under ' || :P_FOLDER), 'SP_LOAD_RAW_FILES');
    RETURN 'run ' || v_run_id || ': no new files; nothing loaded';
  END IF;
  RETURN 'run ' || v_run_id || ': files=' || n_files || ' loaded=' || n_ok || ' failed=' || n_failed
         || ' skipped=' || n_skipped || ' rows_loaded=' || n_rows;
END;
$$;

SHOW PROCEDURES LIKE 'SP_LOAD_RAW_FILES' IN SCHEMA RETAIL360.RAW;
