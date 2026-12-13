"""Retail360 dashboard: entry file.

Draws the sidebar filters ONCE, then runs the selected page with st.navigation. Because the widgets
live here (not in the page files), the selections persist when you switch pages.
Page files are in app_pages/ (not pages/), so Streamlit's legacy pages/ auto-discovery is not used.
"""
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from common import data_access as da
from common.cached import q

st.set_page_config(page_title="Retail360 Dashboard", layout="wide")

# ---------------------------------------------------------------- data-driven defaults
bounds_row = q("get_data_bounds").iloc[0]
d_min = pd.to_datetime(bounds_row["min_order_date"]).date()
d_max = pd.to_datetime(bounds_row["max_order_date"]).date()
st.session_state["bounds"] = {
    "min_order_date": d_min,
    "max_order_date": d_max,
    "as_of_date": pd.to_datetime(bounds_row["as_of_date"]).date(),
}
categories = q("get_categories")["category"].tolist()
tier_order = ["Bronze", "Silver", "Gold"]
tiers_found = set(q("get_tiers")["loyalty_tier"])
tier_options = [t for t in tier_order if t in tiers_found] + sorted(tiers_found - set(tier_order))
promos = q("get_promotions")
promo_labels = {int(r.promotion_id): r.promotion_label for r in promos.itertuples()}

if "loaded_at" not in st.session_state:
    st.session_state["loaded_at"] = datetime.now(timezone.utc)

# ---------------------------------------------------------------- sidebar (drawn once)
with st.sidebar:
    st.header("Filters")
    picked = st.date_input("Date range", value=(d_min, d_max), min_value=d_min, max_value=d_max, key="f_date")
    if isinstance(picked, (tuple, list)) and len(picked) == 2:
        date_from, date_to = picked
    else:  # only one end picked so far: use it as a one-day range until the second click
        one = picked[0] if isinstance(picked, (tuple, list)) else picked
        date_from = date_to = one
    sel_categories = st.multiselect("Product category", categories, key="f_category", placeholder="All categories")
    sel_tiers = st.multiselect("Loyalty tier", tier_options, key="f_tier", placeholder="All tiers")
    promo_choice = st.selectbox(
        "Promotion", ["All"] + [promo_labels[k] for k in promo_labels], key="f_promotion"
    )
    promo_id = next((k for k, v in promo_labels.items() if v == promo_choice), None)
    st.caption("Each page says which filters apply to it.")

    st.divider()
    if st.button("Refresh data", help="Clear cached query results and reload from MARTS"):
        st.cache_data.clear()
        st.session_state["loaded_at"] = datetime.now(timezone.utc)
        st.rerun()
    st.caption(f"Page loaded: {st.session_state['loaded_at']:%Y-%m-%d %H:%M:%S} UTC")
    st.caption("Results are cached for 1 hour. Use Refresh data after a new load.")

st.session_state["filters"] = da.Filters(
    date_from=date_from.isoformat(),
    date_to=date_to.isoformat(),
    categories=tuple(sel_categories) or None,
    tiers=tuple(sel_tiers) or None,
    promotion_id=promo_id,
)
st.session_state["promotion_label"] = promo_choice

# ---------------------------------------------------------------- navigation
pages = [
    st.Page("app_pages/customer_360.py", title="Customer 360", default=True),
    st.Page("app_pages/sales_and_revenue.py", title="Sales and revenue"),
    st.Page("app_pages/inventory_monitoring.py", title="Inventory monitoring"),
    st.Page("app_pages/promotion_impact.py", title="Promotion impact"),
]
st.navigation(pages).run()
