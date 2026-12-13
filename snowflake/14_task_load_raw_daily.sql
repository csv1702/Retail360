-- 14_task_load_raw_daily.sql
-- Requirements 4.12 (TSK_ naming), 7.1 (scheduled Task that calls the load procedure).
-- Run as ROLE_ENGINEER, AFTER 07_sp_load_raw_files.sql. Re-runnable (CREATE OR REPLACE).
--
-- ONE-TIME ADMIN STEP (run by the project owner as ACCOUNTADMIN, never by the pipeline):
--   USE ROLE ACCOUNTADMIN;
--   GRANT EXECUTE TASK ON ACCOUNT TO ROLE ROLE_ENGINEER;
-- Without it, EXECUTE TASK / ALTER TASK ... RESUME fail for ROLE_ENGINEER. CREATE TASK on RAW and USAGE on
-- WH_RETAIL360 are already held (checked with SHOW GRANTS).
--
-- The Task only LOADS new stage files into RAW. It does not run dbt; dbt is run from the command line by
-- scripts/run_pipeline.py (requirement 7.2).
--
-- A file error does NOT fail the Task: the procedure catches it and writes a FAILED row to RAW.AUDIT_LOG.
-- So SUSPEND_TASK_AFTER_NUM_FAILURES only reacts to a procedure crash. Check AUDIT_LOG (15_monitoring.sql).
--
-- OPERATING
--   Run once now (works while suspended):  EXECUTE TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY;
--   Start the schedule:                    ALTER TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY RESUME;
--   Stop the schedule:                     ALTER TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY SUSPEND;

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

CREATE OR REPLACE TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY
  WAREHOUSE = WH_RETAIL360
  SCHEDULE = 'USING CRON 30 6 * * * Asia/Kolkata'
  ALLOW_OVERLAPPING_EXECUTION = FALSE
  USER_TASK_TIMEOUT_MS = 600000
  SUSPEND_TASK_AFTER_NUM_FAILURES = 3
  COMMENT = 'Daily load of new stage files into RAW (requirements 4.12, 7.1). Created SUSPENDED.'
AS
  CALL RETAIL360.RAW.SP_LOAD_RAW_FILES();

-- CREATE OR REPLACE already leaves a task suspended; this line makes that explicit and keeps re-runs safe.
ALTER TASK RETAIL360.RAW.TSK_LOAD_RAW_DAILY SUSPEND;

SHOW TASKS LIKE 'TSK_LOAD_RAW_DAILY' IN SCHEMA RETAIL360.RAW;   -- state must be 'suspended'
