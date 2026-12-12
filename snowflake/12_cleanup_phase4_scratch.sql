-- 12_cleanup_phase4_scratch.sql
-- Removes every scratch object created in Phase 4. Run as ROLE_ENGINEER, only after the object list was approved.
-- Touches ONLY: schema SCRATCH_P4 (all its tables) and stage folder scratch_p4/.
-- The five real RAW tables, AUDIT_LOG, STG_RETAIL360 itself, FF_CSV_RAW, batch1/ files and SP_LOAD_RAW_FILES are kept.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;

DROP SCHEMA IF EXISTS RETAIL360.SCRATCH_P4;
REMOVE @RETAIL360.RAW.STG_RETAIL360/scratch_p4/;
ALTER STAGE RETAIL360.RAW.STG_RETAIL360 REFRESH;

SELECT COUNT(*) AS scratch_files_left FROM DIRECTORY(@RETAIL360.RAW.STG_RETAIL360) WHERE relative_path LIKE 'scratch_p4/%';
SHOW SCHEMAS LIKE 'SCRATCH%' IN DATABASE RETAIL360;
