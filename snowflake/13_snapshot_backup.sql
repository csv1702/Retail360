-- 13_snapshot_backup.sql (Phase 9, item 6): baseline backups of the two snapshot tables BEFORE batch 2 is loaded.
-- Snapshot history cannot be rebuilt (CLAUDE.md), so each table is zero-copy cloned into INTERMEDIATE, a schema ROLE_ANALYST cannot read.
-- IF NOT EXISTS (never OR REPLACE): a re-run can never overwrite an existing backup.
-- Run as ROLE_ENGINEER:  snow sql -c retail360 -f snowflake/13_snapshot_backup.sql
-- Restore steps: docs/snowflake_notes.md section 5. Do NOT restore without asking the project owner (it replaces the live snapshot).

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;

CREATE TABLE IF NOT EXISTS INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP CLONE MARTS.SNAP_CUSTOMERS;
CREATE TABLE IF NOT EXISTS INTERMEDIATE.SNAP_PRODUCTS_BASELINE_BACKUP  CLONE MARTS.SNAP_PRODUCTS;

-- Check 1: row counts and content fingerprint, live snapshot vs backup (must be equal pairwise).
SELECT 'SNAP_CUSTOMERS' AS object_name, COUNT(*) AS row_count, HASH_AGG(*) AS fingerprint FROM MARTS.SNAP_CUSTOMERS
UNION ALL
SELECT 'SNAP_CUSTOMERS_BASELINE_BACKUP', COUNT(*), HASH_AGG(*) FROM INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP
UNION ALL
SELECT 'SNAP_PRODUCTS', COUNT(*), HASH_AGG(*) FROM MARTS.SNAP_PRODUCTS
UNION ALL
SELECT 'SNAP_PRODUCTS_BASELINE_BACKUP', COUNT(*), HASH_AGG(*) FROM INTERMEDIATE.SNAP_PRODUCTS_BASELINE_BACKUP;

-- Check 2: the backups are permanent tables (not transient) and live in INTERMEDIATE.
SELECT table_schema, table_name, table_type, is_transient, row_count
FROM RETAIL360.INFORMATION_SCHEMA.TABLES
WHERE table_name IN ('SNAP_CUSTOMERS_BASELINE_BACKUP', 'SNAP_PRODUCTS_BASELINE_BACKUP', 'SNAP_CUSTOMERS', 'SNAP_PRODUCTS')
ORDER BY table_name;
