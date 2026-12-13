-- 16_snapshot_backup_postbatch2.sql (Phase 11 part B): backups of the two snapshot tables AFTER batch 2 was captured.
-- Snapshot history cannot be rebuilt (CLAUDE.md). The baseline backups (13_snapshot_backup.sql) hold only the pre-batch-2 state;
-- these hold baseline + batch 2 versions. IF NOT EXISTS (never OR REPLACE): a re-run can never overwrite an existing backup.
-- Run as ROLE_ENGINEER, only when the live snapshots are in the state you want to keep:
--   snow sql -c retail360 -f snowflake/16_snapshot_backup_postbatch2.sql
-- Restore only after asking the project owner (it replaces the live snapshot). Steps: docs/snowflake_notes.md section 5.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;

CREATE TABLE IF NOT EXISTS INTERMEDIATE.SNAP_CUSTOMERS_POSTBATCH2_BACKUP CLONE MARTS.SNAP_CUSTOMERS;
CREATE TABLE IF NOT EXISTS INTERMEDIATE.SNAP_PRODUCTS_POSTBATCH2_BACKUP  CLONE MARTS.SNAP_PRODUCTS;

-- Check: row counts and fingerprint (same column set as the baseline), live vs backup, must be equal pairwise.
SELECT 'SNAP_CUSTOMERS' AS object_name, COUNT(*) AS row_count, HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) AS fingerprint FROM MARTS.SNAP_CUSTOMERS
UNION ALL
SELECT 'SNAP_CUSTOMERS_POSTBATCH2_BACKUP', COUNT(*), HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) FROM INTERMEDIATE.SNAP_CUSTOMERS_POSTBATCH2_BACKUP
UNION ALL
SELECT 'SNAP_PRODUCTS', COUNT(*), HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) FROM MARTS.SNAP_PRODUCTS
UNION ALL
SELECT 'SNAP_PRODUCTS_POSTBATCH2_BACKUP', COUNT(*), HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) FROM INTERMEDIATE.SNAP_PRODUCTS_POSTBATCH2_BACKUP;

-- Check: permanent tables (IS_TRANSIENT = NO) in INTERMEDIATE.
SELECT table_schema, table_name, is_transient, row_count
FROM RETAIL360.INFORMATION_SCHEMA.TABLES
WHERE table_name LIKE 'SNAP_%BACKUP' ORDER BY table_name;
