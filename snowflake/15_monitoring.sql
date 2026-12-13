-- 15_monitoring.sql
-- Requirements 7.8 (task history), 7.9 (query history), 7.10 (warehouse credits). Read-only queries.
-- Sections A-C: run as ROLE_ENGINEER (Claude can run these). Section D: run by the project owner as
-- ACCOUNTADMIN in Snowsight, then paste the results back.

-- ============ A. run as ROLE_ENGINEER: task and load monitoring ============
USE ROLE ROLE_ENGINEER; USE WAREHOUSE WH_RETAIL360; USE DATABASE RETAIL360;

SHOW TASKS LIKE 'TSK_LOAD_RAW_DAILY' IN SCHEMA RETAIL360.RAW;      -- state (suspended/started), schedule

SELECT name, state, scheduled_from, scheduled_time, completed_time, error_code, error_message
FROM TABLE(RETAIL360.INFORMATION_SCHEMA.TASK_HISTORY(TASK_NAME => 'TSK_LOAD_RAW_DAILY', RESULT_LIMIT => 20))
ORDER BY scheduled_time DESC;

SELECT load_time, status, table_name, file_name, rows_loaded, rows_rejected, error_message
FROM RETAIL360.RAW.AUDIT_LOG ORDER BY load_time DESC LIMIT 20;

SELECT COUNT(*) AS failed_or_skipped_files FROM RETAIL360.RAW.AUDIT_LOG WHERE status IN ('FAILED', 'SKIPPED');

-- ============ B. run as ROLE_ENGINEER: query history of the load and dbt runs (last 6 days: the function refuses anything older than 7 days, own queries) ============
SELECT start_time, query_type, warehouse_name, execution_status,
       ROUND(total_elapsed_time / 1000, 1) AS seconds, LEFT(query_text, 90) AS query_start
FROM TABLE(RETAIL360.INFORMATION_SCHEMA.QUERY_HISTORY(END_TIME_RANGE_START => DATEADD('day', -6, CURRENT_TIMESTAMP()), RESULT_LIMIT => 10000))
WHERE query_text ILIKE '%SP_LOAD_RAW_FILES%' AND query_type = 'CALL'
ORDER BY start_time DESC LIMIT 20;

-- dbt statements are tagged by dbt's query comment (app: dbt)
SELECT DATE_TRUNC('hour', start_time) AS hour, COUNT(*) AS statements,
       ROUND(SUM(total_elapsed_time) / 1000, 0) AS total_seconds,
       SUM(IFF(execution_status <> 'SUCCESS', 1, 0)) AS not_success
FROM TABLE(RETAIL360.INFORMATION_SCHEMA.QUERY_HISTORY(END_TIME_RANGE_START => DATEADD('day', -6, CURRENT_TIMESTAMP()), RESULT_LIMIT => 10000))
WHERE query_text ILIKE '%"app": "dbt"%' AND query_text NOT ILIKE '%QUERY_HISTORY%'   -- not this monitoring query itself
  AND execution_status <> 'RUNNING'
GROUP BY 1 ORDER BY 1 DESC;

-- ============ C. run as ROLE_ENGINEER: warehouse credits (INFORMATION_SCHEMA, may lag; may be refused) ============
SELECT start_time, end_time, credits_used
FROM TABLE(RETAIL360.INFORMATION_SCHEMA.WAREHOUSE_METERING_HISTORY(DATEADD('day', -7, CURRENT_DATE()), CURRENT_DATE(), 'WH_RETAIL360'))
ORDER BY start_time DESC LIMIT 48;

-- ============ D. run by the project owner as ACCOUNTADMIN in Snowsight (paste results back) ============
-- USE ROLE ACCOUNTADMIN;

-- D1. Warehouse credits per day, last 14 days (up to ~3 hours delay)
SELECT DATE_TRUNC('day', start_time) AS day, SUM(credits_used) AS credits, SUM(credits_used_compute) AS compute_credits
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE warehouse_name = 'WH_RETAIL360' AND start_time >= DATEADD('day', -14, CURRENT_TIMESTAMP())
GROUP BY 1 ORDER BY 1 DESC;

-- D2. All metered services per day, last 14 days (shows the dashboard's compute pool as its own service type)
SELECT DATE_TRUNC('day', start_time) AS day, service_type, SUM(credits_used) AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_HISTORY
WHERE start_time >= DATEADD('day', -14, CURRENT_TIMESTAMP())
GROUP BY 1, 2 ORDER BY 1 DESC, 3 DESC;

-- D3. Compute pool used by the dashboard (state, nodes, auto-suspend)
SHOW COMPUTE POOLS;

-- D4. Task runs older than 7 days / by other users
-- SCHEDULED_FROM: 'SCHEDULE' = run by the Task schedule, 'EXECUTE TASK' = started by hand (read from history 2026-12-13)
SELECT name, state, scheduled_from, scheduled_time, completed_time, error_message
FROM SNOWFLAKE.ACCOUNT_USAGE.TASK_HISTORY WHERE name = 'TSK_LOAD_RAW_DAILY'
ORDER BY scheduled_time DESC LIMIT 20;

-- ============ E. run as ROLE_ENGINEER: snapshot and RAW check used in the pipeline proof ============
SELECT 'SNAP_CUSTOMERS' AS t, COUNT(*) AS n, HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) AS fp FROM RETAIL360.MARTS.SNAP_CUSTOMERS
UNION ALL SELECT 'SNAP_PRODUCTS', COUNT(*), HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) FROM RETAIL360.MARTS.SNAP_PRODUCTS
UNION ALL SELECT 'BACKUP_CUSTOMERS', COUNT(*), HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) FROM RETAIL360.INTERMEDIATE.SNAP_CUSTOMERS_BASELINE_BACKUP
UNION ALL SELECT 'BACKUP_PRODUCTS', COUNT(*), HASH_AGG(dbt_scd_id, dbt_valid_from, dbt_valid_to) FROM RETAIL360.INTERMEDIATE.SNAP_PRODUCTS_BASELINE_BACKUP;
