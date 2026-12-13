"""Small UI helpers shared by the pages."""
import streamlit as st

FILTER_LABELS = {
    "date": "Date range",
    "category": "Category",
    "tier": "Loyalty tier",
    "promotion": "Promotion",
}


def header(title: str):
    """Page title plus the as-of date / data range strip (read from the data, never hard-coded)."""
    b = st.session_state["bounds"]
    st.title(title)
    st.caption(
        f"As-of date: **{b['as_of_date']}**  |  Data range: **{b['min_order_date']}** to **{b['max_order_date']}**"
    )


def filter_banner(applies: dict, not_applies: dict):
    """Show which sidebar filters affect this page. Both args map filter key -> short reason."""
    f = st.session_state["filters"]
    shown = {
        "date": f"{f.date_from} to {f.date_to}",
        "category": ", ".join(f.categories) if f.categories else "All",
        "tier": ", ".join(f.tiers) if f.tiers else "All",
        "promotion": st.session_state.get("promotion_label", "All"),
    }
    with st.container(border=True):
        for key, why in applies.items():
            st.markdown(f":green[**Applies**] {FILTER_LABELS[key]} ({shown[key]}) - {why}")
        for key, why in not_applies.items():
            st.markdown(f":gray[**Does not apply**] {FILTER_LABELS[key]} - {why}")


def money(v) -> str:
    return "-" if v is None or v != v else f"{float(v):,.2f}"


def pct(v, digits=2) -> str:
    return "-" if v is None or v != v else f"{float(v) * 100:.{digits}f}%"
