"""Retail360 data generation settings: every knob lives here (data_model.md decisions D1-D13).

Change a value here, re-run generate_data.py and profile_data.py, and the checks tell you
whether the data still meets the assignment targets (requirements section 3).
"""
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------- general
SEED = 360                      # same seed -> byte-identical files
FAKER_LOCALE = "en_IN"          # names and cities (amounts are currency-neutral)
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

# ---------------------------------------------------------------- volumes (D10)
N_CUSTOMERS = 2000
N_PRODUCTS = 200
N_ORDERS = 25000
ITEMS_PER_ORDER_P = [0.30, 0.31, 0.20, 0.11, 0.05, 0.03]   # P(1..6 items), mean 2.39 -> ~60,000 items
ITEMS_TARGET = 60000
QUANTITY_P = [0.60, 0.25, 0.10, 0.05]                      # P(quantity = 1..4)

DATA_START = date(2024, 1, 1)
DATA_END = date(2025, 12, 31)
REG_START = date(2022, 1, 1)                               # earliest customer registration
REG_END = date(2025, 12, 15)                               # latest customer registration
SHARE_REGISTERED_BEFORE_DATA_START = 0.60

CATEGORIES = ["Electronics", "Fashion", "Home", "Beauty", "Sports", "Grocery"]
PRICE_RANGE = {                                            # list price range per category (log-uniform)
    "Electronics": (40, 600), "Fashion": (15, 150), "Home": (20, 300),
    "Beauty": (8, 80), "Sports": (15, 250), "Grocery": (2, 40),
}
NAME_PARTS = {                                             # product name = adjective + noun (8 x 6 = 48 combos each)
    "Electronics": (["Aero", "Nova", "Pulse", "Volt", "Zen", "Apex", "Ultra", "Echo"],
                    ["Headphones", "Speaker", "Smartwatch", "Charger", "Webcam", "Router"]),
    "Fashion": (["Classic", "Urban", "Linen", "Denim", "Silk", "Retro", "Casual", "Festive"],
                ["Shirt", "Jacket", "Kurta", "Sneakers", "Handbag", "Scarf"]),
    "Home": (["Cozy", "Modern", "Oak", "Bamboo", "Ceramic", "Velvet", "Nordic", "Rustic"],
             ["Lamp", "Cushion", "Curtains", "Vase", "Bedsheet", "Shelf"]),
    "Beauty": (["Glow", "Pure", "Rose", "Aloe", "Silk", "Herbal", "Radiant", "Velvet"],
               ["Serum", "Moisturizer", "Lipstick", "Shampoo", "Face Wash", "Sunscreen"]),
    "Sports": (["Pro", "Flex", "Trail", "Swift", "Iron", "Cardio", "Alpine", "Turbo"],
               ["Yoga Mat", "Dumbbells", "Football", "Running Shoes", "Cricket Bat", "Water Bottle"]),
    "Grocery": (["Organic", "Fresh", "Golden", "Whole", "Natural", "Premium", "Farm", "Classic"],
                ["Basmati Rice", "Olive Oil", "Green Tea", "Almonds", "Honey", "Oats"]),
}
CITIES = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Kolkata", "Pune", "Ahmedabad",
          "Jaipur", "Lucknow", "Chandigarh", "Kochi", "Indore", "Nagpur", "Surat"]
CITY_WEIGHTS = [14, 14, 13, 10, 9, 8, 7, 5, 4, 3, 3, 3, 2, 2, 3]   # normalised in code

# ---------------------------------------------------------------- realistic shapes
SPEND_SIGMA = 1.3               # customer "propensity" lognormal sigma (bigger = more skew)
PRODUCT_POPULARITY_SIGMA = 0.5  # spread of normal product popularity
MONTH_WEIGHTS = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 1.0, 6: 1.0, 7: 1.0, 8: 1.0, 9: 1.0,
                 10: 1.4, 11: 1.6, 12: 1.5}                # festive peak October-December
WEEKEND_BOOST = 0.15            # Saturday/Sunday get +15% order weight
STATUS_CANCELLED = 0.065        # exact quota of orders (target band 5-8%)
STATUS_RETURNED = 0.040         # exact quota of orders (target band 3-5%)

N_LOW_STOCK = 10                # products with stock_quantity < reorder_level
N_HOT = 5                       # products with unusually high sales
HOT_WEIGHT = 8.0                # hot products are picked about 8x as often
N_HOT_ALSO_LOW_STOCK = 2        # overlap: hot sellers that are also low on stock

# ---------------------------------------------------------------- promotions (D6, D7)
# (promotion_id, applicable_category, discount_pct, start_date, end_date); windows are 7-14 days,
# same-category windows never overlap. Two sit in the festive season (P4, P7).
PROMOTIONS = [
    (1, "Electronics", 12, date(2024, 2, 12), date(2024, 2, 21)),
    (2, "Fashion",     20, date(2024, 5, 6),  date(2024, 5, 15)),
    (3, "Home",        15, date(2024, 9, 2),  date(2024, 9, 8)),
    (4, "Electronics", 15, date(2024, 11, 8), date(2024, 11, 21)),
    (5, "Beauty",      25, date(2025, 3, 3),  date(2025, 3, 12)),
    (6, "Sports",      18, date(2025, 7, 14), date(2025, 7, 23)),
    (7, "Fashion",     20, date(2025, 10, 20), date(2025, 11, 2)),
    (8, "Grocery",     10, date(2025, 5, 19), date(2025, 5, 28)),
]
PROMO_PICK_WEIGHT = 2.5         # products of the promoted category are picked 2.5x as often in the window
PROMO_QTY_BUMP_P = 0.15         # in a window, 15% of items of that category get quantity +1

# ---------------------------------------------------------------- batch 2 (January 2026)
BATCH2 = dict(
    n_orders=1000, start=date(2026, 1, 1), end=date(2026, 1, 31),
    price_changes=30, price_up=24,              # 24 increases (+5..15%), 6 cuts (-5..12%)
    loyalty_changes=100, loyalty_crossing=36,   # of the 100, 36 deliberately cross a tier boundary
    city_changes=10, email_changes=5,
    new_promotion=(9, "Home", 20, date(2026, 1, 12), date(2026, 1, 21)),
)

# ---------------------------------------------------------------- defects (D13)
DEFECT_RATE = 0.01              # about 1% of rows per defect type per file (minimum 1 row)
DEFECT_PLAN = {
    1: {"customers": ["duplicate_row", "blank_email_on_duplicate", "blank_city"],
        "products": ["duplicate_row", "category_case_padding"],
        "orders": ["duplicate_row", "status_case_padding"],
        "order_items": ["duplicate_row"],
        "promotions": ["duplicate_row", "category_case_padding"]},
    2: {"orders": ["duplicate_row", "status_case_padding"],
        "order_items": ["duplicate_row"]},
}

# ---------------------------------------------------------------- pass/fail targets for profile_data.py
TARGETS = dict(
    top20_share_min=0.60,
    cancelled=(0.05, 0.08), returned=(0.03, 0.05),
    low_stock=(8, 12), high_demand=(5, 15),
    promo_lift_min=0.30,
    gold_share_max=0.15, spearman_min=0.60,
    season_min_ratio=1.25,
    items_tolerance=0.05,
    jan_volume_tolerance=0.20,
    batch2_tier_crossings_min=30,
)
LOYALTY_TIERS = ((70, "Gold"), (40, "Silver"), (0, "Bronze"))   # D2 thresholds
