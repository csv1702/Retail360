> Source of truth: the capstone assignment. If anything in the project conflicts with this file, this file wins.

# Retail360 Data Engineering Project - Instructions

## 1. Define the Domain and Scope

- Focus on Retail Analytics: Customers, Orders, Products, Promotions, and Revenue.
- Identify the business objectives and the metrics behind them:
  - Customer 360 view: lifetime value (LTV), last purchase, loyalty tier
  - Sales performance: top-selling products, revenue trends by category and month
  - Order health: cancellation rate, return rate, average order value (AOV), repeat purchase rate
  - Inventory alerts: low-stock and high-demand products
  - Promotion impact: revenue and units sold during vs outside a promotion window

## 2. Design the Data Model

- Identify the entities and relationships:
  1. Customers - customer ID, name, email, city, registration date, loyalty score
  2. Products - product ID, name, category, price, stock quantity, reorder level
  3. Orders - order ID, customer ID, order date, status (Completed / Cancelled / Returned), order total
  4. Order Items - order item ID, order ID, product ID, quantity, unit price, promotion ID (optional)
  5. Promotions - promotion ID, discount %, applicable category, start date, end date
- Create an entity-relationship diagram (ERD) to visualize relationships and dependencies.
- Define primary and foreign keys for joins and analytics.

## 3. Generate or Collect Data

- Source the datasets yourself for: Customers, Products, Orders, Order Items, Promotions. You can collect them from public sources, generate synthetic datasets, or combine both
- Save the data as CSV files and place them in cloud storage or a Snowflake stage
- Keep the method repeatable (a script or a documented process), so a second batch can be produced later for the refresh simulation
- Review the files and profile them before loading (row counts, nulls, duplicates, value ranges)
- Make sure the data reflects realistic distributions:
  - Spend per customer should be skewed (a small share of customers drives most of the revenue)
  - Monthly seasonality in order volume (e.g. festive-season peak)
  - About 5-8% cancelled orders and 3-5% returned orders
  - A few products below their reorder level, and a few with unusually high sales
  - Promotion windows that visibly lift sales for the applicable category

## 4. Set Up Data Warehouse

- Use Snowflake Snowsight and SnowSQL (a Snowflake trial account is sufficient)
- Create a database (RETAIL360) with schemas:
  - RAW - original CSV data, loaded as-is
  - STAGING - cleaned and standardized tables
  - INTERMEDIATE - derived metrics and business logic
  - MARTS - final dimension and fact tables for analytics
- Name Snowflake objects consistently: ROLE_ for roles, WH_ for warehouses, FF_ for file formats, STG_ for stages, SP_ for stored procedures, TSK_ for tasks, and AUDIT_LOG for the audit table
- Create the file formats and an external or internal stage, and load the datasets into RAW tables using COPY INTO
- Write a stored procedure (Snowflake Scripting) that loads new files from the stage into the RAW tables, handles errors, and records each run in an audit table (table name, file name, rows loaded, rows rejected, status, load time)
- Set up a dedicated virtual warehouse (X-Small, auto-suspend enabled) and at least two roles, for example one for engineering (read/write) and one for analysts (read-only on MARTS)
- Run a Time Travel query and a zero-copy clone on one table, and note how you would use them in this project

## 5. Implement ELT Transformations Using dbt

- Build the dbt project and use the dbt_utils package for common tests and helper macros
- Organise the project into folders for each layer (staging, intermediate, marts, snapshots), with sources.yml pointing to the RAW tables
- Name dbt models with layer prefixes: stg_ for staging, int_ for intermediate, dim_ and fct_ for marts, and snap_ for snapshots
- Staging Layer:
  - Clean and standardize customers, products, orders, order items, and promotions (data types, casing, null handling, duplicate removal, status values)
- Intermediate Layer:
  - int_customer_ltv: total spend, order count, AOV, last purchase date, days since last purchase, loyalty tier (e.g. Bronze / Silver / Gold)
  - int_order_metrics: per customer and per month - total, cancelled and returned orders, cancellation rate, return rate, repeat purchase flag
  - int_product_stock_status: units sold in the last 30 days, estimated days of stock left, LOW_STOCK and HIGH_DEMAND flags
  - int_promotion_performance: revenue and units during vs outside the promotion window, uplift %
- Marts Layer:
  - dim_customers
  - dim_products
  - dim_promotions
  - fct_orders
  - fct_order_items
- Snapshots - track slowly changing dimensions:
  - Customers - city, email, loyalty score changes
  - Products - price and category changes
- Tests and documentation: add dbt tests (unique, not_null, relationships, accepted_values) on key columns and at least two custom business-rule tests; document models and columns, and generate the dbt docs

## 6. Analytics and Visualization

- Build the dashboard as a Streamlit app inside Snowflake (Snowsight - Projects - Streamlit), reading from the MARTS schema. Streamlit in Snowflake is available in trial accounts
- Dashboard pages:
  - Customer 360: LTV, last purchase, loyalty tier, order history
  - Sales and revenue: top products, revenue trend by category and month, AOV
  - Inventory monitoring: low-stock and high-demand alerts
  - Promotion impact: uplift by promotion and category
- Include interactive filters: date range, product category, loyalty tier, promotion
- Optional: connect Power BI to the MARTS schema for a second view of the same KPIs

## 7. Automation

- Schedule the data refresh in Snowflake using Tasks (for example a daily task that calls the load stored procedure to bring newly arrived files into RAW)
- After each load, run dbt build from the command line (models, tests and snapshots together) and review the test results and any failed tests before publishing the marts
- Simulate an update: load a second batch containing new orders and order items, plus a few price and loyalty-score changes, refresh the pipeline, and show that the snapshots captured the changes
- Monitor the pipeline: check task history and query history, and note the warehouse credits used

## 8. Project Deliverables

1. Datasets - Customers, Products, Orders, Order Items, Promotions, with the script or method used to generate them
2. Snowflake Scripts - roles and grants, warehouse, database, schemas, file formats, stages, tables, stored procedures, audit table, and tasks
3. dbt Project - staging, intermediate, marts, snapshots, tests, sources and packages
4. Dashboards - Streamlit in Snowflake app showing the key KPIs with interactive filters
5. Documentation - ERD, project structure, data dictionary, README
