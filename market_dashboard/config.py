from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class AppConfig:
    # Provider
    provider_name: str = "polygon"

    # Caching
    cache_ttl_minutes: int = 30

    # HTTP behavior
    http_timeout_seconds: int = 12
    max_retries: int = 4

    # App defaults
    default_symbol: str = "AAPL"
    default_benchmark: str = "SPY"
