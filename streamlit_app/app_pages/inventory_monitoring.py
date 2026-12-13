import streamlit as st

from common import notes
from common.cached import q
from common.ui import filter_banner, header

f = st.session_state["filters"]
header("Inventory monitoring")
filter_banner(
    applies={"category": "current product category"},
    not_applies={
        "date": "inventory is a point-in-time view",
        "tier": "stock is not related to customers",
        "promotion": "stock is not related to promotions",
    },
)
st.caption(notes.NOTE_INVENTORY)

inv = q("get_inventory_alerts", f.categories)
if inv.empty:
    st.success("No LOW_STOCK or HIGH_DEMAND products in this selection.")
    st.stop()

inv_as_of = inv.iloc[0]["as_of_date"]
low = inv[inv["low_stock_flag"]]
high = inv[inv["high_demand_flag"]]
urgent = inv[inv["low_stock_flag"] & inv["high_demand_flag"]]

c = st.columns(4)
c[0].metric("LOW_STOCK products", len(low))
c[1].metric("HIGH_DEMAND products", len(high))
c[2].metric("Urgent (both)", len(urgent))
c[3].metric("As of", str(inv_as_of))
st.caption("LOW_STOCK: stock below the reorder level. HIGH_DEMAND: units sold in the last 30 days at or above the 95th percentile of all products.")

COLS = {
    "product_id": "ID", "name": "Name", "category": "Category", "stock_quantity": "Stock",
    "reorder_level": "Reorder level", "units_sold_last_30d": "Units last 30 days",
    "est_days_of_stock_left": "Days of stock left",
}


def table(df):
    st.dataframe(
        df[list(COLS)].rename(columns=COLS),
        hide_index=True,
        use_container_width=True,
        column_config={"Days of stock left": st.column_config.NumberColumn(format="%.1f")},
    )


st.subheader("Urgent: low stock and high demand")
if urgent.empty:
    st.success("No product is both LOW_STOCK and HIGH_DEMAND in this selection.")
else:
    st.error("These products are selling fast and are below their reorder level: reorder first.")
    table(urgent)

left, right = st.columns(2)
with left:
    st.subheader("LOW_STOCK alerts")
    table(low)
with right:
    st.subheader("HIGH_DEMAND alerts")
    table(high)
st.caption("Days of stock left = stock / (units sold in the last 30 days / 30). Lowest first.")
