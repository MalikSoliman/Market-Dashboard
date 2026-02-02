from __future__ import annotations
import numpy as np
import pandas as pd

TRADING_DAYS = 252

def daily_returns(close: pd.Series) -> pd.Series:
    return close.pct_change().dropna()

def cumulative_index(returns: pd.Series, start: float = 100.0) -> pd.Series:
    return (1 + returns).cumprod() * start

def annualized_vol(returns: pd.Series) -> float:
    if returns is None or returns.empty:
        return np.nan
    return float(returns.std() * np.sqrt(TRADING_DAYS))

def cagr(close: pd.Series) -> float:
    if close is None or close.dropna().empty:
        return np.nan
    close = close.dropna()
    days = (close.index[-1] - close.index[0]).days
    if days <= 0:
        return np.nan
    years = days / 365.25
    return float((close.iloc[-1] / close.iloc[0]) ** (1 / years) - 1)

def max_drawdown(close: pd.Series) -> float:
    if close is None or close.dropna().empty:
        return np.nan
    close = close.dropna()
    roll_max = close.cummax()
    dd = (close / roll_max) - 1.0
    return float(dd.min())

def period_return(close: pd.Series) -> float:
    if close is None or close.dropna().empty:
        return np.nan
    close = close.dropna()
    return float(close.iloc[-1] / close.iloc[0] - 1)

def day_change(close: pd.Series) -> float:
    if close is None or close.dropna().empty or len(close.dropna()) < 2:
        return np.nan
    c = close.dropna()
    return float(c.iloc[-1] / c.iloc[-2] - 1)

def rolling_vol(returns: pd.Series, window: int = 20) -> pd.Series:
    return returns.rolling(window).std() * np.sqrt(TRADING_DAYS)

def rolling_corr(a: pd.Series, b: pd.Series, window: int = 20) -> pd.Series:
    df = pd.concat([a, b], axis=1).dropna()
    if df.empty:
        return pd.Series(dtype=float)
    return df.iloc[:,0].rolling(window).corr(df.iloc[:,1])

def sharpe(returns: pd.Series, rf: float = 0.0) -> float:
    if returns is None or returns.empty:
        return np.nan
    excess = returns - rf / TRADING_DAYS
    denom = excess.std()
    if denom == 0 or np.isnan(denom):
        return np.nan
    return float((excess.mean() / denom) * np.sqrt(TRADING_DAYS))

def compute_kpis(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {}
    close = df["close"].dropna()
    rets = daily_returns(close)

    k = {
        "last_close": float(close.iloc[-1]) if not close.empty else np.nan,
        "day_change_pct": day_change(close),
        "period_return_pct": period_return(close),
        "ann_vol": annualized_vol(rets),
        "max_drawdown": max_drawdown(close),
        "avg_volume": float(df["volume"].dropna().mean()) if "volume" in df.columns else np.nan,
        "cagr": cagr(close),
        "52w_high": float(close.last("365D").max()) if hasattr(close, "last") and not close.empty else float(close.max()) if not close.empty else np.nan,
        "52w_low": float(close.last("365D").min()) if hasattr(close, "last") and not close.empty else float(close.min()) if not close.empty else np.nan,
    }
    return k

def compute_watchlist_row(df: pd.DataFrame) -> dict:
    if df is None or df.empty:
        return {
            "last": np.nan,
            "day_change_pct": np.nan,
            "period_return_pct": np.nan,
            "volume": np.nan,
            "spark": [],
        }
    close = df["close"].dropna()
    vol = df["volume"].dropna() if "volume" in df.columns else pd.Series(dtype=float)
    spark = close.tail(30).tolist() if len(close) else []
    return {
        "last": float(close.iloc[-1]) if len(close) else np.nan,
        "day_change_pct": day_change(close),
        "period_return_pct": period_return(close),
        "volume": float(vol.iloc[-1]) if len(vol) else np.nan,
        "spark": spark,
    }
