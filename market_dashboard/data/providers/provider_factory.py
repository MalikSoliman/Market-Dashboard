from __future__ import annotations
from market_dashboard.config import AppConfig
from .polygon import PolygonProvider

def get_provider(cfg: AppConfig):
    if cfg.provider_name == "polygon":
        return PolygonProvider(cfg.http_timeout_seconds, cfg.max_retries)
    raise ValueError("Unknown provider")
