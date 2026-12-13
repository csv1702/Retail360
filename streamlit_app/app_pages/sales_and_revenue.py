import streamlit as st

from common import notes
from common.cached import q
from common.ui import filter_banner, header, money, pct

f = st.session_state["filters"]
header("Sales and revenue")
filter_banner(
    applies={
        "date": "order date",
        "category": "charts and top products use only items of the chosen categories; KPIs count orders that contain one",
        "tier": "current loyalty tier of the customer",
        "promotion": "items tagged with the chosen promotion; KPIs count orders that contain one",
    },
    not_applies={},
)
st.caption(notes.NOTE_NET_REVENUE + " " + notes.NOTE_CURRENT_VALUES)

k = q("get_sales_kpis", f).iloc[0]
rr = q("get_overall_repeat_rate", f.tiers).iloc[0]
if int(k["total_orders"]) == 0:
    st.warning("No orders match the current filters.")
    st.stop()

c = st.columns(6)
c[0].metric("Net revenue", money(k["net_revenue"]))
c[1].metric("Completed orders", f"{int(k['completed_orders']):,}")
c[2].metric("Average order value", money(k["aov"]))
c[3].metric("Cancellation rate", pct(k["cancellation_rate"]))
c[4].metric("Return rate", pct(k["return_rate"]))
c[5].metric("Repeat purchase rate", pct(rr["repeat_rate"], 1))
st.caption(
    f"Orders in selection: {int(k['total_orders']):,} (cancelled {int(k['cancelled_orders']):,}, returned {int(k['returned_orders']):,}). "
    f"Repeat purchase rate = customers with 2+ completed orders / customers with 1+ "
    f"({int(rr['repeat_customers']):,} / {int(rr['customers_with_order']):,}); it is a lifetime figure, so only the tier filter changes it. "
    f"Customer-months with a repeat order in the date range: {int(k['repeat_customer_months']):,}."
)
if f.categories or f.promotion_id is not None:
    st.info(
        "With a category or promotion filter, the KPIs above count whole orders that contain a matching item, "
        "while the charts below count only the matching items, so the totals differ by design."
    )

st.subheader("Revenue trend by category and month")
rev = q("get_revenue_by_category_month", f)
if rev.empty:
    st.info("No revenue in this selection.")
else:
    rev["month"] = rev["order_month"].astype(str).str[:7]
    st.bar_chart(rev.pivot_table(index="month", columns="category", values="net_revenue", aggfunc="sum").fillna(0))

left, right = st.columns(2)
with left:
    st.subheader("Top products by units")
    tu = q("get_top_products", f, "units")
    tu["label"] = tu["product_id"].astype(int).astype(str) + " " + tu["name"]
    st.bar_chart(tu.set_index("label")["units_sold"], horizontal=True)
    st.dataframe(
        tu.drop(columns="label").rename(columns={"product_id": "ID", "name": "Name", "category": "Category", "units_sold": "Units", "net_revenue": "Net revenue"}),
        hide_index=True, use_container_width=True,
    )
with right:
    st.subheader("Top products by revenue")
    tr = q("get_top_products", f, "revenue")
    tr["label"] = tr["product_id"].astype(int).astype(str) + " " + tr["name"]
    st.bar_chart(tr.set_index("label")["net_revenue"], horizontal=True)
    st.dataframe(
        tr.drop(columns="label").rename(columns={"product_id": "ID", "name": "Name", "category": "Category", "units_sold": "Units", "net_revenue": "Net revenue"}),
        hide_index=True, use_container_width=True,
    )

st.subheader("Monthly order volume")
vol = q("get_monthly_order_volume", f)
vol["month"] = vol["order_month"].astype(str).str[:7]
st.bar_chart(vol.set_index("month")[["completed", "cancelled", "returned"]])
st.caption(
    "All order statuses are counted. Repeat orders (a completed order that is not the customer's first) "
    f"in this selection: {int(vol['repeat_orders'].sum()):,}."
)
