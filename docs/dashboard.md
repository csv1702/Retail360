# Retail360 dashboard (Streamlit in Snowflake)

Satisfies requirements 6.1-6.10 and deliverable 8.4. The optional Power BI view (6.11) is out of scope.
App object: `RETAIL360.MARTS.RETAIL360_DASHBOARD`, **container runtime** (`SYSTEM$ST_CONTAINER_RUNTIME_PY3_11`) on the system compute pool `SYSTEM_COMPUTE_POOL_CPU`, Streamlit 1.66.1, query warehouse `WH_RETAIL360` for the app's queries.

## Pages
| Page | Content |
|---|---|
| Customer 360 | Overview: customers by loyalty tier, top 10 by LTV. Lookup by id or name: LTV, completed orders, AOV, last purchase, days since, tier, order history (all statuses, newest first, capped at 500), drill-down into the items of one order |
| Sales and revenue | KPIs: net revenue, completed orders, AOV, cancellation rate, return rate, repeat purchase rate. Revenue trend by category and month, top 10 products by units and by revenue, monthly order volume by status |
| Inventory monitoring | LOW_STOCK and HIGH_DEMAND tables, "urgent" table (both flags), days of stock left, the as-of date |
| Promotion impact | Uplift % by promotion and category, average daily revenue during vs outside, item-level promoted revenue |

Every page shows the as-of date and the data range (read from the data), and a box saying which sidebar filters apply to it.
The sidebar (date range, category, loyalty tier, promotion) is drawn once in `streamlit_app.py`, so selections persist when you switch pages.

## Filters per page
| Page | Date | Category | Loyalty tier | Promotion |
|---|---|---|---|---|
| Customer 360 | order history only | no | search, tier chart, top customers | no |
| Sales and revenue | yes | yes | yes (current tier) | yes (items tagged with it) |
| Inventory monitoring | no (point in time) | yes | no | no |
| Promotion impact | only chooses which promotions are listed | yes | no | yes |

Defaults come from the data (min and max `order_date`), never hard-coded. With a category or promotion filter on the Sales page, KPIs
count whole orders that contain a matching item while charts count only matching items; the page says so.

## Notes shown in the app
Tier, city and category are current values; revenue is net (Completed only); inventory is point in time; uplift is computed over the whole data
range and the date filter only chooses which promotions are listed; the D7 seasonality caveat; item-level promotion numbers can differ from the date-based uplift.
Wording is in `streamlit_app/common/notes.py`.

## Data access
`streamlit_app/common/data_access.py` has one function per query, SQL aggregated in Snowflake, filter values bound as parameters, no `SELECT *`.
`common/cached.py` wraps them in `st.cache_data` (TTL 1 hour). The sidebar has a **Refresh data** button that clears the cache and shows when the page was loaded,
so the dashboard is not stale after a batch refresh.

Tables and columns used (MARTS only):
- `dim_customers`: customer_id, name, city, registration_date, loyalty_score, loyalty_tier, total_spend, order_count, aov, last_purchase_date, days_since_last_purchase, as_of_date
- `dim_products`: product_id, name, category, stock_quantity, reorder_level, units_sold_last_30d, est_days_of_stock_left, low_stock_flag, high_demand_flag, as_of_date
- `dim_promotions`: promotion_id, promotion_label, discount_pct, applicable_category, start_date, end_date, revenue_during/outside, units_during/outside, days_during/outside, avg_daily_revenue_during/outside, uplift_pct, uplift_pct_units
- `fct_orders`: order_id, customer_id, order_date, order_month, status, order_total, item_count, units, is_completed, is_cancelled, is_returned, is_repeat_order, net_revenue
- `fct_order_items`: order_item_id, order_id, product_id, customer_id, order_date, order_month, order_status, quantity, unit_price, line_total, promotion_id, category, discount_pct, is_promoted, net_line_revenue, net_quantity

## Security: owner's rights
The app runs with the rights of its **owner, ROLE_ENGINEER**, not the viewer's. ROLE_ENGINEER can read RAW, STAGING and INTERMEDIATE too, so Snowflake itself
does not stop the app from reading them. "MARTS only" is enforced by **code and a test**: every query names `RETAIL360.MARTS.*` tables, only SELECT is used,
and `streamlit_app/tests/run_queries.py` fails if any other schema, a `SELECT *`, or a write keyword appears in the app files, and checks that the tables actually read
are exactly the five above. ROLE_ANALYST was granted USAGE on the app only (`GRANT USAGE ON STREAMLIT RETAIL360.MARTS.RETAIL360_DASHBOARD TO ROLE ROLE_ANALYST`).

**A production setup would instead** create a dedicated role (for example ROLE_DASHBOARD) with SELECT on the MARTS tables and USAGE on the warehouse only, make that role the
app owner, and grant USAGE on the app to the viewer roles. Then Snowflake enforces "MARTS only" and a code mistake could not expose other schemas.

## Deploy and open
From `streamlit_app/` (connection name only, no account or user in any repo file):
`snow streamlit deploy --replace -c retail360` (no `--prune`)
The deploy ends with a cosmetic host-format error (see Known limits); check the result with `DESCRIBE STREAMLIT` and `ls` on the stage, which should show `runtime_name = SYSTEM$ST_CONTAINER_RUNTIME_PY3_11` and the 12 files listed above.
`snowflake.yml` lists the uploaded files explicitly (`streamlit_app.py`, `pyproject.toml`, `.streamlit/config.toml`, `app_pages/*.py`, `common/*.py`), so `tests/`, `output/` and `snowflake.yml` are not uploaded.
**Never deploy with `--prune` unless every file the runtime needs is in that list.** The container runtime installs from `pyproject.toml`; a first `--prune` deleted the Snowflake-created copy and the app failed with "pyproject.toml does not exist".
Viewers: `GRANT USAGE ON STREAMLIT RETAIL360.MARTS.RETAIL360_DASHBOARD TO ROLE ROLE_ANALYST` is enough. It also gave ROLE_ANALYST USAGE on the app's backing service and its viewer service role, and the compute pool is usable by PUBLIC, so no other grant is needed.
The two extra ROLE_ANALYST grants that appeared with it (USAGE on the app's backing service and its `STREAMLIT_VIEWER` service role, same timestamp) were not run by hand; that they are side effects of the app grant is an **unverified inference** from the timestamps.

### Open as ROLE_ENGINEER (owner)
Snowsight, Projects, Streamlit, `RETAIL360_DASHBOARD`.

### Open as ROLE_ANALYST
In Snowsight use **Switch Role** (bottom-left user menu) and choose ROLE_ANALYST, then Projects, Streamlit, `RETAIL360_DASHBOARD`. ROLE_ANALYST can see the app because it holds USAGE on it. Only the viewing role changes: the app's queries still run with the owner's rights (see Security above), so the analyst sees exactly what the owner's role can read, restricted only by what the code queries. Snowflake does not enforce "MARTS only" for the app; the code and test do. The analyst role itself stays read-only on MARTS and cannot read RAW, STAGING or INTERMEDIATE directly (verified in Phase 7-8).

### After every session: check the compute pool (runbook rule)
Stopping the app did **not** suspend the compute pool (measured 2026-12-13: `SYSTEM_COMPUTE_POOL_CPU` still ACTIVE, 1 service, never suspended since 2026-12-12, about 0.11 credit per hour). The 300 s auto-suspend does not fire while a service runs on the pool.
So after each session run `SHOW COMPUTE POOLS`, and if the pool is ACTIVE run `ALTER COMPUTE POOL SYSTEM_COMPUTE_POOL_CPU SUSPEND;` (as a role that may operate it, e.g. the project owner as ACCOUNTADMIN; auto-resume is on). Details and numbers: `docs/automation.md`.

### Stop and start the app (keep it stopped when not in use)
The app runs on a compute pool, which costs credits while it is active (auto-suspend is 300 s, but the pool can stay up while the app keeps running). In Snowsight, open the app and use the **Active** dropdown to stop it; use the same control to start it again. Keep it **stopped when not in use**. After a start or a restart the first load is slow (the pool starts and dependencies install). This control was described by the user and I did not test it; I did not find a CLI command for it. Check the real cost in Snowsight, Admin, Cost Management.

The CLI build folder `streamlit_app/output/` is git-ignored.
Pages are in `app_pages/` and registered with `st.navigation` (not the legacy `pages/` folder).

## Verify
`.venv/Scripts/python.exe streamlit_app/tests/run_queries.py` runs every query read-only through the `snow` connection config and compares with the known numbers
(net revenue 7,152,291.73; 6.50% cancelled, 4.00% returned; tiers 1194 / 588 / 218; 10 LOW_STOCK; 8 uplift values; 10,633 repeat customer-months; filtered cases). Result: 65/65 MATCH.

## Known limits
- The deploy command prints a "connection host was missing or not in the expected format" error after the upload and restart. The files and the app object are in place, so it is treated as cosmetic. The cause is not investigated.
- Container runtime: one shared app instance, so `st.cache_data` is shared between viewers (documented behaviour, not tested here). The compute pool auto-suspends after 300 s, so the first open after idle waits for it to start.
- Cost: the app runs on the shared system compute pool (CPU_X64_S) in addition to WH_RETAIL360 queries. The credit rate and the amount used are not known yet and must be checked in Snowsight, Admin, Cost Management.
- No External Access Integration and no PyPI packages: `pyproject.toml` lists only `streamlit[snowflake]`, and the charts use Streamlit's built-in `st.bar_chart` and `st.dataframe` (no altair or plotly imports).
- Tier, city and category are current values (history is in the snapshots, not shown). Uplift is over the whole data range.
- Order history is capped at 500 rows, customer search at 50 matches, top-N tables at 10.
- `pyproject.toml` is Snowflake's own default (`streamlit[snowflake]`, no pins), so the Streamlit version is whatever the runtime provides (1.66.1 when tested).
- Charts use Streamlit's built-in charts, so there is no custom styling or click-through between charts.
