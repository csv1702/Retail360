-- 02_file_formats_stage.sql
-- Requirements 4.9 (FF_), 4.10 (STG_), 4.14 (file format), 4.15 (internal stage).
-- Run as ROLE_ENGINEER. Re-runnable: the file format holds no data (OR REPLACE is safe);
-- the stage holds files, so it is IF NOT EXISTS only.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

-- RAW means "as-is": nothing is trimmed, unescaped or converted while loading.
CREATE OR REPLACE FILE FORMAT RETAIL360.RAW.FF_CSV_RAW
  TYPE                           = CSV
  FIELD_DELIMITER                = ','
  RECORD_DELIMITER               = '\n'
  SKIP_HEADER                    = 1                -- first line is the column names
  FIELD_OPTIONALLY_ENCLOSED_BY   = '"'              -- quotes optional: a future value containing a comma still loads correctly
  EMPTY_FIELD_AS_NULL            = TRUE             -- an empty field (,,) becomes SQL NULL
  NULL_IF                        = ()               -- no text (such as \N or NULL) is turned into NULL
  TRIM_SPACE                     = FALSE            -- padded values such as ' CANCELLED ' stay padded
  ESCAPE_UNENCLOSED_FIELD        = NONE             -- a backslash is ordinary text, so nothing is altered
  ERROR_ON_COLUMN_COUNT_MISMATCH = TRUE             -- documented intent; Snowflake ignores it when COPY uses a SELECT (see PROGRESS.md)
  ENCODING                       = 'UTF8'
  COMMENT                        = 'Retail360 RAW CSV: values loaded exactly as written';

-- Internal named stage with a directory table. Layout:  batch1/  and  batch2/ (batch2 stays empty until Phase 11).
-- Never CREATE OR REPLACE a stage: that would delete the staged files.
CREATE STAGE IF NOT EXISTS RETAIL360.RAW.STG_RETAIL360
  FILE_FORMAT = RETAIL360.RAW.FF_CSV_RAW
  DIRECTORY   = (ENABLE = TRUE)
  ENCRYPTION  = (TYPE = 'SNOWFLAKE_SSE')
  COMMENT     = 'Landing area for CSV files. Folders: batch1/, batch2/';

SHOW FILE FORMATS LIKE 'FF_CSV_RAW' IN SCHEMA RETAIL360.RAW;
SHOW STAGES LIKE 'STG_RETAIL360' IN SCHEMA RETAIL360.RAW;
