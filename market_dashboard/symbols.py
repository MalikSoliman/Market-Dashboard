from __future__ import annotations

CRYPTO_ALIASES = {
    "BTC": "X:BTCUSD",
    "BTCUSD": "X:BTCUSD",
    "ETH": "X:ETHUSD",
    "ETHUSD": "X:ETHUSD",
}

def normalize_symbol(s: str) -> str:
    return (s or "").strip().upper()

def to_provider_symbol(user_symbol: str) -> tuple[str, str]:
    """
    Returns (provider_symbol, asset_type)
    asset_type: 'equity' | 'crypto' | 'unknown'
    """
    sym = normalize_symbol(user_symbol)
    if sym in CRYPTO_ALIASES:
        return CRYPTO_ALIASES[sym], "crypto"
    if sym.startswith("X:"):
        return sym, "crypto"
    if sym:
        return sym, "equity"
    return sym, "unknown"
