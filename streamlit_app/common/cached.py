"""Cache wrapper: the only place that touches Streamlit caching and the Snowflake session.

One cached dispatcher keeps the cache key = (query name, arguments). The session is created
inside the cached function, so it is never part of the key. TTL 1 hour; the Refresh data button
clears everything with st.cache_data.clear().
"""
import streamlit as st
from snowflake.snowpark.context import get_active_session

from common import data_access as da

TTL_SECONDS = 3600


@st.cache_data(ttl=TTL_SECONDS, show_spinner=False)
def _cached(name: str, args: tuple):
    if name not in da.QUERY_FUNCTIONS:
        raise ValueError(f"unknown query {name}")
    return getattr(da, name)(get_active_session(), *args)


def q(name: str, *args):
    """q('get_sales_kpis', filters) -> DataFrame. Arguments must be hashable (tuples, not lists)."""
    return _cached(name, args)
