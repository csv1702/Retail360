-- 03_raw_tables.sql
-- Requirements 4.3 (RAW holds the original CSV data, loaded as-is) and decision D12.
-- Every business column is VARCHAR, in the same order as the CSV header, plus two metadata columns.
-- No PRIMARY KEY / NOT NULL: duplicates and blanks must load as they are. Staging does the cleaning.
-- IF NOT EXISTS only: these tables hold data, so never CREATE OR REPLACE. A later column change needs ALTER TABLE.
-- Run as ROLE_ENGINEER.

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_RETAIL360;
USE DATABASE RETAIL360;
USE SCHEMA RAW;

CREATE TABLE IF NOT EXISTS RAW.CUSTOMERS (
  customer_id VARCHAR, name VARCHAR, email VARCHAR, city VARCHAR,
  registration_date VARCHAR, loyalty_score VARCHAR,
  _source_file VARCHAR, _loaded_at TIMESTAMP_LTZ);

CREATE TABLE IF NOT EXISTS RAW.PRODUCTS (
  product_id VARCHAR, name VARCHAR, category VARCHAR, price VARCHAR,
  stock_quantity VARCHAR, reorder_level VARCHAR,
  _source_file VARCHAR, _loaded_at TIMESTAMP_LTZ);

CREATE TABLE IF NOT EXISTS RAW.ORDERS (
  order_id VARCHAR, customer_id VARCHAR, order_date VARCHAR, status VARCHAR, order_total VARCHAR,
  _source_file VARCHAR, _loaded_at TIMESTAMP_LTZ);

CREATE TABLE IF NOT EXISTS RAW.ORDER_ITEMS (
  order_item_id VARCHAR, order_id VARCHAR, product_id VARCHAR, quantity VARCHAR,
  unit_price VARCHAR, promotion_id VARCHAR,
  _source_file VARCHAR, _loaded_at TIMESTAMP_LTZ);

CREATE TABLE IF NOT EXISTS RAW.PROMOTIONS (
  promotion_id VARCHAR, discount_pct VARCHAR, applicable_category VARCHAR,
  start_date VARCHAR, end_date VARCHAR,
  _source_file VARCHAR, _loaded_at TIMESTAMP_LTZ);

SHOW TABLES IN SCHEMA RETAIL360.RAW;
