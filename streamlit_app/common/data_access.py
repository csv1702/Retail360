"""Data-access layer for the Retail360 dashboard.

One function per query. Every function:
  * takes the session as its first argument (a Snowpark session inside Snowflake, or a
    snowflake-connector connection when run from tests/run_queries.py),
  * reads ONLY the five RETAIL360.MARTS tables below, with SELECT only,
  * aggregates in SQL and returns a small pandas DataFrame with lower-case column names,
  * binds every filter value as a parameter (identifiers and ORDER BY columns are fixed in code).

No Streamlit import here, so the queries can be tested without the UI.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import pandas as pd

SCHEMA = "RETAIL360.MARTS"
T_CUSTOMERS = f"{SCHEMA}.DIM_CUSTOMERS"
T_PRODUCTS = f"{SCHEMA}.DIM_PRODUCTS"
T_PROMOTIONS = f"{SCHEMA}.DIM_PROMOTIONS"
T_ORDERS = f"{SCHEMA}.FCT_ORDERS"
T_ITEMS = f"{SCHEMA}.FCT_ORDER_ITEMS"
ALLOWED_TABLES = {T_CUSTOMERS, T_PRODUCTS, T_PROMOTIONS, T_ORDERS, T_ITEMS}

ORDER_HISTORY_CAP = 500
CUSTOMER_SEARCH_CAP = 50
TOP_N = 10

# When a list, run() appends every SQL text (used by the tests to check the tables read).
SQL_LOG: list | None = None


@dataclass(frozen=True)
class Filters:
    """Sidebar selection. None for categories/tiers/promotion_id means 'no restriction'."""

    date_from: str  # ISO date
    date_to: str  # ISO date
    categories: tuple | None = None
    tiers: tuple | None = None
    promotion_id: int | None = None


def run(session, sql: str, params=None) -> pd.DataFrame:
    params = list(params or [])
    if SQL_LOG is not None:
        SQL_LOG.append(sql)
    if hasattr(session, "sql"):  # Snowpark session (inside Snowflake)
        frame = session.sql(sql, params=params).to_pandas() if params else session.sql(sql).to_pandas()
    else:  # snowflake-connector connection (local tests, paramstyle must be qmark)
        cur = session.cursor()
        try:
            cur.execute(sql, params) if params else cur.execute(sql)
            frame = cur.fetch_pandas_all()
        finally:
            cur.close()
    frame.columns = [str(c).lower() for c in frame.columns]
    for col in frame.columns:  # Snowpark can return NUMBER(x, 2) as Decimal objects; charts need floats
        if frame[col].dtype == object and frame[col].map(lambda v: isinstance(v, Decimal)).any():
            frame[col] = frame[col].astype(float)
    return frame


def _marks(n: int) -> str:
    return ", ".join(["?"] * n)


def _tier_clause(customer_col: str, tiers, params: list) -> str:
    if not tiers:
        return ""
    params.extend(tiers)
    return (
        f" AND {customer_col} IN (SELECT customer_id FROM {T_CUSTOMERS} "
        f"WHERE loyalty_tier IN ({_marks(len(tiers))}))"
    )


def _order_where(f: Filters, a: str = "o"):
    """WHERE text for fct_orders. Category and promotion filters keep orders that contain
    at least one matching item (EXISTS on fct_order_items)."""
    params: list = [f.date_from, f.date_to]
    sql = f"{a}.order_date BETWEEN TO_DATE(?) AND TO_DATE(?)"
    sql += _tier_clause(f"{a}.customer_id", f.tiers, params)
    if f.categories or f.promotion_id is not None:
        conds = [f"i.order_id = {a}.order_id"]
        if f.categories:
            conds.append(f"i.category IN ({_marks(len(f.categories))})")
            params.extend(f.categories)
        if f.promotion_id is not None:
            conds.append("i.promotion_id = ?")
            params.append(f.promotion_id)
        sql += f" AND EXISTS (SELECT 1 FROM {T_ITEMS} i WHERE {' AND '.join(conds)})"
    return sql, params


def _item_where(f: Filters, a: str = "i"):
    """WHERE text for fct_order_items (item-level)."""
    params: list = [f.date_from, f.date_to]
    sql = f"{a}.order_date BETWEEN TO_DATE(?) AND TO_DATE(?)"
    if f.categories:
        sql += f" AND {a}.category IN ({_marks(len(f.categories))})"
        params.extend(f.categories)
    if f.promotion_id is not None:
        sql += f" AND {a}.promotion_id = ?"
        params.append(f.promotion_id)
    sql += _tier_clause(f"{a}.customer_id", f.tiers, params)
    return sql, params


def _promo_where(f: Filters, a: str = "p"):
    """WHERE text for dim_promotions: windows that overlap the date range, plus category and promotion."""
    params: list = [f.date_to, f.date_from]
    sql = f"{a}.start_date <= TO_DATE(?) AND {a}.end_date >= TO_DATE(?)"
    if f.categories:
        sql += f" AND {a}.applicable_category IN ({_marks(len(f.categories))})"
        params.extend(f.categories)
    if f.promotion_id is not None:
        sql += f" AND {a}.promotion_id = ?"
        params.append(f.promotion_id)
    return sql, params


# ---------------------------------------------------------------- filter options
def get_data_bounds(session) -> pd.DataFrame:
    return run(
        session,
        f"SELECT (SELECT MIN(order_date) FROM {T_ORDERS}) AS min_order_date, "
        f"(SELECT MAX(order_date) FROM {T_ORDERS}) AS max_order_date, "
        f"(SELECT MAX(as_of_date) FROM {T_CUSTOMERS}) AS as_of_date",
    )


def get_categories(session) -> pd.DataFrame:
    return run(session, f"SELECT DISTINCT category FROM {T_PRODUCTS} ORDER BY category")


def get_tiers(session) -> pd.DataFrame:
    return run(session, f"SELECT DISTINCT loyalty_tier FROM {T_CUSTOMERS}")


def get_promotions(session) -> pd.DataFrame:
    return run(
        session,
        "SELECT promotion_id, promotion_label, applicable_category, discount_pct, start_date, end_date "
        f"FROM {T_PROMOTIONS} ORDER BY start_date, promotion_id",
    )


# ---------------------------------------------------------------- Customer 360
def search_customers(session, term: str, tiers=None) -> pd.DataFrame:
    term = term.strip().replace("%", "").replace("_", "")
    params: list = [term, f"%{term.lower()}%"]
    tier_sql = ""
    if tiers:
        tier_sql = f" AND loyalty_tier IN ({_marks(len(tiers))})"
        params.extend(tiers)
    return run(
        session,
        "SELECT customer_id, name, city, loyalty_tier, total_spend "
        f"FROM {T_CUSTOMERS} WHERE (TO_VARCHAR(customer_id) = ? OR LOWER(name) LIKE ?){tier_sql} "
        f"ORDER BY total_spend DESC, customer_id LIMIT {CUSTOMER_SEARCH_CAP}",
        params,
    )


def get_top_customers(session, tiers=None, n: int = TOP_N) -> pd.DataFrame:
    params: list = []
    tier_sql = ""
    if tiers:
        tier_sql = f"WHERE loyalty_tier IN ({_marks(len(tiers))}) "
        params.extend(tiers)
    return run(
        session,
        "SELECT customer_id, name, city, loyalty_tier, order_count, total_spend "
        f"FROM {T_CUSTOMERS} {tier_sql}ORDER BY total_spend DESC, customer_id LIMIT {int(n)}",
        params,
    )


def get_customer_profile(session, customer_id: int) -> pd.DataFrame:
    return run(
        session,
        "SELECT customer_id, name, city, registration_date, loyalty_score, loyalty_tier, total_spend, "
        "order_count, aov, last_purchase_date, days_since_last_purchase, as_of_date "
        f"FROM {T_CUSTOMERS} WHERE customer_id = ?",
        [int(customer_id)],
    )


def get_customer_orders(session, customer_id: int, date_from: str, date_to: str) -> pd.DataFrame:
    """Newest first. Fetches one row more than the cap so the page can say the list is cut."""
    return run(
        session,
        "SELECT order_id, order_date, status, order_total, item_count, units, net_revenue, is_repeat_order "
        f"FROM {T_ORDERS} WHERE customer_id = ? AND order_date BETWEEN TO_DATE(?) AND TO_DATE(?) "
        f"ORDER BY order_date DESC, order_id DESC LIMIT {ORDER_HISTORY_CAP + 1}",
        [int(customer_id), date_from, date_to],
    )


def get_order_items(session, order_id: int) -> pd.DataFrame:
    return run(
        session,
        "SELECT i.order_item_id, i.product_id, p.name AS product_name, i.category, i.quantity, "
        "i.unit_price, i.line_total, i.promotion_id, i.discount_pct "
        f"FROM {T_ITEMS} i JOIN {T_PRODUCTS} p ON p.product_id = i.product_id "
        "WHERE i.order_id = ? ORDER BY i.order_item_id",
        [int(order_id)],
    )


def get_tier_distribution(session, tiers=None) -> pd.DataFrame:
    params: list = []
    tier_sql = ""
    if tiers:
        tier_sql = f"WHERE loyalty_tier IN ({_marks(len(tiers))}) "
        params.extend(tiers)
    return run(
        session,
        "SELECT loyalty_tier, COUNT(*) AS customers, SUM(total_spend) AS total_spend "
        f"FROM {T_CUSTOMERS} {tier_sql}GROUP BY loyalty_tier",
        params,
    )


# ---------------------------------------------------------------- Sales and revenue
def get_sales_kpis(session, f: Filters) -> pd.DataFrame:
    where, params = _order_where(f)
    return run(
        session,
        "SELECT COUNT(*) AS total_orders, COUNT_IF(o.is_completed) AS completed_orders, "
        "COUNT_IF(o.is_cancelled) AS cancelled_orders, COUNT_IF(o.is_returned) AS returned_orders, "
        "SUM(o.net_revenue) AS net_revenue, "
        "SUM(o.net_revenue) / NULLIF(COUNT_IF(o.is_completed), 0) AS aov, "
        "COUNT_IF(o.is_cancelled) / NULLIF(COUNT(*), 0) AS cancellation_rate, "
        "COUNT_IF(o.is_returned) / NULLIF(COUNT(*), 0) AS return_rate, "
        "COUNT(DISTINCT IFF(o.is_repeat_order, TO_VARCHAR(o.customer_id) || '|' || TO_VARCHAR(o.order_month), NULL)) "
        "AS repeat_customer_months "
        f"FROM {T_ORDERS} o WHERE {where}",
        params,
    )


def get_overall_repeat_rate(session, tiers=None) -> pd.DataFrame:
    params: list = []
    tier_sql = ""
    if tiers:
        tier_sql = f"WHERE loyalty_tier IN ({_marks(len(tiers))})"
        params.extend(tiers)
    return run(
        session,
        "SELECT COUNT_IF(order_count >= 1) AS customers_with_order, COUNT_IF(order_count >= 2) AS repeat_customers, "
        "COUNT_IF(order_count >= 2) / NULLIF(COUNT_IF(order_count >= 1), 0) AS repeat_rate "
        f"FROM {T_CUSTOMERS} {tier_sql}",
        params,
    )


def get_revenue_by_category_month(session, f: Filters) -> pd.DataFrame:
    where, params = _item_where(f)
    return run(
        session,
        "SELECT i.order_month, i.category, SUM(i.net_line_revenue) AS net_revenue "
        f"FROM {T_ITEMS} i WHERE {where} GROUP BY i.order_month, i.category ORDER BY i.order_month, i.category",
        params,
    )


def get_top_products(session, f: Filters, by: str = "units", n: int = TOP_N) -> pd.DataFrame:
    order_col = {"units": "units_sold", "revenue": "net_revenue"}[by]  # whitelist, never user text
    where, params = _item_where(f)
    return run(
        session,
        "SELECT p.product_id, p.name, p.category, SUM(i.net_quantity) AS units_sold, "
        "SUM(i.net_line_revenue) AS net_revenue "
        f"FROM {T_ITEMS} i JOIN {T_PRODUCTS} p ON p.product_id = i.product_id WHERE {where} "
        f"GROUP BY p.product_id, p.name, p.category ORDER BY {order_col} DESC, p.product_id LIMIT {int(n)}",
        params,
    )


def get_monthly_order_volume(session, f: Filters) -> pd.DataFrame:
    where, params = _order_where(f)
    return run(
        session,
        "SELECT o.order_month, COUNT_IF(o.is_completed) AS completed, COUNT_IF(o.is_cancelled) AS cancelled, "
        "COUNT_IF(o.is_returned) AS returned, COUNT_IF(o.is_repeat_order) AS repeat_orders "
        f"FROM {T_ORDERS} o WHERE {where} GROUP BY o.order_month ORDER BY o.order_month",
        params,
    )


# ---------------------------------------------------------------- Inventory monitoring
def get_inventory_alerts(session, categories=None) -> pd.DataFrame:
    """Products that are LOW_STOCK and/or HIGH_DEMAND (point in time, as of dim_products.as_of_date)."""
    params: list = []
    cat_sql = ""
    if categories:
        cat_sql = f" AND category IN ({_marks(len(categories))})"
        params.extend(categories)
    return run(
        session,
        "SELECT product_id, name, category, stock_quantity, reorder_level, units_sold_last_30d, "
        "est_days_of_stock_left, low_stock_flag, high_demand_flag, as_of_date "
        f"FROM {T_PRODUCTS} WHERE (low_stock_flag OR high_demand_flag){cat_sql} "
        "ORDER BY (low_stock_flag AND high_demand_flag) DESC, est_days_of_stock_left, product_id",
        params,
    )


# ---------------------------------------------------------------- Promotion impact
def get_promotion_uplift(session, f: Filters) -> pd.DataFrame:
    where, params = _promo_where(f)
    return run(
        session,
        "SELECT p.promotion_id, p.promotion_label, p.applicable_category, p.discount_pct, p.start_date, p.end_date, "
        "p.revenue_during, p.units_during, p.revenue_outside, p.units_outside, p.days_during, p.days_outside, "
        "p.avg_daily_revenue_during, p.avg_daily_revenue_outside, p.uplift_pct, p.uplift_pct_units "
        f"FROM {T_PROMOTIONS} p WHERE {where} ORDER BY p.start_date, p.promotion_id",
        params,
    )


def get_promoted_item_revenue(session, f: Filters) -> pd.DataFrame:
    """Item-level numbers from the promotion_id tag on order items (can differ from the date-based uplift)."""
    where, params = _promo_where(f)
    return run(
        session,
        "SELECT i.promotion_id, SUM(i.net_line_revenue) AS item_revenue, SUM(i.net_quantity) AS item_units, "
        "COUNT(DISTINCT IFF(i.order_status = 'Completed', i.order_id, NULL)) AS completed_orders "
        f"FROM {T_ITEMS} i JOIN {T_PROMOTIONS} p ON p.promotion_id = i.promotion_id "
        f"WHERE i.is_promoted AND {where} GROUP BY i.promotion_id ORDER BY i.promotion_id",
        params,
    )


# Names the cached dispatcher is allowed to call.
QUERY_FUNCTIONS = (
    "get_data_bounds", "get_categories", "get_tiers", "get_promotions",
    "search_customers", "get_top_customers", "get_customer_profile", "get_customer_orders",
    "get_order_items", "get_tier_distribution",
    "get_sales_kpis", "get_overall_repeat_rate", "get_revenue_by_category_month",
    "get_top_products", "get_monthly_order_volume",
    "get_inventory_alerts",
    "get_promotion_uplift", "get_promoted_item_revenue",
)
