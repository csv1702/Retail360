import pandas as pd
import streamlit as st

from common import data_access as da
from common import notes
from common.cached import q
from common.ui import filter_banner, header, money

f = st.session_state["filters"]
header("Customer 360")
filter_banner(
    applies={
        "tier": "limits the customer search, the tier distribution and the top customers",
        "date": "limits the order history table only",
    },
    not_applies={
        "category": "customer values are lifetime values across all products",
        "promotion": "customer values are lifetime values across all orders",
    },
)
st.caption(notes.NOTE_LIFETIME + " " + notes.NOTE_CURRENT_VALUES)

# ---------------------------------------------------------------- overview
st.subheader("Overview")
left, right = st.columns(2)
with left:
    st.markdown("**Customers by loyalty tier**")
    dist = q("get_tier_distribution", f.tiers)
    order = [t for t in ["Bronze", "Silver", "Gold"] if t in set(dist["loyalty_tier"])]
    dist = dist.set_index("loyalty_tier").reindex(order)
    st.bar_chart(dist["customers"], horizontal=False)
    st.dataframe(
        dist.reset_index().rename(columns={"loyalty_tier": "Tier", "customers": "Customers", "total_spend": "Total spend"}),
        hide_index=True,
        use_container_width=True,
    )
with right:
    st.markdown(f"**Top {da.TOP_N} customers by lifetime value**")
    top = q("get_top_customers", f.tiers)
    st.dataframe(
        top.rename(
            columns={
                "customer_id": "ID", "name": "Name", "city": "City", "loyalty_tier": "Tier",
                "order_count": "Orders", "total_spend": "LTV",
            }
        ),
        hide_index=True,
        use_container_width=True,
        column_config={"LTV": st.column_config.NumberColumn(format="%.2f")},
    )

# ---------------------------------------------------------------- picker
st.subheader("Customer lookup")
term = st.text_input("Search by customer id or name (at least 2 characters)", key="c360_term")
customer_id = None
if len(term.strip()) >= 2:
    found = q("search_customers", term, f.tiers)
    if found.empty:
        st.info("No customer matches (check the loyalty tier filter in the sidebar).")
    else:
        if len(found) >= da.CUSTOMER_SEARCH_CAP:
            st.caption(f"Showing the first {da.CUSTOMER_SEARCH_CAP} matches by lifetime value. Type more to narrow.")
        labels = {
            int(r.customer_id): f"{int(r.customer_id)} - {r.name} ({r.loyalty_tier}, {r.city})"
            for r in found.itertuples()
        }
        customer_id = st.selectbox("Customer", list(labels), format_func=labels.get, key="c360_customer")
else:
    st.info("Type a customer id or part of a name to open a customer.")

if customer_id is not None:
    p = q("get_customer_profile", customer_id).iloc[0]
    st.markdown(f"### {p['name']}  (customer {int(p['customer_id'])})")
    st.caption(f"City: {p['city']}  |  Registered: {p['registration_date']}  |  Loyalty score: {int(p['loyalty_score'])}")
    c = st.columns(6)
    c[0].metric("Lifetime value", money(p["total_spend"]))
    c[1].metric("Completed orders", int(p["order_count"]))
    c[2].metric("Average order value", money(p["aov"]))
    c[3].metric("Last purchase", str(p["last_purchase_date"]) if pd.notna(p["last_purchase_date"]) else "-")
    dsl = p["days_since_last_purchase"]
    c[4].metric("Days since last purchase", int(dsl) if pd.notna(dsl) else "-")
    c[5].metric("Loyalty tier", p["loyalty_tier"])

    st.markdown("**Order history** (all statuses, newest first)")
    orders = q("get_customer_orders", customer_id, f.date_from, f.date_to)
    if len(orders) > da.ORDER_HISTORY_CAP:
        st.warning(f"Showing the newest {da.ORDER_HISTORY_CAP} orders only. Narrow the date range to see older ones.")
        orders = orders.head(da.ORDER_HISTORY_CAP)
    if orders.empty:
        st.info("This customer has no orders in the selected date range.")
    else:
        st.dataframe(
            orders.rename(
                columns={
                    "order_id": "Order", "order_date": "Date", "status": "Status", "order_total": "Order total",
                    "item_count": "Lines", "units": "Units", "net_revenue": "Net revenue", "is_repeat_order": "Repeat order",
                }
            ),
            hide_index=True,
            use_container_width=True,
        )
        st.caption("Order total includes every status; Net revenue counts Completed orders only.")
        oid = st.selectbox("Show the items of order", orders["order_id"].astype(int).tolist(), key="c360_order")
        items = q("get_order_items", oid)
        st.dataframe(
            items.rename(
                columns={
                    "order_item_id": "Item", "product_id": "Product", "product_name": "Product name", "category": "Category",
                    "quantity": "Qty", "unit_price": "Unit price", "line_total": "Line total",
                    "promotion_id": "Promotion", "discount_pct": "Discount %",
                }
            ),
            hide_index=True,
            use_container_width=True,
        )
