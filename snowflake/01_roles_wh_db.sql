-- 01_roles_wh_db.sql
-- RECORD of the admin setup that was done by hand in Snowsight (requirements 4.2-4.8, 4.20-4.22; deliverable 8.2).
-- This file documents what exists. The pipeline and Claude do NOT run it. If you ever rebuild the account,
-- run it as ACCOUNTADMIN (it creates roles, so it needs SECURITYADMIN or ACCOUNTADMIN) and replace <your_user>.
-- Reconstructed from SHOW GRANTS; compare it with what you ran. 00_warehouse_fix_accountadmin.sql stays as
-- the history of replacing the original ADAPTIVE warehouse.
-- Naming (requirement 4): ROLE_ for roles, WH_ for warehouses.

-- Roles ---------------------------------------------------------------------------------------------
CREATE ROLE IF NOT EXISTS ROLE_ENGINEER COMMENT = 'Retail360 engineering: read/write';
CREATE ROLE IF NOT EXISTS ROLE_ANALYST  COMMENT = 'Retail360 analysts: read-only on MARTS';
GRANT ROLE ROLE_ANALYST  TO ROLE ROLE_ENGINEER;     -- the engineer inherits analyst access
GRANT ROLE ROLE_ENGINEER TO ROLE SYSADMIN;
GRANT ROLE ROLE_ENGINEER TO USER <your_user>;

-- Warehouse: dedicated, X-Small, auto-suspend (4.20) -------------------------------------------------
CREATE WAREHOUSE IF NOT EXISTS WH_RETAIL360
  WAREHOUSE_TYPE      = 'STANDARD'
  WAREHOUSE_SIZE      = 'XSMALL'
  AUTO_SUSPEND        = 60
  AUTO_RESUME         = TRUE
  INITIALLY_SUSPENDED = TRUE
  COMMENT             = 'Retail360 dedicated warehouse (X-Small, auto-suspend)';
GRANT USAGE, OPERATE, MODIFY ON WAREHOUSE WH_RETAIL360 TO ROLE ROLE_ENGINEER;
GRANT USAGE                  ON WAREHOUSE WH_RETAIL360 TO ROLE ROLE_ANALYST;

-- Database and schemas (4.2-4.6) ---------------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS RETAIL360;
CREATE SCHEMA IF NOT EXISTS RETAIL360.RAW;            -- original CSV data, loaded as-is
CREATE SCHEMA IF NOT EXISTS RETAIL360.STAGING;        -- cleaned and standardized tables
CREATE SCHEMA IF NOT EXISTS RETAIL360.INTERMEDIATE;   -- derived metrics and business logic
CREATE SCHEMA IF NOT EXISTS RETAIL360.MARTS;          -- final dimension and fact tables

-- Grants: engineering read/write everywhere (4.21), analysts read-only on MARTS (4.22) --------------
GRANT ALL ON DATABASE RETAIL360                   TO ROLE ROLE_ENGINEER;
GRANT ALL ON ALL SCHEMAS IN DATABASE RETAIL360    TO ROLE ROLE_ENGINEER;
GRANT ALL ON FUTURE SCHEMAS IN DATABASE RETAIL360 TO ROLE ROLE_ENGINEER;

GRANT USAGE ON DATABASE RETAIL360     TO ROLE ROLE_ANALYST;
GRANT USAGE ON SCHEMA RETAIL360.MARTS TO ROLE ROLE_ANALYST;       -- analysts see MARTS only
GRANT SELECT ON FUTURE TABLES IN SCHEMA RETAIL360.MARTS TO ROLE ROLE_ANALYST;
GRANT SELECT ON FUTURE VIEWS  IN SCHEMA RETAIL360.MARTS TO ROLE ROLE_ANALYST;
