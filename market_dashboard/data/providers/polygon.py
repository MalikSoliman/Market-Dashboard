from __future__ import annotations
import pandas as pd
import requests
import streamlit as st

from .provider_base import ProviderBase, FetchParams, ProviderError
from ..rate_limit import retry_with_backoff, RetryConfig, RateLimitedError, TransientHTTPError

class PolygonProvider(ProviderBase):
    name = "polygon"

    def __init__(self, timeout_seconds: int, max_retries: int):
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    @staticmethod
    def _get_key() -> str:
        key = st.secrets.get("POLYGON_API_KEY", "")
        if not key:
            raise ProviderError("Missing POLYGON_API_KEY in .streamlit/secrets.toml")
        return key

    def fetch_ohlcv(self, params: FetchParams) -> pd.DataFrame:
        symbol = params.symbol.strip().upper()
        if params.interval.lower() not in ("1d", "day", "1day"):
            raise ProviderError("Only 1D supported right now")

        key = self._get_key()
        url = f"https://api.polygon.io/v2/aggs/ticker/{symbol}/range/1/day/{params.start}/{params.end}"

        def do():
            r = requests.get(
                url,
                params={"adjusted":"true","sort":"asc","limit":50000,"apiKey":key},
                timeout=self.timeout_seconds
            )
            if r.status_code == 429:
                raise RateLimitedError("Rate limit hit (HTTP 429).")
            if r.status_code in (500,502,503,504):
                raise TransientHTTPError(f"Server error {r.status_code}")
            if r.status_code in (401,403):
                raise ProviderError(f"Auth error {r.status_code}: {r.text[:200]}")
            r.raise_for_status()
            js = r.json()

            status = js.get("status")
            if status not in ("OK", "DELAYED"):
                raise ProviderError(f"Polygon status={status}: {js.get('error') or js.get('message') or str(js)[:200]}")

            if js.get("resultsCount", 0) == 0:
                return pd.DataFrame(columns=["open","high","low","close","volume"])

            df = pd.DataFrame(js["results"])
            df["datetime"] = pd.to_datetime(df["t"], unit="ms")
            df = df.set_index("datetime").sort_index()
            df = df.rename(columns={"o":"open","h":"high","l":"low","c":"close","v":"volume"})
            return df[["open","high","low","close","volume"]]

        try:
            return retry_with_backoff(do, RetryConfig(max_retries=self.max_retries))
        except RateLimitedError as e:
            # Convert to ProviderError so app can handle gracefully
            raise ProviderError(str(e)) from e
        except Exception as e:
            raise ProviderError(str(e)) from e
