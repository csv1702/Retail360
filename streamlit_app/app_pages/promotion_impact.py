import streamlit as st

from common import notes
from common.cached import q
from common.ui import filter_banner, header, money

f = st.session_state["filters"]
header("Promotion impact")
filter_banner(
    applies={
        "date": "only chooses which promotions are listed (windows that overlap the range)",
        "category": "the promotion's applicable category",
        "promotion": "shows only that promotion",
    },
    not_applies={"tier": "uplift is computed for the whole category, not per customer tier"},
)
st.info(notes.NOTE_UPLIFT_RANGE)
st.warning(notes.NOTE_SEASONALITY)

up = q("get_promotion_uplift", f)
if up.empty:
    st.warning("No promotion matches the current filters.")
    st.stop()

st.subheader("Uplift by promotion and category")
st.bar_chart(up, x="promotion_label", y="uplift_pct", color="applicable_category", horizontal=False)
st.dataframe(
    up[["promotion_id", "promotion_label", "applicable_category", "discount_pct", "start_date", "end_date",
        "uplift_pct", "uplift_pct_units"]].rename(
        columns={
            "promotion_id": "ID", "promotion_label": "Promotion", "applicable_category": "Category",
            "discount_pct": "Discount %", "start_date": "Start", "end_date": "End",
            "uplift_pct": "Revenue uplift %", "uplift_pct_units": "Units uplift %",
        }
    ),
    hide_index=True,
    use_container_width=True,
    column_config={
        "Revenue uplift %": st.column_config.NumberColumn(format="%.1f"),
        "Units uplift %": st.column_config.NumberColumn(format="%.1f"),
    },
)
by_cat = up.groupby("applicable_category")["uplift_pct"].agg(["count", "mean"]).reset_index()
st.markdown("**By category** (simple average of the uplift of the listed promotions)")
st.dataframe(
    by_cat.rename(columns={"applicable_category": "Category", "count": "Promotions", "mean": "Average revenue uplift %"}),
    hide_index=True,
    use_container_width=True,
    column_config={"Average revenue uplift %": st.column_config.NumberColumn(format="%.1f")},
)

st.subheader("Average daily revenue: during vs outside the promotion")
st.bar_chart(
    up.set_index("promotion_label")[["avg_daily_revenue_during", "avg_daily_revenue_outside"]].rename(
        columns={"avg_daily_revenue_during": "During promotion", "avg_daily_revenue_outside": "Outside any window"}
    ),
    stack=False,
)
st.dataframe(
    up[["promotion_label", "days_during", "revenue_during", "units_during", "days_outside", "revenue_outside", "units_outside"]].rename(
        columns={
            "promotion_label": "Promotion", "days_during": "Days during", "revenue_during": "Revenue during",
            "units_during": "Units during", "days_outside": "Days outside", "revenue_outside": "Revenue outside",
            "units_outside": "Units outside",
        }
    ),
    hide_index=True,
    use_container_width=True,
)
st.caption("Outside = days of the data range that are in no promotion window of the same category.")

st.subheader("Item-level promoted revenue")
st.caption(notes.NOTE_ITEM_LEVEL)
pir = q("get_promoted_item_revenue", f)
if pir.empty:
    st.info("No promoted items for these promotions.")
else:
    labels = up.set_index("promotion_id")["promotion_label"]
    pir["Promotion"] = pir["promotion_id"].map(labels)
    st.dataframe(
        pir[["Promotion", "item_revenue", "item_units", "completed_orders"]].rename(
            columns={"item_revenue": "Item-level net revenue", "item_units": "Item-level units", "completed_orders": "Completed orders"}
        ),
        hide_index=True,
        use_container_width=True,
    )
    st.metric("Item-level net revenue, listed promotions", money(pir["item_revenue"].sum()))
