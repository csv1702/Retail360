-- 00_warehouse_fix_accountadmin.sql
-- Requirement 4.20: dedicated virtual warehouse, X-Small, auto-suspend enabled.
-- WH_RETAIL360 was created as an ADAPTIVE warehouse (no size / auto-suspend), so we replace it
-- with a standard X-Small. Run this ONCE in Snowsight as ACCOUNTADMIN. Re-runnable.
-- (CREATE OR REPLACE drops the old warehouse's grants, so they are re-applied below.)

USE ROLE ACCOUNTADMIN;

CREATE OR REPLACE WAREHOUSE WH_RETAIL360
  WAREHOUSE_TYPE      = 'STANDARD'
  WAREHOUSE_SIZE      = 'XSMALL'
  AUTO_SUSPEND        = 60          -- seconds idle before suspending (saves credits)
  AUTO_RESUME         = TRUE
  INITIALLY_SUSPENDED = TRUE
  COMMENT             = 'Retail360 dedicated warehouse (X-Small, auto-suspend)';

GRANT USAGE, OPERATE, MODIFY ON WAREHOUSE WH_RETAIL360 TO ROLE ROLE_ENGINEER;
GRANT USAGE                  ON WAREHOUSE WH_RETAIL360 TO ROLE ROLE_ANALYST;

-- Check: expect TYPE=STANDARD, SIZE=X-Small, AUTO_SUSPEND=60, AUTO_RESUME=true
SHOW WAREHOUSES LIKE 'WH_RETAIL360';
