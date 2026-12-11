"""Profile a generated batch and check it against the assignment targets.

Usage:
    .venv\\Scripts\\python.exe data_generation\\profile_data.py --batch 1
    .venv\\Scripts\\python.exe data_generation\\profile_data.py --batch 2

Prints the report, writes docs/data_profile_batch<N>.md and exits with code 1 if any check fails.
"""
import argparse
import json
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

import config as C
from generate_data import HEADERS, KEYCOL, FILES, tier

T = C.TARGETS
CANON_STATUS = {"Completed", "Cancelled", "Returned"}


class Report:
    def __init__(self):
        self.lines, self.checks = [], []

    def add(self, text=""):
        self.lines.append(text)

    def table(self, header, rows):
        self.add("| " + " | ".join(header) + " |")
        self.add("|" + "---|" * len(header))
        for r in rows:
            self.add("| " + " | ".join(str(x) for x in r) + " |")
        self.add()

    def check(self, name, actual, target, ok):
        self.checks.append((name, actual, target, bool(ok)))


# ------------------------------------------------------------------ loading and cleaning
def load_raw(folder):
    return {t: pd.read_csv(folder / f"{t}.csv", dtype=str, keep_default_na=False) for t in FILES}


def clean(raw):
    """Same cleaning staging will do later: trim, canonical case, types, one row per key."""
    out = {}
    c = raw["customers"].copy()
    c["_no_email"] = c["email"].str.strip() == ""
    c = c.sort_values("_no_email", kind="stable").drop_duplicates("customer_id").drop(columns="_no_email")
    c["customer_id"] = c["customer_id"].astype(int)
    c["city"] = c["city"].str.strip().replace("", np.nan)
    c["registration_date"] = pd.to_datetime(c["registration_date"])
    c["loyalty_score"] = c["loyalty_score"].astype(int)
    out["customers"] = c.sort_values("customer_id").reset_index(drop=True)

    p = raw["products"].drop_duplicates("product_id").copy()
    p["product_id"] = p["product_id"].astype(int)
    p["category"] = p["category"].str.strip().str.title()
    p["price_c"] = (p["price"].astype(float) * 100).round().astype(int)
    for col in ("stock_quantity", "reorder_level"):
        p[col] = p[col].astype(int)
    out["products"] = p.sort_values("product_id").reset_index(drop=True)

    o = raw["orders"].drop_duplicates("order_id").copy()
    o["order_id"], o["customer_id"] = o["order_id"].astype(int), o["customer_id"].astype(int)
    o["order_date"] = pd.to_datetime(o["order_date"])
    o["status"] = o["status"].str.strip().str.title()
    o["total_c"] = (o["order_total"].astype(float) * 100).round().astype(int)
    out["orders"] = o.sort_values("order_id").reset_index(drop=True)

    i = raw["order_items"].drop_duplicates("order_item_id").copy()
    for col in ("order_item_id", "order_id", "product_id", "quantity"):
        i[col] = i[col].astype(int)
    i["unit_c"] = (i["unit_price"].astype(float) * 100).round().astype(int)
    i["promotion_id"] = pd.to_numeric(i["promotion_id"].replace("", np.nan))
    out["order_items"] = i.sort_values("order_item_id").reset_index(drop=True)

    pr = raw["promotions"].drop_duplicates("promotion_id").copy()
    pr["promotion_id"] = pr["promotion_id"].astype(int)
    pr["discount_pct"] = pr["discount_pct"].astype(float)
    pr["applicable_category"] = pr["applicable_category"].str.strip().str.title()
    pr["start_date"], pr["end_date"] = pd.to_datetime(pr["start_date"]), pd.to_datetime(pr["end_date"])
    out["promotions"] = pr.sort_values("promotion_id").reset_index(drop=True)
    return out


# ------------------------------------------------------------------ raw profile section
def raw_profile(rep, raw, manifest):
    rep.add("## 1. Raw file profile (as written, before cleaning)\n")
    rows = []
    for t in FILES:
        df = raw[t]
        exact = int(df.duplicated().sum())
        keydup = int(df.duplicated(KEYCOL[t]).sum())
        rows.append((f"{t}.csv", len(df), exact, keydup))
    rep.table(["File", "Rows", "Exact duplicate rows", "Rows repeating a primary key"], rows)

    rep.add("**Nulls (blank values) per column**\n")
    rows = []
    for t in FILES:
        for col in HEADERS[t]:
            n = int((raw[t][col].str.strip() == "").sum())
            if n:
                rows.append((f"{t}.{col}", n, f"{n / len(raw[t]):.2%}"))
    rep.table(["Column", "Blank values", "Share"], rows or [("(none)", 0, "0%")])

    rep.add("**Value ranges (raw files)**\n")
    rows = []
    num = dict(customers=["loyalty_score"], products=["price", "stock_quantity", "reorder_level"],
               orders=["order_total"], order_items=["quantity", "unit_price"], promotions=["discount_pct"])
    dates = dict(customers=["registration_date"], orders=["order_date"], promotions=["start_date", "end_date"])
    for t in FILES:
        for col in num.get(t, []):
            s = pd.to_numeric(raw[t][col])
            rows.append((f"{t}.{col}", s.min(), s.max(), f"{s.mean():.2f}"))
        for col in dates.get(t, []):
            s = raw[t][col]
            rows.append((f"{t}.{col}", s.min(), s.max(), ""))
    rep.table(["Column", "Min", "Max", "Mean"], rows)

    rep.add("**Distinct values of categorical columns (raw, shows injected case/padding)**\n")
    rows = [("orders.status", sorted(raw["orders"]["status"].unique(), key=str))]
    rows.append(("products.category", sorted(raw["products"]["category"].unique(), key=str)))
    rows.append(("promotions.applicable_category", sorted(raw["promotions"]["applicable_category"].unique(), key=str)))
    rep.table(["Column", "Distinct values"], [(a, "`" + "`, `".join(b) + "`") for a, b in rows])

    # injected defects are found by the profiler
    cnt = manifest["counts"]
    rep.add("**Injected defects vs what the profile detects**\n")
    rows = []
    for t in FILES:
        injected_dup = cnt.get(f"{t}.csv:duplicate_row", 0) + cnt.get(f"{t}.csv:blank_email_on_duplicate", 0)
        found = int(raw[t].duplicated(KEYCOL[t]).sum())
        rows.append((f"{t}.csv", "repeated primary keys", injected_dup, found))
        rep.check(f"Defects detected: repeated keys in {t}.csv", found, f"= injected {injected_dup}", found == injected_dup)
    for t, col, canon, kind in (("orders", "status", CANON_STATUS, "status_case_padding"),
                                ("products", "category", set(C.CATEGORIES), "category_case_padding"),
                                ("promotions", "applicable_category", set(C.CATEGORIES), "category_case_padding")):
        inj = cnt.get(f"{t}.csv:{kind}", 0)
        found = int((~raw[t][col].isin(canon)).sum())
        rows.append((f"{t}.csv", f"non-canonical {col}", inj, found))
        rep.check(f"Defects detected: non-canonical {t}.{col}", found, f"= injected {inj}", found == inj)
    inj = cnt.get("customers.csv:blank_city", 0)
    found = int((raw["customers"]["city"].str.strip() == "").sum())
    rows.append(("customers.csv", "blank city", inj, found))
    rep.check("Defects detected: blank city", found, f"= injected {inj}", found == inj)
    inj = cnt.get("customers.csv:blank_email_on_duplicate", 0)
    found = int((raw["customers"]["email"].str.strip() == "").sum())
    rows.append(("customers.csv", "blank email", inj, found))
    rep.check("Defects detected: blank email", found, f"= injected {inj}", found == inj)
    rep.table(["File", "Defect", "Injected (manifest)", "Detected (profile)"], rows)


# ------------------------------------------------------------------ integrity rules on cleaned data
def integrity(rep, d, label):
    cu, pr, o, it, pm = d["customers"], d["products"], d["orders"], d["order_items"], d["promotions"]
    rep.add(f"## Integrity rules ({label})\n")
    res = []

    def rule(name, bad):
        res.append((name, int(bad)))
        rep.check(f"Integrity: {name}", int(bad), "0 violations", int(bad) == 0)

    rule("primary keys unique (all 5 tables)", sum(int(x.duplicated(k).sum()) for x, k in (
        (cu, "customer_id"), (pr, "product_id"), (o, "order_id"), (it, "order_item_id"), (pm, "promotion_id"))))
    rule("customers.email present, unique, contains @",
         int((~cu["email"].str.contains("@")).sum() + cu["email"].duplicated().sum()))
    rule("loyalty_score between 0 and 100", int((~cu["loyalty_score"].between(0, 100)).sum()))
    rule("orders.status in Completed/Cancelled/Returned", int((~o["status"].isin(CANON_STATUS)).sum()))
    rule("product category in category list", int((~pr["category"].isin(C.CATEGORIES)).sum()))
    rule("FK orders.customer_id -> customers", int((~o["customer_id"].isin(cu["customer_id"])).sum()))
    rule("FK order_items.order_id -> orders", int((~it["order_id"].isin(o["order_id"])).sum()))
    rule("FK order_items.product_id -> products", int((~it["product_id"].isin(pr["product_id"])).sum()))
    rule("FK order_items.promotion_id -> promotions (when set)",
         int((~it["promotion_id"].dropna().isin(pm["promotion_id"])).sum()))
    item_sum = (it["quantity"] * it["unit_c"]).groupby(it["order_id"]).sum()
    tot = o.set_index("order_id")["total_c"]
    rule("1: order_total = sum(quantity x unit_price)", int((tot != item_sum.reindex(tot.index)).sum()))
    rule("2: promotion end_date >= start_date", int((pm["end_date"] < pm["start_date"]).sum()))
    m = it.merge(o[["order_id", "order_date"]], on="order_id").merge(pr[["product_id", "category"]], on="product_id")
    tagged = m[m["promotion_id"].notna()].merge(pm, on="promotion_id")
    bad = ((tagged["category"] != tagged["applicable_category"]) |
           (tagged["order_date"] < tagged["start_date"]) | (tagged["order_date"] > tagged["end_date"])).sum()
    missed = 0
    for _, p in pm.iterrows():
        inside = m[(m["category"] == p["applicable_category"]) & (m["order_date"] >= p["start_date"]) &
                   (m["order_date"] <= p["end_date"])]
        missed += int((inside["promotion_id"] != p["promotion_id"]).sum())
    rule("3: promotion_id only when category matches and date in window", int(bad))
    rule("3b: every eligible item in a window carries its promotion_id (D6)", missed)
    first_reg = o.merge(cu[["customer_id", "registration_date"]], on="customer_id")
    rule("4: order_date >= customer registration_date", int((first_reg["order_date"] < first_reg["registration_date"]).sum()))
    rule("5: quantity > 0 and unit_price > 0", int(((it["quantity"] <= 0) | (it["unit_c"] <= 0)).sum()))
    overlap = 0
    for i, a in pm.iterrows():
        for j, b in pm.iterrows():
            if i < j and a["applicable_category"] == b["applicable_category"]:
                overlap += int(not (a["end_date"] < b["start_date"] or b["end_date"] < a["start_date"]))
    rule("6: no overlapping promotion windows in one category", overlap)
    rule("every order has at least one item", int((~o["order_id"].isin(it["order_id"])).sum()))
    rep.table(["Rule", "Violations"], res)


# ------------------------------------------------------------------ business-shape checks
def promo_lifts(rep, d, start, end, promo_ids, label):
    pr, o, it, pm = d["products"], d["orders"], d["order_items"], d["promotions"]
    comp = it.merge(o[o["status"] == "Completed"][["order_id", "order_date"]], on="order_id") \
             .merge(pr[["product_id", "category"]], on="product_id")
    comp["rev"] = comp["quantity"] * comp["unit_c"] / 100
    days = pd.date_range(start, end)
    rows = []
    for _, p in pm[pm["promotion_id"].isin(promo_ids)].iterrows():
        cat = p["applicable_category"]
        daily = comp[comp["category"] == cat].groupby("order_date")["rev"].sum().reindex(days, fill_value=0.0)
        in_any = pd.Series(False, index=days)
        for _, q in pm[pm["applicable_category"] == cat].iterrows():
            in_any |= (days >= q["start_date"]) & (days <= q["end_date"])
        win = (days >= p["start_date"]) & (days <= p["end_date"])
        during, outside = daily[win].mean(), daily[~in_any].mean()
        near = ((days >= p["start_date"] - pd.Timedelta(days=28)) & (days <= p["end_date"] + pd.Timedelta(days=28)) & ~in_any)
        local = daily[near].mean() if near.any() else float("nan")
        lift = during / outside - 1
        rows.append((int(p["promotion_id"]), cat, f"{p['start_date']:%Y-%m-%d} to {p['end_date']:%Y-%m-%d}",
                     f"{during:,.0f}", f"{outside:,.0f}", f"{lift:+.1%}", f"{during / local - 1:+.1%}"))
        rep.check(f"Promotion {int(p['promotion_id'])} ({cat}) lift {label}", f"{lift:+.1%}",
                  f">= +{T['promo_lift_min']:.0%}", lift >= T["promo_lift_min"])
    rep.table(["Promo", "Category", "Window", "Avg daily revenue during", "Avg daily revenue outside",
               "Uplift % (D7)", "Info only: vs +/-28 days nearby"], rows)


def business_checks(rep, d, start, end, meta, batch):
    cu, pr, o, it, pm = d["customers"], d["products"], d["orders"], d["order_items"], d["promotions"]
    rep.add("## 3. Business-shape checks\n")
    # status rates
    n = len(o)
    rates = o["status"].value_counts()
    rows = [(s, int(rates.get(s, 0)), f"{rates.get(s, 0) / n:.2%}") for s in ("Completed", "Cancelled", "Returned")]
    rep.table(["Status", "Orders", "Share"], rows)
    canc, ret = rates.get("Cancelled", 0) / n, rates.get("Returned", 0) / n
    rep.check("Cancelled orders share (3.12)", f"{canc:.2%}", "5% to 8%", T["cancelled"][0] <= canc <= T["cancelled"][1])
    rep.check("Returned orders share (3.12)", f"{ret:.2%}", "3% to 5%", T["returned"][0] <= ret <= T["returned"][1])

    # monthly order counts
    o = o.assign(month=o["order_date"].dt.to_period("M"))
    monthly = o.groupby("month").size()
    rep.add("**Orders per month**\n")
    rep.table(["Month", "Orders"], [(str(m), int(c)) for m, c in monthly.items()])
    if batch == 1:
        for y in (2024, 2025):
            base = np.mean([monthly[pd.Period(f"{y}-{m:02d}")] for m in range(1, 10)])
            for m in (10, 11, 12):
                v = monthly[pd.Period(f"{y}-{m:02d}")]
                rep.check(f"Seasonality {y}-{m:02d} vs Jan-Sep mean {base:.0f} (3.11)", f"{v} orders = {v / base:.2f}x",
                          f">= {T['season_min_ratio']}x", v / base >= T["season_min_ratio"])

    # spend skew (Completed revenue per customer; customers without revenue count in the 20%)
    comp = o[o["status"] == "Completed"]
    ltv = comp.groupby("customer_id")["total_c"].sum().reindex(cu["customer_id"], fill_value=0) / 100
    srt = ltv.sort_values(ascending=False)
    k = int(round(0.2 * len(srt)))
    share = srt.iloc[:k].sum() / srt.sum()
    rep.add(f"**Spend skew:** top 20% of customers ({k} of {len(srt)}) produce {share:.1%} of Completed revenue; "
            f"top 10% produce {srt.iloc[:len(srt) // 10].sum() / srt.sum():.1%}; median customer spends {ltv.median():,.0f}, "
            f"mean {ltv.mean():,.0f}, max {ltv.max():,.0f}.\n")
    if batch == 1:
        rep.check("Top 20% of customers' share of Completed revenue (3.10)", f"{share:.1%}",
                  f">= {T['top20_share_min']:.0%}", share >= T["top20_share_min"])

    # loyalty
    tiers = cu["loyalty_score"].map(tier).value_counts()
    rep.table(["Loyalty tier", "Customers", "Share"], [(t, int(tiers.get(t, 0)), f"{tiers.get(t, 0) / len(cu):.1%}")
                                                       for t in ("Bronze", "Silver", "Gold")])
    if batch == 1:
        gold = tiers.get("Gold", 0) / len(cu)
        # Spearman = Pearson correlation of the ranks (done by hand so scipy is not needed)
        rho = cu["loyalty_score"].reset_index(drop=True).rank().corr(ltv.reset_index(drop=True).rank())
        rep.check("Gold share of customers (D2)", f"{gold:.1%}", f"<= {T['gold_share_max']:.0%}", gold <= T["gold_share_max"])
        rep.check("Spearman correlation loyalty_score vs spend", f"{rho:.3f}", f">= {T['spearman_min']}", rho >= T["spearman_min"])

    # inventory
    as_of = o["order_date"].max()
    last30 = comp[comp["order_date"] >= as_of - pd.Timedelta(days=29)].merge(it, on="order_id")
    units = last30.groupby("product_id")["quantity"].sum().reindex(pr["product_id"], fill_value=0)
    p95 = float(np.percentile(units, 95))
    high = units[(units >= p95) & (units > 0)]
    low = pr[pr["stock_quantity"] < pr["reorder_level"]]
    rep.add(f"**Inventory (as_of_date {as_of:%Y-%m-%d}):** units sold in last 30 days: median {units.median():.0f}, "
            f"95th percentile {p95:.1f}, max {units.max()}.\n")
    rep.add(f"Low-stock products: {sorted(low['product_id'].tolist())}\n")
    rep.add(f"HIGH_DEMAND products (units >= p95 and > 0): {sorted(high.index.tolist())}\n")
    if batch == 1:
        rep.check("Products with stock below reorder level (3.13)", len(low), f"{T['low_stock'][0]} to {T['low_stock'][1]}",
                  T["low_stock"][0] <= len(low) <= T["low_stock"][1])
        rep.check("HIGH_DEMAND products by D4 (3.13)", len(high), f"{T['high_demand'][0]} to {T['high_demand'][1]}",
                  T["high_demand"][0] <= len(high) <= T["high_demand"][1])
        hot = meta["hot_product_ids"]
        rep.check("All planted hot products are flagged HIGH_DEMAND", f"{sum(h in high.index for h in hot)} of {len(hot)}",
                  "all", all(h in high.index for h in hot))
        rep.check("Planted low-stock products match the data", str(sorted(low['product_id'].tolist()) == meta['low_stock_product_ids']),
                  "True", sorted(low["product_id"].tolist()) == meta["low_stock_product_ids"])
        top = units.sort_values(ascending=False).head(8)
        rep.add("Top 8 products by units in last 30 days: " + ", ".join(f"{i} ({v})" for i, v in top.items()) + "\n")

    # promotions
    rep.add("**Promotion lift (average daily Completed revenue of the promoted category, during vs outside all windows of that category)**\n")
    promo_ids = list(pm["promotion_id"]) if batch == 1 else [meta["new_promotion"]["promotion_id"]]
    promo_lifts(rep, d, start, end, promo_ids, f"(batch {batch})")
    rep.add("_Caveat (D7): seasonal peaks can raise the outside-window average too, so uplift is a comparison, not proof of cause._\n")


# ------------------------------------------------------------------ batch 1
def profile_batch1():
    folder = C.DATA_DIR / "batch1"
    raw = load_raw(folder)
    manifest = json.load(open(folder / "_defects_manifest.json"))
    meta = json.load(open(folder / "_generator_meta.json"))
    rep = Report()
    rep.add("# Data profile - batch 1\n")
    rep.add(f"Generated by `data_generation/generate_data.py --batch 1` (seed {C.SEED}). Report written by "
            "`data_generation/profile_data.py`. Statistics are computed on the cleaned data (trimmed, "
            "canonical case, one row per key) unless marked raw.\n")
    raw_profile(rep, raw, manifest)
    d = clean(raw)
    rep.add("## 2. Cleaned row counts and volume checks\n")
    items_total = len(d["order_items"])
    rep.table(["Table", "Raw rows", "Cleaned rows"], [(t, len(raw[t]), len(d[t])) for t in FILES])
    for t, n in (("customers", C.N_CUSTOMERS), ("products", C.N_PRODUCTS), ("orders", C.N_ORDERS), ("promotions", len(C.PROMOTIONS))):
        rep.check(f"Row count {t} (D10)", len(d[t]), f"= {n}", len(d[t]) == n)
    rep.check("Row count order_items (D10)", items_total, f"{C.ITEMS_TARGET} +/- {T['items_tolerance']:.0%}",
              abs(items_total - C.ITEMS_TARGET) <= T["items_tolerance"] * C.ITEMS_TARGET)
    rep.check("Order date range (D10)", f"{d['orders']['order_date'].min():%Y-%m-%d} to {d['orders']['order_date'].max():%Y-%m-%d}",
              f"{C.DATA_START} to {C.DATA_END}", d["orders"]["order_date"].min() >= pd.Timestamp(C.DATA_START)
              and d["orders"]["order_date"].max() <= pd.Timestamp(C.DATA_END))
    rep.check("Promotions count and length (D10)", f"{len(d['promotions'])} promotions, "
              f"{((d['promotions']['end_date'] - d['promotions']['start_date']).dt.days + 1).min()}-"
              f"{((d['promotions']['end_date'] - d['promotions']['start_date']).dt.days + 1).max()} days", "about 8, 7-14 days",
              len(d["promotions"]) == 8 and ((d["promotions"]["end_date"] - d["promotions"]["start_date"]).dt.days + 1).between(7, 14).all())
    integrity(rep, d, "batch 1, cleaned")
    business_checks(rep, d, C.DATA_START, C.DATA_END, meta, 1)
    return rep, "docs/data_profile_batch1.md"


# ------------------------------------------------------------------ batch 2
def profile_batch2():
    f1, f2 = C.DATA_DIR / "batch1", C.DATA_DIR / "batch2"
    raw1, raw2 = load_raw(f1), load_raw(f2)
    manifest2 = json.load(open(f2 / "_defects_manifest.json"))
    meta2 = json.load(open(f2 / "_generator_meta.json"))
    B = C.BATCH2
    rep = Report()
    rep.add("# Data profile - batch 2 (January 2026)\n")
    rep.add(f"Generated by `data_generation/generate_data.py --batch 2` (seed {C.SEED}). Batch 2 is a delta: new orders and "
            "items, plus changed customer and product rows. Cross-batch checks apply batch 2 on top of batch 1 "
            "(latest version of a changed row wins).\n")
    raw_profile(rep, raw2, manifest2)
    d1, d2 = clean(raw1), clean(raw2)

    # combined state
    comb = dict(
        customers=pd.concat([d2["customers"], d1["customers"][~d1["customers"]["customer_id"].isin(d2["customers"]["customer_id"])]]).sort_values("customer_id").reset_index(drop=True),
        products=pd.concat([d2["products"], d1["products"][~d1["products"]["product_id"].isin(d2["products"]["product_id"])]]).sort_values("product_id").reset_index(drop=True),
        orders=pd.concat([d1["orders"], d2["orders"]]).reset_index(drop=True),
        order_items=pd.concat([d1["order_items"], d2["order_items"]]).reset_index(drop=True),
        promotions=pd.concat([d1["promotions"], d2["promotions"]]).reset_index(drop=True))

    rep.add("## 2. Cleaned row counts and volume checks\n")
    rep.table(["Table", "Raw rows", "Cleaned rows"], [(t, len(raw2[t]), len(d2[t])) for t in FILES])
    o2, it2 = d2["orders"], d2["order_items"]
    rep.check("Orders in batch 2 (D10)", len(o2), f"= {B['n_orders']}", len(o2) == B["n_orders"])
    rep.check("Order dates inside January 2026", f"{o2['order_date'].min():%Y-%m-%d} to {o2['order_date'].max():%Y-%m-%d}",
              f"{B['start']} to {B['end']}", o2["order_date"].min() >= pd.Timestamp(B["start"]) and o2["order_date"].max() <= pd.Timestamp(B["end"]))
    rep.check("Order ID continuity (starts after batch 1, no gaps)", f"{o2['order_id'].min()}..{o2['order_id'].max()}",
              f"{d1['orders']['order_id'].max() + 1}..{d1['orders']['order_id'].max() + B['n_orders']}",
              o2["order_id"].min() == d1["orders"]["order_id"].max() + 1 and o2["order_id"].max() == d1["orders"]["order_id"].max() + B["n_orders"]
              and o2["order_id"].is_unique)
    rep.check("Order item ID continuity (starts after batch 1, no gaps)", f"{it2['order_item_id'].min()}..{it2['order_item_id'].max()}",
              f"{d1['order_items']['order_item_id'].max() + 1}..+{len(it2) - 1}",
              it2["order_item_id"].min() == d1["order_items"]["order_item_id"].max() + 1
              and it2["order_item_id"].max() - it2["order_item_id"].min() + 1 == len(it2))
    jan25 = int(((d1["orders"]["order_date"].dt.year == 2025) & (d1["orders"]["order_date"].dt.month == 1)).sum())
    ratio = len(o2) / jan25
    rep.check("January 2026 volume vs January 2025", f"{len(o2)} vs {jan25} = {ratio:.2f}x", f"within +/-{T['jan_volume_tolerance']:.0%}",
              abs(ratio - 1) <= T["jan_volume_tolerance"])

    # changes
    rep.add("## 3. Batch 2 changes (snapshot demo material)\n")
    c1 = d1["customers"].set_index("customer_id")
    c2 = d2["customers"].set_index("customer_id")
    p1 = d1["products"].set_index("product_id")
    p2 = d2["products"].set_index("product_id")
    both = c2.index.intersection(c1.index)
    loy = [i for i in both if c2.loc[i, "loyalty_score"] != c1.loc[i, "loyalty_score"]]
    cit = [i for i in both if c2.loc[i, "city"] != c1.loc[i, "city"]]
    mail = [i for i in both if c2.loc[i, "email"] != c1.loc[i, "email"]]
    cross = [i for i in loy if tier(c1.loc[i, "loyalty_score"]) != tier(c2.loc[i, "loyalty_score"])]
    other_cols = sum(int((c2.loc[i, "name"] != c1.loc[i, "name"]) or (c2.loc[i, "registration_date"] != c1.loc[i, "registration_date"])) for i in both)
    rep.table(["Change", "Rows", "Target"], [("Loyalty-score changes", len(loy), B["loyalty_changes"]),
              ("  of which cross a tier boundary", len(cross), f">= {T['batch2_tier_crossings_min']}"),
              ("City changes", len(cit), B["city_changes"]), ("Email changes", len(mail), B["email_changes"]),
              ("Price changes (products.csv rows)", len(p2), B["price_changes"])])
    rep.check("Customers in batch 2 file (100 + 10 + 5)", len(c2), f"= {B['loyalty_changes'] + B['city_changes'] + B['email_changes']}",
              len(c2) == B["loyalty_changes"] + B["city_changes"] + B["email_changes"])
    rep.check("All batch 2 customer rows exist in batch 1", len(both), f"= {len(c2)}", len(both) == len(c2))
    rep.check("Loyalty-score changes", len(loy), f"= {B['loyalty_changes']}", len(loy) == B["loyalty_changes"])
    rep.check("Loyalty changes crossing a tier boundary", len(cross), f">= {T['batch2_tier_crossings_min']}", len(cross) >= T["batch2_tier_crossings_min"])
    rep.check("City changes", len(cit), f"= {B['city_changes']}", len(cit) == B["city_changes"])
    rep.check("Email changes", len(mail), f"= {B['email_changes']}", len(mail) == B["email_changes"])
    rep.check("Change sets do not overlap (one changed column per customer)", f"{len(set(loy) | set(cit) | set(mail))} distinct",
              f"= {len(loy) + len(cit) + len(mail)}", len(set(loy) | set(cit) | set(mail)) == len(loy) + len(cit) + len(mail))
    rep.check("Name and registration_date unchanged on changed customers", other_cols, "0", other_cols == 0)
    new_mail = c2.loc[mail, "email"]
    rep.check("New emails are unique and not already used", f"{new_mail.nunique()} unique, {int(new_mail.isin(c1['email']).sum())} reused",
              "unique, 0 reused", new_mail.is_unique and not new_mail.isin(c1["email"]).any())
    rep.check("Changed customers carry no batch-1 defect (no blank city/email in batch 2 customers)",
              int((c2["city"].isna()).sum() + (c2["email"].str.strip() == "").sum()), "0",
              int((c2["city"].isna()).sum() + (c2["email"].str.strip() == "").sum()) == 0)
    pb = [i for i in p2.index if p2.loc[i, "price_c"] != p1.loc[i, "price_c"]]
    other_p = sum(int(p2.loc[i, "category"] != p1.loc[i, "category"] or p2.loc[i, "stock_quantity"] != p1.loc[i, "stock_quantity"]) for i in p2.index)
    rep.check("Price changes (all rows differ from batch 1)", len(pb), f"= {B['price_changes']}", len(pb) == B["price_changes"] and len(p2) == B["price_changes"])
    rep.check("Category and stock unchanged on changed products", other_p, "0", other_p == 0)
    chg = [(i, c1.loc[i, "loyalty_score"], c2.loc[i, "loyalty_score"]) for i in cross][:6]
    rep.add("Sample tier crossings (customer_id: old score -> new score): " +
            ", ".join(f"{i}: {a} ({tier(a)}) -> {b} ({tier(b)})" for i, a, b in chg) + "\n")
    chp = [(i, p1.loc[i, "price_c"] / 100, p2.loc[i, "price_c"] / 100) for i in pb][:6]
    rep.add("Sample price changes (product_id: old -> new): " + ", ".join(f"{i}: {a:.2f} -> {b:.2f}" for i, a, b in chp) + "\n")
    newp = d2["promotions"].iloc[0]
    rep.check("New promotion present (id 9, Home, 20%)", f"{int(newp['promotion_id'])}, {newp['applicable_category']}, {newp['discount_pct']:.0f}%",
              "9, Home, 20%", (int(newp["promotion_id"]), newp["applicable_category"]) == (9, "Home") and len(d2["promotions"]) == 1)

    integrity(rep, comb, "batch 1 + batch 2 combined, cleaned")
    business_checks(rep, dict(d2, customers=comb["customers"], products=comb["products"], promotions=comb["promotions"]),
                    B["start"], B["end"], meta2, 2)
    return rep, "docs/data_profile_batch2.md"


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description="Profile a Retail360 batch and check targets.")
    ap.add_argument("--batch", type=int, choices=[1, 2], required=True)
    args = ap.parse_args()
    rep, rel = profile_batch1() if args.batch == 1 else profile_batch2()
    rep.add("## 4. Check summary\n")
    rep.table(["Check", "Actual", "Target", "Result"], [(n, a, t, "PASS" if ok else "**FAIL**") for n, a, t, ok in rep.checks])
    failed = [c for c in rep.checks if not c[3]]
    verdict = f"**{len(rep.checks) - len(failed)} of {len(rep.checks)} checks passed.**" if not failed else \
              f"**{len(failed)} of {len(rep.checks)} checks FAILED.**"
    rep.add(verdict)
    text = "\n".join(rep.lines) + "\n"
    out = C.ROOT / rel
    out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"Report written to {out}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
