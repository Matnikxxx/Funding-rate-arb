"""Exchange registry. Every adapter is public market data only."""
from __future__ import annotations

from .binance import Binance
from .bitget import Bitget
from .bybit import Bybit
from .gate import Gate
from .hyperliquid import Hyperliquid
from .kraken import Kraken
from .kucoin import KuCoin
from .okx import OKX

ADAPTERS = {c.name: c for c in (Binance, Bybit, OKX, Hyperliquid, Gate, Bitget, KuCoin, Kraken)}

_POOL: dict = {}


def get(name: str):
    if name not in ADAPTERS:
        raise KeyError(f"unknown exchange {name!r}; known: {sorted(ADAPTERS)}")
    if name not in _POOL:
        _POOL[name] = ADAPTERS[name]()
    return _POOL[name]


def fees(name: str, cfg: dict | None = None) -> dict:
    """Fee schedule with config overrides: {'perp': {maker,taker}, 'spot': {maker,taker}}."""
    a = ADAPTERS.get(name)
    base_perp = a.perp_fees if a else {"maker": 0.0002, "taker": 0.0005}     # unknown venue (tests): generic schedule
    base_spot = (a.spot_fees if a else None) or {"maker": 0.001, "taker": 0.001}
    o = ((cfg or {}).get("fees") or {}).get(name, {})
    return {"perp": {**base_perp, **o.get("perp", {})}, "spot": {**base_spot, **o.get("spot", {})}}
