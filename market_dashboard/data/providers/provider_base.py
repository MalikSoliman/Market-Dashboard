from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
import pandas as pd

@dataclass(frozen=True)
class FetchParams:
    symbol: str
    start: date
    end: date
    interval: str = "1d"

class ProviderError(Exception): ...

class ProviderBase(ABC):
    name: str

    @abstractmethod
    def fetch_ohlcv(self, params: FetchParams) -> pd.DataFrame:
        raise NotImplementedError
