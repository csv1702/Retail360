"""Run every data-access query against MARTS and compare with the known numbers.

Usage (from the repo root, with the .venv):
    .venv/Scripts/python.exe streamlit_app/tests/run_queries.py

The connection is taken by NAME from the Snowflake CLI config (connection "retail360").
No credential, account or user is in this file. Read-only SELECTs only.
Not deployed to Snowflake (it is not in the artifacts list of snowflake.yml).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import snowflake.connector

snowflake.connector.paramstyle = "qmark"  # must be set before connect()

APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))
from common import data_access as da  # noqa: E402

CONNECTION_NAME = "retail360"
results: list[tuple[str, str, str, str]] = []


def check(name, got, expected, tol=0.0):
    try:
        ok = abs(float(got) - float(expected)) <= tol
    except (TypeError, ValueError):
        ok = str(got) == str(expected)
    results.append((name, str(got), str(expected), "MATCH" if ok else "DIFF"))
    return ok


def static_checks():
    """No schema other than MARTS, no SELECT *, no write statements, no account/user text in app files."""
    problems = []
    for path in sorted(APP_DIR.rglob("*.py")):
        if "output" in path.parts or path.name == "run_queries.py":
            continue
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(r"RETAIL360\.(\w+)\.(\w+)", text):
            if m.group(1) != "MARTS":
                problems.append(f"{path.name}: non-MARTS reference {m.group(0)}")
        for m in re.finditer(r"\b(RAW|STAGING|INTERMEDIATE|PUBLIC)\s*\.\s*\w+", text):
            problems.append(f"{path.name}: schema text {m.group(0)}")
        if re.search(r"select\s+\*", text, re.I):
            problems.append(f"{path.name}: SELECT *")
        if re.search(r"\b(insert|update|delete|merge|drop|alter|create|truncate|grant)\s+(into|from|table|or|on|\w+)", text, re.I) and path.name == "data_access.py":
            problems.append(f"{path.name}: write keyword in data_access")
        if re.search(r"snowflakecomputing|\.p8|password\s*=|[A-Za-z]:\\\\Users", text, re.I):
            problems.append(f"{path.name}: account/credential/path text")
    return problems


def main() -> int:
    problems = static_checks()
    print("STATIC CHECKS:", "PASS" if not problems else "FAIL")
    for p in problems:
        print("  -", p)

    conn = snowflake.connector.connect(connection_name=CONNECTION_NAME)
    da.SQL_LOG = []
    try:
        s = conn
        bounds = da.get_data_bounds(s).iloc[0]
        d0, d1 = str(bounds["min_order_date"]), str(bounds["max_order_date"])
        check("data start (min order_date)", d0, "2024-01-01")
        check("data end = as_of_date", str(bounds["as_of_date"]), "2025-12-31")
        check("max order_date", d1, "2025-12-31")
        full = da.Filters(d0, d1)

        k = da.get_sales_kpis(s, full).iloc[0]
        check("total net revenue (fct_orders)", f"{float(k['net_revenue']):.2f}", "7152291.73")
        check("total orders", int(k["total_orders"]), 25000)
        check("cancelled orders", int(k["cancelled_orders"]), 1625)
        check("returned orders", int(k["returned_orders"]), 1000)
        check("cancellation rate", round(float(k["cancellation_rate"]) * 100, 2), 6.50, 0.005)
        check("return rate", round(float(k["return_rate"]) * 100, 2), 4.00, 0.005)
        check("completed orders", int(k["completed_orders"]), 22375)
        check("repeat customer-months", int(k["repeat_customer_months"]), 10633)

        rev = da.get_revenue_by_category_month(s, full)
        check("net revenue (fct_order_items by category x month)", f"{float(rev['net_revenue'].sum()):.2f}", "7152291.73")
        check("categories in trend", rev["category"].nunique(), 6)
        check("months in trend", rev["order_month"].nunique(), 24)

        vol = da.get_monthly_order_volume(s, full)
        check("monthly volume total orders", int(vol[["completed", "cancelled", "returned"]].sum().sum()), 25000)
        check("monthly repeat orders summed", int(vol["repeat_orders"].sum()),
              int(da.run(s, f"SELECT COUNT_IF(is_repeat_order) AS n FROM {da.T_ORDERS}").iloc[0]["n"]))

        tiers = da.get_tier_distribution(s).set_index("loyalty_tier")["customers"].to_dict()
        check("tier Bronze", int(tiers.get("Bronze", -1)), 1194)
        check("tier Silver", int(tiers.get("Silver", -1)), 588)
        check("tier Gold", int(tiers.get("Gold", -1)), 218)
        ts = da.get_tier_distribution(s)["total_spend"].sum()
        check("net revenue (dim_customers.total_spend)", f"{float(ts):.2f}", "7152291.73")

        rr = da.get_overall_repeat_rate(s).iloc[0]
        check("customers with 1+ orders", int(rr["customers_with_order"]), 1711)
        check("customers with 2+ orders", int(rr["repeat_customers"]), 1466)
        check("overall repeat rate %", round(float(rr["repeat_rate"]) * 100, 1), 85.7, 0.05)

        top = da.get_top_customers(s)
        check("top customer id", int(top.iloc[0]["customer_id"]), 1297)
        check("top customer LTV", f"{float(top.iloc[0]['total_spend']):.2f}", "134546.18")
        check("top customers rows", len(top), 10)

        inv = da.get_inventory_alerts(s)
        check("LOW_STOCK products", int(inv["low_stock_flag"].sum()), 10)
        check("HIGH_DEMAND products", int(inv["high_demand_flag"].sum()), 10)
        check("inventory as_of_date", str(inv.iloc[0]["as_of_date"]), "2025-12-31")
        both = inv[inv["low_stock_flag"] & inv["high_demand_flag"]]
        print(f"INFO products both LOW_STOCK and HIGH_DEMAND: {sorted(both['product_id'].astype(int).tolist())}")
        check("urgent rows sort first", bool(inv.head(len(both))["low_stock_flag"].all() and inv.head(len(both))["high_demand_flag"].all()), True)

        promos = da.get_promotion_uplift(s, full).sort_values("promotion_id")
        check("promotions listed", len(promos), 8)
        expected = [56.1, 51.1, 53.6, 139.2, 41.4, 42.3, 124.1, 54.9]
        for pid, exp in zip(promos["promotion_id"], expected):
            got = float(promos.set_index("promotion_id").loc[pid, "uplift_pct"])
            check(f"uplift promotion {int(pid)}", round(got, 1), exp, 0.05)
        check("uplift matches dim_promotions (direct query)",
              round(float(promos["uplift_pct"].sum()), 4),
              round(float(da.run(s, f"SELECT SUM(uplift_pct) AS x FROM {da.T_PROMOTIONS}").iloc[0]["x"]), 4), 0.001)

        pir = da.get_promoted_item_revenue(s, full)
        check("promoted item revenue rows", len(pir), 8)
        check("promoted item revenue total",
              f"{float(pir['item_revenue'].sum()):.2f}",
              f"{float(da.run(s, f'SELECT SUM(net_line_revenue) AS x FROM {da.T_ITEMS} WHERE is_promoted').iloc[0]['x']):.2f}")

        # ---- filtered cases against hand queries
        cat = da.get_categories(s)["category"].tolist()
        check("categories", len(cat), 6)
        c0 = cat[0]
        fc = da.Filters(d0, d1, categories=(c0,))
        got = da.get_revenue_by_category_month(s, fc)["net_revenue"].sum()
        exp = da.run(s, f"SELECT SUM(net_line_revenue) AS x FROM {da.T_ITEMS} WHERE category = ?", [c0]).iloc[0]["x"]
        check(f"category filter '{c0}' revenue", f"{float(got):.2f}", f"{float(exp):.2f}")

        ft = da.Filters(d0, d1, tiers=("Gold",))
        got = da.get_revenue_by_category_month(s, ft)["net_revenue"].sum()
        exp = da.run(s, f"SELECT SUM(total_spend) AS x FROM {da.T_CUSTOMERS} WHERE loyalty_tier = 'Gold'").iloc[0]["x"]
        check("tier filter Gold revenue (items vs dim_customers)", f"{float(got):.2f}", f"{float(exp):.2f}")
        gk = da.get_sales_kpis(s, ft).iloc[0]
        check("tier filter Gold net revenue (orders)", f"{float(gk['net_revenue']):.2f}", f"{float(exp):.2f}")

        fd = da.Filters("2025-01-01", "2025-03-31")
        got = da.get_sales_kpis(s, fd).iloc[0]
        exp = da.run(s, f"SELECT SUM(net_revenue) AS x, COUNT(*) AS n FROM {da.T_ORDERS} WHERE order_date BETWEEN '2025-01-01' AND '2025-03-31'").iloc[0]
        check("date filter Q1 2025 net revenue", f"{float(got['net_revenue']):.2f}", f"{float(exp['x']):.2f}")
        check("date filter Q1 2025 order count", int(got["total_orders"]), int(exp["n"]))
        check("date filter lists fewer promotions than all", len(da.get_promotion_uplift(s, fd)) < 8, True)

        fp = da.Filters(d0, d1, promotion_id=1)
        got = da.get_revenue_by_category_month(s, fp)["net_revenue"].sum()
        exp = da.run(s, f"SELECT SUM(net_line_revenue) AS x FROM {da.T_ITEMS} WHERE promotion_id = 1").iloc[0]["x"]
        check("promotion filter 1 item revenue", f"{float(got):.2f}", f"{float(exp):.2f}")
        check("promotion filter 1 lists one promotion", len(da.get_promotion_uplift(s, fp)), 1)

        # ---- the top-N queries
        tu = da.get_top_products(s, full, "units")
        tr = da.get_top_products(s, full, "revenue")
        check("top products by units rows", len(tu), 10)
        check("top by units sorted desc", bool(tu["units_sold"].is_monotonic_decreasing), True)
        check("top by revenue sorted desc", bool(tr["net_revenue"].is_monotonic_decreasing), True)
        hot = da.run(s, f"SELECT product_id FROM {da.T_PRODUCTS} WHERE high_demand_flag").iloc[:, 0].astype(int).tolist()
        check("hot product 122 within top 10 by units", 122 in tu["product_id"].astype(int).tolist(), True)

        # ---- Customer 360
        cust = da.search_customers(s, "1297")
        check("search by id finds 1297", int(cust.iloc[0]["customer_id"]), 1297)
        name = da.get_customer_profile(s, 1297).iloc[0]["name"]
        by_name = da.search_customers(s, str(name)[:6])
        check("search by name finds 1297", 1297 in by_name["customer_id"].astype(int).tolist(), True)
        check("search cap", len(da.search_customers(s, "an")) <= da.CUSTOMER_SEARCH_CAP, True)
        prof = da.get_customer_profile(s, 1297).iloc[0]
        check("profile 1297 LTV", f"{float(prof['total_spend']):.2f}", "134546.18")
        check("profile 1297 tier", prof["loyalty_tier"], "Gold")
        orders = da.get_customer_orders(s, 1297, d0, d1)
        direct = da.run(s, f"SELECT COUNT(*) AS n, SUM(net_revenue) AS r FROM {da.T_ORDERS} WHERE customer_id = 1297").iloc[0]
        check("orders of 1297 (rows, capped)", len(orders), min(int(direct["n"]), da.ORDER_HISTORY_CAP + 1))
        if int(direct["n"]) <= da.ORDER_HISTORY_CAP:
            check("orders of 1297 net revenue = LTV", f"{float(orders['net_revenue'].sum()):.2f}", f"{float(prof['total_spend']):.2f}")
        items = da.get_order_items(s, int(orders.iloc[0]["order_id"]))
        check("order drill-down lines = item_count", len(items), int(orders.iloc[0]["item_count"]))
        check("order drill-down sum = order_total", f"{float(items['line_total'].sum()):.2f}", f"{float(orders.iloc[0]['order_total']):.2f}")

        # ---- tables actually read
        text = " ".join(da.SQL_LOG)
        read = set(re.findall(r"RETAIL360\.\w+\.\w+", text))
        check("tables read are only MARTS marts", sorted(read), sorted(da.ALLOWED_TABLES))
    finally:
        conn.close()

    width = max(len(r[0]) for r in results)
    print()
    print(f"{'CHECK'.ljust(width)}  {'GOT'.ljust(22)} {'KNOWN'.ljust(22)} RESULT")
    for name, got, exp, res in results:
        print(f"{name.ljust(width)}  {got[:22].ljust(22)} {exp[:22].ljust(22)} {res}")
    bad = [r for r in results if r[3] != "MATCH"]
    print(f"\n{len(results) - len(bad)}/{len(results)} MATCH; {len(bad)} DIFF; static checks {'PASS' if not problems else 'FAIL'}")
    return 1 if bad or problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
