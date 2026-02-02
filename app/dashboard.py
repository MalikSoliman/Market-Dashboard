from __future__ import annotations

import time
from datetime import date, timedelta, datetime
import numpy as np
import pandas as pd
import streamlit as st

from market_dashboard.config import AppConfig
from market_dashboard.symbols import normalize_symbol, to_provider_symbol
from market_dashboard.data.cache import cached_df
from market_dashboard.data.providers.provider_base import FetchParams, ProviderError
from market_dashboard.data.providers.provider_factory import get_provider

from market_dashboard.metrics import (
    daily_returns,
    cumulative_index,
    compute_kpis,
    rolling_vol,
    rolling_corr,
    sharpe,
    max_drawdown,
    period_return,
)
from market_dashboard.plotting import (
    candlestick_with_volume,
    line_chart,
    histogram,
    correlation_heatmap,
)

# ---------------- Page setup ----------------
st.set_page_config(page_title="Market Dashboard", layout="wide")

st.markdown(
    """
<style>
.block-container { padding-top: 1.25rem; padding-bottom: 2.5rem; max-width: 1450px; }
section[data-testid="stSidebar"] { width: 360px !important; }
hr { border: 0; height: 1px; background: #1f2937; margin: 1.2rem 0; }
.small { color:#9ca3af; font-size:0.92rem; line-height:1.45; }
.chip {
  display:inline-block; padding:0.35rem 0.75rem; border-radius:999px;
  background:#0f172a; color:#e5e7eb; font-size:0.85rem; margin-right:0.45rem;
  border: 1px solid #1f2937;
}
.card { background:#0b1220; padding: 1.0rem; border-radius: 16px; border: 1px solid #1f2937; }
.cardTitle { color:#9ca3af; font-size:0.90rem; }
.cardValue { font-size:1.35rem; font-weight:800; margin-top:0.25rem; }
.cardSub { color:#9ca3af; font-size:0.90rem; margin-top:0.35rem; }
.sectionTitle { font-size: 1.15rem; font-weight: 750; margin-top: 0.25rem; }
.sectionSub { color:#9ca3af; font-size:0.95rem; margin-top: 0.15rem; }
</style>
""",
    unsafe_allow_html=True,
)

cfg = AppConfig()
provider = get_provider(cfg)
ttl_seconds = cfg.cache_ttl_minutes * 60

# ---------------- Helpers ----------------
def preset_to_range(p: str):
    today = date.today()
    if p == "1M": return today - timedelta(days=30), today
    if p == "3M": return today - timedelta(days=90), today
    if p == "6M": return today - timedelta(days=180), today
    if p == "YTD": return date(today.year, 1, 1), today
    if p == "1Y": return today - timedelta(days=365), today
    if p == "5Y": return today - timedelta(days=365 * 5), today
    return today - timedelta(days=30), today

@cached_df(ttl_seconds=ttl_seconds)
def load_ohlcv(provider_symbol: str, start: date, end: date, interval: str = "1d") -> pd.DataFrame:
    return provider.fetch_ohlcv(FetchParams(symbol=provider_symbol, start=start, end=end, interval=interval))

def fmt_num(x: float) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:,.2f}"

def fmt_pct(x: float) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return f"{x*100:+.2f}%"

def card(label: str, value: str, sub: str = ""):
    st.markdown(
        f"""
<div class="card">
  <div class="cardTitle">{label}</div>
  <div class="cardValue">{value}</div>
  <div class="cardSub">{sub}</div>
</div>
""",
        unsafe_allow_html=True,
    )

def safe_fetch_symbol(sym: str, start: date, end: date) -> pd.DataFrame:
    sym = normalize_symbol(sym)
    if not sym:
        return pd.DataFrame()
    psym, _atype = to_provider_symbol(sym)
    try:
        return load_ohlcv(psym, start, end, "1d")
    except ProviderError:
        return pd.DataFrame()
    except Exception:
        return pd.DataFrame()

# ---------------- Session state ----------------
if "watchlist" not in st.session_state:
    st.session_state.watchlist = ["AAPL", "MSFT", "GOOGL", "SPY", "BTC"]
if "active_symbol" not in st.session_state:
    st.session_state.active_symbol = cfg.default_symbol
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = None
if "fetched" not in st.session_state:
    st.session_state.fetched = False
if "last_fetch_epoch" not in st.session_state:
    st.session_state.last_fetch_epoch = 0.0

# ---------------- Header ----------------
st.title("Market Dashboard")
st.markdown(
    f'<span class="chip">Provider: {provider.name}</span>'
    f'<span class="chip">Mode: Live (provider may be delayed)</span>'
    f'<span class="chip">Cache TTL: {cfg.cache_ttl_minutes}m</span>'
    f'<span class="chip">Last refresh: {st.session_state.last_refresh or "—"}</span>',
    unsafe_allow_html=True,
)

with st.expander("How to use this dashboard", expanded=False):
    st.markdown(
        """
- Pick a symbol (example: AAPL) and a date range
- Click Fetch Data
- Start in Overview:
  - Key metrics at the top
  - Price chart (candles) below
  - Performance chart compares the asset to benchmark and peers

Definitions:
- Day change: last close vs previous close
- Period return: start of selected range to now
- Volatility: how much prices typically swing (risk proxy)
- Max drawdown: worst drop from a peak during the period
"""
    )

st.markdown("<hr>", unsafe_allow_html=True)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("Controls")

    active_user = st.text_input("Active symbol", value=st.session_state.active_symbol, help="Examples: AAPL, MSFT, SPY, BTC")
    active_user = normalize_symbol(active_user)
    if active_user:
        st.session_state.active_symbol = active_user

    preset = st.selectbox("Date range", ["1M","3M","6M","YTD","1Y","5Y"], index=0)
    start, end = preset_to_range(preset)

    benchmark_on = st.toggle("Benchmark", value=True, help="Adds SPY as a comparison in the performance chart.")
    bench_user = normalize_symbol(st.text_input("Benchmark symbol", value=cfg.default_benchmark))

    peers_user = st.text_input("Peers (comma-separated)", value="MSFT, GOOGL", help="Keep to a few symbols for readability.")
    peers = [normalize_symbol(x) for x in peers_user.split(",") if normalize_symbol(x)]
    peers = peers[:4]

    st.markdown("<hr>", unsafe_allow_html=True)
    st.subheader("Fetch")

    cooldown_seconds = 10
    now = time.time()
    remaining = int(max(0, cooldown_seconds - (now - st.session_state.last_fetch_epoch)))
    if remaining > 0:
        st.caption(f"Fetch cooldown: {remaining}s")

    fetch = st.button("Fetch Data", type="primary", use_container_width=True, disabled=(remaining > 0))

    st.markdown("<hr>", unsafe_allow_html=True)
    st.subheader("Watchlist")

    add_sym = normalize_symbol(st.text_input("Add to watchlist", value=""))
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Add", use_container_width=True):
            if add_sym and add_sym not in st.session_state.watchlist:
                st.session_state.watchlist.insert(0, add_sym)
                st.session_state.active_symbol = add_sym
    with c2:
        if st.button("Remove active", use_container_width=True):
            a = st.session_state.active_symbol
            if a in st.session_state.watchlist and len(st.session_state.watchlist) > 1:
                st.session_state.watchlist = [s for s in st.session_state.watchlist if s != a]
                st.session_state.active_symbol = st.session_state.watchlist[0]

    for s in st.session_state.watchlist[:8]:
        if st.button(s, use_container_width=True):
            st.session_state.active_symbol = s

# ---------------- Fetch data (safe and minimal) ----------------
data_map: dict[str, pd.DataFrame] = {}

symbols_needed = [st.session_state.active_symbol]
if benchmark_on and bench_user:
    symbols_needed.append(bench_user)
symbols_needed += peers
symbols_needed = list(dict.fromkeys([s for s in symbols_needed if s]))

if fetch:
    st.session_state.last_fetch_epoch = time.time()
    with st.spinner("Fetching data..."):
        for s in symbols_needed:
            data_map[s] = safe_fetch_symbol(s, start, end)
    st.session_state.last_refresh = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.fetched = True

if not st.session_state.fetched:
    st.info("Click Fetch Data to load market data.")
    st.stop()

# Always ensure active is present
if st.session_state.active_symbol not in data_map or data_map[st.session_state.active_symbol].empty:
    data_map[st.session_state.active_symbol] = safe_fetch_symbol(st.session_state.active_symbol, start, end)

df_active = data_map.get(st.session_state.active_symbol, pd.DataFrame())
df_bench = data_map.get(bench_user, pd.DataFrame()) if benchmark_on else pd.DataFrame()

# ---------------- Workspace (compact, not blank) ----------------
st.markdown('<div class="sectionTitle">Workspace</div>', unsafe_allow_html=True)
st.markdown('<div class="sectionSub">Active symbol and a small watchlist snapshot.</div>', unsafe_allow_html=True)

ws_left, ws_right = st.columns([1.15, 1.85], gap="large")

_, active_type = to_provider_symbol(st.session_state.active_symbol)

with ws_left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(f"Active: `{st.session_state.active_symbol}`")
    st.markdown(f'<span class="chip">Detected: {active_type}</span>', unsafe_allow_html=True)
    st.markdown(f'<div class="small" style="margin-top:0.6rem">Date range: <b>{start}</b> to <b>{end}</b></div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

with ws_right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("Watchlist snapshot")
    st.markdown("<div class='small'>This is a small preview. It fetches only a few symbols to stay rate-limit safe.</div>", unsafe_allow_html=True)
    st.markdown("<hr>", unsafe_allow_html=True)

    shown = 0
    for s in st.session_state.watchlist[:4]:
        df = data_map.get(s, pd.DataFrame())
        if df.empty:
            df = safe_fetch_symbol(s, start, end)

        if df.empty:
            continue

        close = df["close"].dropna()
        if len(close) < 2:
            continue

        last = float(close.iloc[-1])
        day = float(close.iloc[-1] / close.iloc[-2] - 1)

        r = st.columns([1.2, 1.0, 1.0, 3.2], gap="large")
        r[0].markdown(f"**{s}**")
        r[1].markdown(fmt_num(last))
        r[2].markdown(fmt_pct(day))
        r[3].line_chart(close.tail(30), height=90)

        shown += 1

    if shown == 0:
        st.caption("No watchlist data available for this range. Try a shorter range.")

    st.markdown("</div>", unsafe_allow_html=True)

st.markdown("<hr>", unsafe_allow_html=True)

# ---------------- Tabs (kept minimal and clear) ----------------
tabs = st.tabs(["Overview", "Compare", "Portfolio", "Data"])

# ========== OVERVIEW ==========
with tabs[0]:
    if df_active.empty:
        st.warning("No data for the active symbol. Try a different symbol or shorter range.")
        st.stop()

    k = compute_kpis(df_active)

    st.markdown('<div class="sectionTitle">Overview</div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionSub">Key metrics and a readable price chart.</div>', unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4, gap="large")
    with c1: card("Last close", fmt_num(k.get("last_close", np.nan)), "Most recent close price.")
    with c2: card("Day change", fmt_pct(k.get("day_change_pct", np.nan)), "Last close vs previous close.")
    with c3: card("Period return", fmt_pct(k.get("period_return_pct", np.nan)), "Start of range to now.")
    with c4: card("Max drawdown", fmt_pct(k.get("max_drawdown", np.nan)), "Worst drop from peak in range.")

    st.markdown('<div class="sectionTitle" style="margin-top:1.0rem;">Price chart</div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionSub">Candles show open/high/low/close. Volume is shown below the price.</div>', unsafe_allow_html=True)

    fig = candlestick_with_volume(df_active, title=f"{st.session_state.active_symbol} price")
    st.plotly_chart(fig, use_container_width=True)

    # Separate performance chart (no overlay on candles)
    st.markdown('<div class="sectionTitle" style="margin-top:1.0rem;">Performance comparison</div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionSub">Normalized to start at 100 so direction is easy to compare.</div>', unsafe_allow_html=True)

    series_dict = {}
    s_close = df_active["close"].dropna()
    if len(s_close) >= 2:
        series_dict[st.session_state.active_symbol] = (s_close / s_close.iloc[0]) * 100

    if benchmark_on and not df_bench.empty:
        b_close = df_bench["close"].dropna()
        if len(b_close) >= 2:
            series_dict[bench_user] = (b_close / b_close.iloc[0]) * 100

    for p in peers:
        dfp = data_map.get(p, pd.DataFrame())
        if dfp.empty:
            dfp = safe_fetch_symbol(p, start, end)
        if dfp.empty:
            continue
        pc = dfp["close"].dropna()
        if len(pc) >= 2:
            series_dict[p] = (pc / pc.iloc[0]) * 100

    pfig = line_chart(series_dict, title="Normalized performance (start=100)", ytitle="Index")
    st.plotly_chart(pfig, use_container_width=True)

# ========== COMPARE ==========
with tabs[1]:
    st.markdown('<div class="sectionTitle">Compare</div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionSub">Correlation and return/risk table across selected symbols.</div>', unsafe_allow_html=True)

    compare_syms = [st.session_state.active_symbol]
    if benchmark_on and bench_user:
        compare_syms.append(bench_user)
    compare_syms += peers
    compare_syms = list(dict.fromkeys([s for s in compare_syms if s]))

    closes = {}
    for s in compare_syms:
        df = data_map.get(s, pd.DataFrame())
        if df.empty:
            df = safe_fetch_symbol(s, start, end)
        if df.empty:
            continue
        closes[s] = df["close"].dropna()

    if len(closes) < 2:
        st.warning("Need at least two symbols with data to compare.")
    else:
        ret_df = pd.concat({k: daily_returns(v) for k, v in closes.items()}, axis=1).dropna()
        corr = ret_df.corr()

        rows = []
        for s, c in closes.items():
            r = daily_returns(c)
            rows.append({
                "symbol": s,
                "period_return": period_return(c),
                "ann_vol": float(r.std() * np.sqrt(252)) if not r.empty else np.nan,
                "max_drawdown": max_drawdown(c),
                "corr_vs_active": corr.loc[s, st.session_state.active_symbol] if st.session_state.active_symbol in corr.columns else np.nan,
            })

        mt = pd.DataFrame(rows).set_index("symbol")
        st.dataframe(
            mt.style.format({
                "period_return": "{:.2%}",
                "ann_vol": "{:.2%}",
                "max_drawdown": "{:.2%}",
                "corr_vs_active": "{:.2f}",
            }),
            use_container_width=True,
        )

        hm = correlation_heatmap(corr, title="Correlation (daily returns)")
        st.plotly_chart(hm, use_container_width=True)

# ========== PORTFOLIO ==========
with tabs[2]:
    st.markdown('<div class="sectionTitle">Portfolio</div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionSub">Enter symbols and weights. This computes portfolio performance and risk.</div>', unsafe_allow_html=True)

    default_port = pd.DataFrame({
        "symbol": ["AAPL", "MSFT", "GOOGL", "SPY"],
        "weight": [0.30, 0.25, 0.20, 0.25],
    })

    port = st.data_editor(
        st.session_state.get("portfolio_df", default_port),
        use_container_width=True,
        num_rows="dynamic",
        key="portfolio_editor",
    )
    st.session_state["portfolio_df"] = port

    port = port.copy()
    port["symbol"] = port["symbol"].astype(str).map(normalize_symbol)
    port["weight"] = pd.to_numeric(port["weight"], errors="coerce").fillna(0.0)

    total_w = port["weight"].sum()
    if total_w <= 0:
        st.warning("Weights sum to 0. Enter positive weights.")
    else:
        port["weight"] = port["weight"] / total_w

        rets = []
        used = []
        for _, row in port.iterrows():
            s = row["symbol"]
            w = row["weight"]
            df = safe_fetch_symbol(s, start, end)
            if df.empty:
                continue
            r = daily_returns(df["close"].dropna()) * w
            rets.append(r.rename(s))
            used.append(s)

        if not rets:
            st.warning("No portfolio symbols have data in the current range.")
        else:
            ret_df = pd.concat(rets, axis=1).dropna()
            port_ret = ret_df.sum(axis=1)
            port_cum = cumulative_index(port_ret, start=100)

            port_sh = sharpe(port_ret, rf=0.0)
            port_vol = float(port_ret.std() * np.sqrt(252))

            c1, c2, c3, c4 = st.columns(4, gap="large")
            with c1: card("Sharpe (rf=0)", f"{port_sh:.2f}" if not np.isnan(port_sh) else "—", "Return per unit of risk.")
            with c2: card("Annualized vol", f"{port_vol*100:.2f}%", "Higher means more swings.")
            with c3: card("Symbols used", str(len(used)), "Symbols with data loaded.")
            with c4: card("Period return", fmt_pct(port_cum.iloc[-1] / port_cum.iloc[0] - 1), "Start of range to now.")

            pfig = line_chart({"Portfolio": port_cum}, title="Portfolio performance (start=100)", ytitle="Index")
            st.plotly_chart(pfig, use_container_width=True)

# ========== DATA ==========
with tabs[3]:
    st.markdown('<div class="sectionTitle">Data</div>', unsafe_allow_html=True)
    st.markdown('<div class="sectionSub">Raw OHLCV tables and downloads.</div>', unsafe_allow_html=True)

    for s in symbols_needed:
        df = data_map.get(s, pd.DataFrame())
        if df.empty:
            df = safe_fetch_symbol(s, start, end)
        st.markdown(f"### {s}")
        if df.empty:
            st.caption("No data.")
            continue
        st.dataframe(df, use_container_width=True, height=320)
        csv = df.to_csv().encode("utf-8")
        st.download_button(f"Download {s} CSV", data=csv, file_name=f"{s}_ohlcv.csv", mime="text/csv")
