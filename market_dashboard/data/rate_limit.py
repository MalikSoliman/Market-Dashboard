from __future__ import annotations
import time, random
from dataclasses import dataclass
from typing import Callable, TypeVar

T = TypeVar("T")

@dataclass
class RetryConfig:
    max_retries: int = 4
    base_delay: float = 1.0
    max_delay: float = 12.0
    jitter: float = 0.25

class TransientHTTPError(Exception): ...
class RateLimitedError(Exception): ...

def retry_with_backoff(fn: Callable[[], T], cfg: RetryConfig) -> T:
    delay = cfg.base_delay
    last_exc: Exception | None = None
    for _ in range(cfg.max_retries):
        try:
            return fn()
        except (RateLimitedError, TransientHTTPError) as e:
            last_exc = e
            sleep_for = min(cfg.max_delay, delay) * (1 + random.uniform(-cfg.jitter, cfg.jitter))
            time.sleep(max(0.0, sleep_for))
            delay *= 2
    raise last_exc if last_exc else RuntimeError("Retry failed")
