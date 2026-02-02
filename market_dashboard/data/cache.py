from __future__ import annotations
import streamlit as st

def cached_df(ttl_seconds: int):
    return st.cache_data(ttl=ttl_seconds, show_spinner=False)
