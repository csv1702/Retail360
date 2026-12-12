-- 06_audit_log.sql
-- Requirements 4.13 (AUDIT_LOG naming) and 4.19 (table name, file name, rows loaded, rows rejected, status, load time).
-- Run as ROLE_ENGINEER. IF NOT EXISTS: the table holds history, so never CREATE OR REPLACE.
-- One row per file per load run, plus one NO_NEW_FILES row for a run that found nothing to load.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

CREATE TABLE IF NOT EXISTS RETAIL360.RAW.AUDIT_LOG (
  run_id         VARCHAR       NOT NULL,                              -- one value per procedure call; groups the rows of one run
  table_name     VARCHAR,                                             -- e.g. RAW.CUSTOMERS (NULL for SKIPPED unknown files and NO_NEW_FILES)
  file_name      VARCHAR,                                             -- stage-relative path, same text as _source_file (batch1/customers.csv)
  rows_parsed    NUMBER,                                              -- rows Snowflake read from the file
  rows_loaded    NUMBER,                                              -- rows that reached the table
  rows_rejected  NUMBER,                                              -- errors Snowflake counted (see docs/snowflake_notes.md)
  status         VARCHAR       NOT NULL,                              -- LOADED | PARTIAL | FAILED | SKIPPED | NO_NEW_FILES | LOADED_MANUAL
  load_time      TIMESTAMP_LTZ NOT NULL DEFAULT CURRENT_TIMESTAMP(),  -- when this row was written
  error_message  VARCHAR,                                             -- first error text, SQL error, or the reason for SKIPPED
  query_id       VARCHAR,                                             -- the COPY statement's query id, for query history
  load_method    VARCHAR                                              -- SP_LOAD_RAW_FILES or MANUAL_COPY
)
COMMENT = 'One row per file per load run (plus one NO_NEW_FILES row per empty run)';

DESC TABLE RETAIL360.RAW.AUDIT_LOG;
