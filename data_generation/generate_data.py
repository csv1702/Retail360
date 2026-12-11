"""Retail360 synthetic data generator (seeded and repeatable).

Usage (from the project root, with the project venv):
    .venv\\Scripts\\python.exe data_generation\\generate_data.py --batch 1
    .venv\\Scripts\\python.exe data_generation\\generate_data.py --batch 2

Order of work (see docs/data_generation.md):
    1. build clean customers, products, promotions
    2. build orders + order items (skew, seasonality, promotion lift, status quotas)
    3. assign loyalty scores from spend
    4. self-check every integrity rule on the CLEAN data
    5. inject ~1% controlled defects and write the CSVs + manifest/meta JSON
Batch 2 rebuilds step 1-4 of batch 1 in memory (same seed), then makes the January 2026 delta.
"""
import argparse
import csv
import json
import re
from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from itertools import groupby

import numpy as np
from faker import Faker

import config as C

HEADERS = {
    "customers": ["customer_id", "name", "email", "city", "registration_date", "loyalty_score"],
    "products": ["product_id", "name", "category", "price", "stock_quantity", "reorder_level"],
    "orders": ["order_id", "customer_id", "order_date", "status", "order_total"],
    "order_items": ["order_item_id", "order_id", "product_id", "quantity", "unit_price", "promotion_id"],
    "promotions": ["promotion_id", "discount_pct", "applicable_category", "start_date", "end_date"],
}
KEYCOL = {t: h[0] for t, h in HEADERS.items()}
FILES = list(HEADERS)


# ------------------------------------------------------------------ small helpers
def stream(i):
    """An independent, reproducible random stream per component."""
    return np.random.default_rng(np.random.SeedSequence(C.SEED, spawn_key=(i,)))


def fmt_money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def tier(score):
    for threshold, name in C.LOYALTY_TIERS:
        if score >= threshold:
            return name


# ------------------------------------------------------------------ 1. master data
def build_customers(rng):
    fake = Faker(C.FAKER_LOCALE)
    fake.seed_instance(C.SEED)
    city_p = np.array(C.CITY_WEIGHTS, dtype=float)
    city_p /= city_p.sum()
    domains = ["gmail.com", "yahoo.com", "outlook.com", "example.com"]
    span_before = (C.DATA_START - C.REG_START).days
    span_after = (C.REG_END - C.DATA_START).days
    customers = []
    for cid in range(1, C.N_CUSTOMERS + 1):
        first, last = fake.first_name(), fake.last_name()
        slug = re.sub(r"[^a-z]", "", f"{first}{last}".lower())
        if rng.random() < C.SHARE_REGISTERED_BEFORE_DATA_START:
            reg = C.REG_START + timedelta(days=int(rng.integers(0, span_before)))
        else:
            reg = C.DATA_START + timedelta(days=int(rng.integers(0, span_after + 1)))
        customers.append(dict(
            customer_id=cid, name=f"{first} {last}",
            email=f"{slug}{cid}@{domains[int(rng.integers(0, len(domains)))]}",
            city=C.CITIES[int(rng.choice(len(C.CITIES), p=city_p))],
            registration_date=reg, loyalty_score=None))
    propensity = rng.lognormal(0.0, C.SPEND_SIGMA, C.N_CUSTOMERS)   # skewed "how much this customer buys"
    return customers, propensity


def build_products(rng):
    combos = {}
    for cat in C.CATEGORIES:
        adjs, nouns = C.NAME_PARTS[cat]
        names = [f"{a} {n}" for a in adjs for n in nouns]
        combos[cat] = [names[i] for i in rng.permutation(len(names))]
    used = defaultdict(int)
    products = []
    for i in range(C.N_PRODUCTS):
        cat = C.CATEGORIES[i % len(C.CATEGORIES)]
        lo, hi = C.PRICE_RANGE[cat]
        price_c = int(round(float(np.exp(rng.uniform(np.log(lo), np.log(hi)))) * 100))
        reorder = int(rng.integers(20, 81))
        products.append(dict(product_id=i + 1, name=combos[cat][used[cat]], category=cat, price_c=price_c,
                             stock_quantity=int(round(reorder * rng.uniform(1.3, 5.0))), reorder_level=reorder))
        used[cat] += 1
    weight = rng.lognormal(0.0, C.PRODUCT_POPULARITY_SIGMA, C.N_PRODUCTS)
    hot = [int(i) for i in rng.choice(C.N_PRODUCTS, C.N_HOT, replace=False)]
    others = [i for i in range(C.N_PRODUCTS) if i not in hot]
    low = hot[:C.N_HOT_ALSO_LOW_STOCK] + [int(i) for i in rng.choice(
        others, C.N_LOW_STOCK - C.N_HOT_ALSO_LOW_STOCK, replace=False)]
    mean_weight = float(weight.mean())
    for i in hot:   # hot = a fixed multiple of the average product, so a low random popularity cannot hide it
        weight[i] = mean_weight * C.HOT_WEIGHT
    for i in low:   # strictly below reorder level
        products[i]["stock_quantity"] = int(products[i]["reorder_level"] * rng.uniform(0.1, 0.9))
    return products, weight, sorted(p + 1 for p in hot), sorted(p + 1 for p in low)


def build_promotions():
    return [dict(promotion_id=p, discount_pct=d, category=c, start_date=s, end_date=e)
            for p, c, d, s, e in C.PROMOTIONS]


# ------------------------------------------------------------------ 2. orders and items
def month_quotas(start, end, n):
    """Split n orders over the months of [start, end] by seasonal weight x days (largest remainder)."""
    spans, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        first, last = max(start, date(y, m, 1)), min(end, date(y, m, monthrange(y, m)[1]))
        spans.append((first, last, C.MONTH_WEIGHTS[m] * ((last - first).days + 1)))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    total = sum(w for _, _, w in spans)
    raw = [n * w / total for _, _, w in spans]
    quota = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: raw[i] - quota[i], reverse=True)[: n - sum(quota)]:
        quota[i] += 1
    return [(f, l, q) for (f, l, _), q in zip(spans, quota)]


def build_orders(rngs, start, end, n_orders, first_order_id, first_item_id,
                 customers, propensity, products, product_weight, promotions):
    rng_dates, rng_cust, rng_items, rng_status = rngs
    # dates: monthly quota (festive peak), weekend boost inside the month
    dates = []
    for first, last, q in month_quotas(start, end, n_orders):
        days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
        w = np.array([1 + C.WEEKEND_BOOST if d.weekday() >= 5 else 1.0 for d in days])
        dates += [days[i] for i in rng_dates.choice(len(days), size=q, p=w / w.sum())]
    dates.sort()
    # customers: weighted by propensity, only customers already registered on that date
    reg = np.array([c["registration_date"].toordinal() for c in customers])
    cust_idx = []
    for d, grp in groupby(dates):
        p = propensity * (reg <= d.toordinal())
        cust_idx += [int(i) for i in rng_cust.choice(len(customers), size=len(list(grp)), p=p / p.sum())]
    # status: exact quotas, randomly placed
    n_c, n_r = round(C.STATUS_CANCELLED * n_orders), round(C.STATUS_RETURNED * n_orders)
    statuses = rng_status.permutation(["Cancelled"] * n_c + ["Returned"] * n_r +
                                      ["Completed"] * (n_orders - n_c - n_r)).tolist()
    # items
    cats = np.array([p["category"] for p in products])
    weight_cache = {}

    def weights_for(d):
        active = tuple(p["promotion_id"] for p in promotions if p["start_date"] <= d <= p["end_date"])
        if active not in weight_cache:
            w = product_weight.copy()
            for p in promotions:
                if p["promotion_id"] in active:
                    w[cats == p["category"]] *= C.PROMO_PICK_WEIGHT
            weight_cache[active] = (w / w.sum(), {p["category"]: p for p in promotions if p["promotion_id"] in active})
        return weight_cache[active]

    orders, items, item_id = [], [], first_item_id
    for k, (d, ci, status) in enumerate(zip(dates, cust_idx, statuses)):
        order_id = first_order_id + k
        p, promo_by_cat = weights_for(d)
        n_items = int(rng_items.choice(len(C.ITEMS_PER_ORDER_P), p=C.ITEMS_PER_ORDER_P)) + 1
        picks = rng_items.choice(len(products), size=n_items, replace=False, p=p)
        qtys = rng_items.choice(len(C.QUANTITY_P), size=n_items, p=C.QUANTITY_P) + 1
        bumps = rng_items.random(n_items) < C.PROMO_QTY_BUMP_P
        total = 0
        for pi, qty, bump in zip(picks, qtys, bumps):
            prod = products[int(pi)]
            promo = promo_by_cat.get(prod["category"])
            unit_c, promo_id, qty = prod["price_c"], None, int(qty)
            if promo:
                unit_c = (prod["price_c"] * (100 - promo["discount_pct"]) + 50) // 100   # discounted price (D6)
                promo_id = promo["promotion_id"]
                qty += int(bump)
            items.append(dict(order_item_id=item_id, order_id=order_id, product_id=prod["product_id"],
                              quantity=qty, unit_c=unit_c, promotion_id=promo_id))
            total += qty * unit_c
            item_id += 1
        orders.append(dict(order_id=order_id, customer_id=customers[ci]["customer_id"],
                           order_date=d, status=status, total_c=total))
    return orders, items


# ------------------------------------------------------------------ 3. loyalty score from spend
def assign_loyalty(customers, orders, rng):
    idx = {c["customer_id"]: i for i, c in enumerate(customers)}
    spend = np.zeros(len(customers))
    for o in orders:
        if o["status"] == "Completed":
            spend[idx[o["customer_id"]]] += o["total_c"]
    order = np.lexsort((rng.random(len(customers)), spend))      # ascending spend, random tie-break
    r = np.empty(len(customers))
    r[order] = np.arange(len(customers)) / (len(customers) - 1)  # spend percentile 0..1
    score = np.where(r >= 0.90, 70 + (r - 0.90) / 0.10 * 30,
                     np.where(r >= 0.60, 40 + (r - 0.60) / 0.30 * 29, r / 0.60 * 39))
    score = np.clip(np.rint(score + rng.normal(0, 3, len(customers))), 0, 100).astype(int)
    for c, s in zip(customers, score):
        c["loyalty_score"] = int(s)


# ------------------------------------------------------------------ 4. self-check of the CLEAN data
def check_integrity(customers, products, promotions, orders, items, label):
    def need(cond, msg):
        assert cond, f"[{label}] integrity rule broken: {msg}"
    cust = {c["customer_id"]: c for c in customers}
    prod = {p["product_id"]: p for p in products}
    promo = {p["promotion_id"]: p for p in promotions}
    order = {o["order_id"]: o for o in orders}
    for name, rows, key in (("customers", customers, "customer_id"), ("products", products, "product_id"),
                            ("orders", orders, "order_id"), ("order_items", items, "order_item_id"),
                            ("promotions", promotions, "promotion_id")):
        need(len({r[key] for r in rows}) == len(rows), f"{name}.{key} not unique")
    need(len({c["email"] for c in customers}) == len(customers) and all("@" in c["email"] for c in customers),
         "email unique and contains @")
    need(all(0 <= c["loyalty_score"] <= 100 for c in customers), "loyalty_score 0..100")
    need(all(p["category"] in C.CATEGORIES and p["price_c"] > 0 and p["stock_quantity"] >= 0 for p in products),
         "product category/price/stock")
    need(all(p["end_date"] >= p["start_date"] for p in promotions), "rule 2: end_date >= start_date")
    need(all(7 <= (p["end_date"] - p["start_date"]).days + 1 <= 14 for p in promotions), "promotion window 7-14 days")
    for a in promotions:                                                                   # rule 6
        for b in promotions:
            if a["promotion_id"] < b["promotion_id"] and a["category"] == b["category"]:
                need(a["end_date"] < b["start_date"] or b["end_date"] < a["start_date"],
                     f"rule 6: promotions {a['promotion_id']} and {b['promotion_id']} overlap")
    sums = defaultdict(int)
    for it in items:
        need(it["order_id"] in order and it["product_id"] in prod, f"item {it['order_item_id']} FK")
        need(it["quantity"] > 0 and it["unit_c"] > 0, "rule 5: quantity and unit_price > 0")   # rule 5
        sums[it["order_id"]] += it["quantity"] * it["unit_c"]
        o, p = order[it["order_id"]], prod[it["product_id"]]
        if it["promotion_id"] is not None:                                                  # rule 3
            pr = promo[it["promotion_id"]]
            need(pr["category"] == p["category"] and pr["start_date"] <= o["order_date"] <= pr["end_date"],
                 f"rule 3 for item {it['order_item_id']}")
        else:
            need(not any(pr["category"] == p["category"] and pr["start_date"] <= o["order_date"] <= pr["end_date"]
                         for pr in promotions), f"item {it['order_item_id']} missing promotion tag (D6)")
    for o in orders:
        need(o["customer_id"] in cust, f"order {o['order_id']} FK customer")
        need(sums[o["order_id"]] == o["total_c"] and o["total_c"] >= 0, f"rule 1 for order {o['order_id']}")
        need(o["order_date"] >= cust[o["customer_id"]]["registration_date"], f"rule 4 for order {o['order_id']}")
        need(o["status"] in ("Completed", "Cancelled", "Returned"), "status values")
    need(set(sums) == set(order), "every order has at least one item")


# ------------------------------------------------------------------ 5. defects (D13) and writing
def to_strings(table, rows):
    out = []
    for r in rows:
        if table == "customers":
            out.append(dict(customer_id=str(r["customer_id"]), name=r["name"], email=r["email"], city=r["city"],
                            registration_date=r["registration_date"].isoformat(), loyalty_score=str(r["loyalty_score"])))
        elif table == "products":
            out.append(dict(product_id=str(r["product_id"]), name=r["name"], category=r["category"],
                            price=fmt_money(r["price_c"]), stock_quantity=str(r["stock_quantity"]),
                            reorder_level=str(r["reorder_level"])))
        elif table == "orders":
            out.append(dict(order_id=str(r["order_id"]), customer_id=str(r["customer_id"]),
                            order_date=r["order_date"].isoformat(), status=r["status"],
                            order_total=fmt_money(r["total_c"])))
        elif table == "order_items":
            out.append(dict(order_item_id=str(r["order_item_id"]), order_id=str(r["order_id"]),
                            product_id=str(r["product_id"]), quantity=str(r["quantity"]),
                            unit_price=fmt_money(r["unit_c"]),
                            promotion_id="" if r["promotion_id"] is None else str(r["promotion_id"])))
        else:
            out.append(dict(promotion_id=str(r["promotion_id"]), discount_pct=f"{r['discount_pct']:.2f}",
                            applicable_category=r["category"], start_date=r["start_date"].isoformat(),
                            end_date=r["end_date"].isoformat()))
    return out


def messy(value, rng):
    return [value.lower(), value.upper(), f" {value} ", f"{value.lower()} "][int(rng.integers(0, 4))]


def inject_defects(batch, tables, rng):
    manifest = dict(batch=batch, defect_rate=C.DEFECT_RATE, defects=[], row_counts={})
    out = {}
    for table, rows in tables.items():
        types = C.DEFECT_PLAN[batch].get(table, [])
        if not types:
            out[table] = rows
            manifest["row_counts"][table] = dict(clean=len(rows), written=len(rows))
            continue
        n = max(1, round(C.DEFECT_RATE * len(rows)))
        picks = [int(i) for i in rng.choice(len(rows), n * len(types), replace=False)]
        modified, before, after = {}, defaultdict(list), defaultdict(list)
        for t, kind in enumerate(types):
            for i in picks[t * n:(t + 1) * n]:
                row, key, entry = rows[i], rows[i][KEYCOL[table]], dict(file=f"{table}.csv", key=rows[i][KEYCOL[table]], defect=kind)
                if kind == "duplicate_row":
                    after[i].append(dict(row))
                    entry.update(original="(row)", injected="exact copy placed after the original")
                elif kind == "blank_email_on_duplicate":
                    copy, place = dict(row, email=""), ("before" if rng.random() < 0.5 else "after")
                    (before if place == "before" else after)[i].append(copy)
                    entry.update(original=row["email"], injected=f"duplicate copy with blank email placed {place} the original")
                elif kind == "blank_city":
                    modified[i] = dict(row, city="")
                    entry.update(original=row["city"], injected="")
                elif kind == "status_case_padding":
                    modified[i] = dict(row, status=messy(row["status"], rng))
                    entry.update(original=row["status"], injected=modified[i]["status"])
                elif kind == "category_case_padding":
                    col = "category" if table == "products" else "applicable_category"
                    modified[i] = dict(row, **{col: messy(row[col], rng)})
                    entry.update(original=row[col], injected=modified[i][col])
                manifest["defects"].append(entry)
        result = []
        for i, row in enumerate(rows):
            result += before[i] + [modified.get(i, row)] + after[i]
        out[table] = result
        manifest["row_counts"][table] = dict(clean=len(rows), written=len(result))
    counts = defaultdict(int)
    for d in manifest["defects"]:
        counts[f"{d['file']}:{d['defect']}"] += 1
    manifest["counts"] = dict(sorted(counts.items()))
    return out, manifest


def write_batch(batch, tables, manifest, meta):
    folder = C.DATA_DIR / f"batch{batch}"
    folder.mkdir(parents=True, exist_ok=True)
    for table, rows in tables.items():
        with open(folder / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=HEADERS[table], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    for name, obj in (("_defects_manifest.json", manifest), ("_generator_meta.json", meta)):
        with open(folder / name, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, indent=2)
            f.write("\n")
    return folder


# ------------------------------------------------------------------ batch 1
def generate_batch1():
    customers, propensity = build_customers(stream(0))
    products, weight, hot, low = build_products(stream(1))
    promotions = build_promotions()
    orders, items = build_orders((stream(2), stream(3), stream(4), stream(5)), C.DATA_START, C.DATA_END,
                                 C.N_ORDERS, 1, 1, customers, propensity, products, weight, promotions)
    assign_loyalty(customers, orders, stream(6))
    check_integrity(customers, products, promotions, orders, items, "batch 1 clean")
    clean = dict(customers=to_strings("customers", customers), products=to_strings("products", products),
                 orders=to_strings("orders", orders), order_items=to_strings("order_items", items),
                 promotions=to_strings("promotions", promotions))
    written, manifest = inject_defects(1, clean, stream(7))
    state = dict(customers=customers, products=products, promotions=promotions, orders=orders, items=items,
                 propensity=propensity, weight=weight)
    meta = dict(batch=1, seed=C.SEED, as_of_date=max(o["order_date"] for o in orders).isoformat(),
                hot_product_ids=hot, low_stock_product_ids=low,
                promotions=[dict(promotion_id=p["promotion_id"], category=p["category"], discount_pct=p["discount_pct"],
                                 start_date=p["start_date"].isoformat(), end_date=p["end_date"].isoformat())
                            for p in promotions])
    return state, written, manifest, meta


# ------------------------------------------------------------------ batch 2 (January 2026)
def touched(manifest, table):
    return {int(d["key"]) for d in manifest["defects"] if d["file"] == f"{table}.csv"}


def generate_batch2():
    state, _, manifest1, meta1 = generate_batch1()
    B, rng = C.BATCH2, stream(20)
    customers, products = state["customers"], state["products"]
    taken = touched(manifest1, "customers")                      # never change a customer that carries a batch-1 defect

    # --- loyalty-score changes: some cross a tier boundary, the rest stay inside their tier
    elig = [c for c in customers if c["customer_id"] not in taken]
    pools = dict(silver_to_gold=[c for c in elig if 60 <= c["loyalty_score"] <= 69],
                 bronze_to_silver=[c for c in elig if 33 <= c["loyalty_score"] <= 39],
                 gold_to_silver=[c for c in elig if 70 <= c["loyalty_score"] <= 76],
                 silver_to_bronze=[c for c in elig if 40 <= c["loyalty_score"] <= 46])
    new_range = dict(silver_to_gold=(70, 79), bronze_to_silver=(40, 48), gold_to_silver=(62, 70), silver_to_bronze=(31, 40))
    per_pool, loyalty = B["loyalty_crossing"] // 4, []
    for name, pool in pools.items():
        for i in rng.choice(len(pool), per_pool, replace=False):
            c = pool[int(i)]
            loyalty.append((c, int(rng.integers(*new_range[name]))))
            taken.add(c["customer_id"])
    band = {"Gold": (70, 100), "Silver": (40, 69), "Bronze": (0, 39)}
    rest = [c for c in elig if c["customer_id"] not in taken]
    for i in rng.permutation(len(rest)):
        if len(loyalty) == B["loyalty_changes"]:
            break
        c = rest[int(i)]
        lo, hi = band[tier(c["loyalty_score"])]
        step, sign = int(rng.integers(2, 9)), (1 if rng.random() < 0.5 else -1)
        new = c["loyalty_score"] + sign * step
        if not lo <= new <= hi:
            new = c["loyalty_score"] - sign * step
        if lo <= new <= hi and new != c["loyalty_score"]:
            loyalty.append((c, new))
            taken.add(c["customer_id"])
    assert len(loyalty) == B["loyalty_changes"], "not enough customers for loyalty changes"

    # --- city and email changes (different customers again)
    rest = [c for c in elig if c["customer_id"] not in taken]
    pick = [rest[int(i)] for i in rng.choice(len(rest), B["city_changes"] + B["email_changes"], replace=False)]
    city_rows, email_rows = pick[:B["city_changes"]], pick[B["city_changes"]:]
    changed_customers = []
    for c, new in loyalty:
        changed_customers.append(dict(c, loyalty_score=new))
    for c in city_rows:
        changed_customers.append(dict(c, city=str(rng.choice([x for x in C.CITIES if x != c["city"]]))))
    for c in email_rows:
        changed_customers.append(dict(c, email=c["email"].replace("@", ".updated@", 1)))
    changed_customers.sort(key=lambda r: r["customer_id"])

    # --- price changes
    elig_p = [p for p in products if p["product_id"] not in touched(manifest1, "products")]
    picks = [elig_p[int(i)] for i in rng.choice(len(elig_p), B["price_changes"], replace=False)]
    changed_products = []
    for k, p in enumerate(picks):
        factor = 1 + rng.uniform(0.05, 0.15) if k < B["price_up"] else 1 - rng.uniform(0.05, 0.12)
        new_c = max(100, int(round(p["price_c"] * factor)))
        if new_c == p["price_c"]:
            new_c += 1
        changed_products.append(dict(p, price_c=new_c))
    changed_products.sort(key=lambda r: r["product_id"])

    # --- apply the changes, add promotion 9, build the January orders
    new_price = {p["product_id"]: p["price_c"] for p in changed_products}
    products2 = [dict(p, price_c=new_price.get(p["product_id"], p["price_c"])) for p in products]
    pid, cat, disc, s, e = B["new_promotion"]
    new_promo = dict(promotion_id=pid, discount_pct=disc, category=cat, start_date=s, end_date=e)
    promotions2 = state["promotions"] + [new_promo]
    orders2, items2 = build_orders((stream(21), stream(22), stream(23), stream(24)), B["start"], B["end"],
                                   B["n_orders"], len(state["orders"]) + 1, len(state["items"]) + 1,
                                   customers, state["propensity"], products2, state["weight"], promotions2)
    # integrity of the combined state (batch 1 + batch 2, latest version of each changed row)
    new_cust = {c["customer_id"]: c for c in changed_customers}
    combined_customers = [new_cust.get(c["customer_id"], c) for c in customers]
    check_integrity(combined_customers, products2, promotions2, state["orders"] + orders2,
                    state["items"] + items2, "batch 2 combined clean")

    clean = dict(customers=to_strings("customers", changed_customers), products=to_strings("products", changed_products),
                 orders=to_strings("orders", orders2), order_items=to_strings("order_items", items2),
                 promotions=to_strings("promotions", [new_promo]))
    written, manifest = inject_defects(2, clean, stream(25))
    old_c = {c["customer_id"]: c for c in customers}
    meta = dict(batch=2, seed=C.SEED, as_of_date=max(o["order_date"] for o in orders2).isoformat(),
                first_order_id=orders2[0]["order_id"], last_order_id=orders2[-1]["order_id"],
                first_order_item_id=items2[0]["order_item_id"], last_order_item_id=items2[-1]["order_item_id"],
                new_promotion=dict(promotion_id=pid, category=cat, discount_pct=disc,
                                   start_date=s.isoformat(), end_date=e.isoformat()),
                price_changes=[dict(product_id=p["product_id"], old_price=fmt_money(old["price_c"]), new_price=fmt_money(p["price_c"]))
                               for p in changed_products for old in [next(x for x in products if x["product_id"] == p["product_id"])]],
                loyalty_changes=[dict(customer_id=c["customer_id"], old_score=old_c[c["customer_id"]]["loyalty_score"],
                                      new_score=n, old_tier=tier(old_c[c["customer_id"]]["loyalty_score"]), new_tier=tier(n))
                                 for c, n in loyalty],
                city_changes=[dict(customer_id=c["customer_id"], old_city=old_c[c["customer_id"]]["city"], new_city=n["city"])
                              for c in city_rows for n in [new_cust[c["customer_id"]]]],
                email_changes=[dict(customer_id=c["customer_id"], old_email=c["email"], new_email=new_cust[c["customer_id"]]["email"])
                               for c in email_rows])
    meta["tier_crossings"] = sum(1 for x in meta["loyalty_changes"] if x["old_tier"] != x["new_tier"])
    return written, manifest, meta


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description="Generate Retail360 CSV data (seeded, repeatable).")
    ap.add_argument("--batch", type=int, choices=[1, 2], required=True)
    args = ap.parse_args()
    if args.batch == 1:
        _, written, manifest, meta = generate_batch1()
    else:
        written, manifest, meta = generate_batch2()
    folder = write_batch(args.batch, written, manifest, meta)
    print(f"Batch {args.batch} written to {folder}")
    for table in FILES:
        rc = manifest["row_counts"][table]
        print(f"  {table + '.csv':18} clean rows {rc['clean']:>6}   written rows {rc['written']:>6}")
    print(f"  defects injected: {len(manifest['defects'])}")
    for k, v in manifest["counts"].items():
        print(f"    {k:45} {v}")


if __name__ == "__main__":
    main()
