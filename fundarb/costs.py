"""Execution cost model shared by the scanner, backtester and paper engine (one source of truth).
cost of a market order of `notional` USD on one leg =
    fee (taker unless use_maker)  +  half spread  +  impact  +  latency drift allowance
impact = impact_bps_per_pct_of_hourly_volume * (notional / hourly_volume * 100)  (linear square-root-free model; an
assumption, stated in BACKTESTING_GUIDE.md). Where an order book is available the paper engine walks it instead."""
from __future__ import annotations

import math

from . import exchanges
from .config import per_asset


def fee_rate(cfg, exchange, market, maker=None) -> float:
    f = exchanges.fees(exchange, cfg)[market]
    use_maker = cfg["costs"].get("use_maker", False) if maker is None else maker
    return f["maker" if use_maker else "taker"]


def half_spread_bps(cfg, asset, observed_bps=None) -> float:
    if observed_bps is not None and observed_bps > 0:
        return observed_bps / 2
    return per_asset(cfg["costs"]["default_half_spread_bps"], asset)


def impact_bps(cfg, notional, hourly_volume_usd) -> float:
    if not hourly_volume_usd or hourly_volume_usd <= 0:
        return cfg["costs"]["impact_bps_per_pct_of_hourly_volume"] * 5      # unknown liquidity: penalise as 5% of volume
    return cfg["costs"]["impact_bps_per_pct_of_hourly_volume"] * notional / hourly_volume_usd * 100


def latency_bps(cfg, hourly_vol) -> float:
    """Adverse drift during `latency_ms` = latency_vol_multiple * sigma_hourly * sqrt(latency fraction of an hour)."""
    if not hourly_vol:
        return 0.0
    return cfg["costs"]["latency_vol_multiple"] * hourly_vol * math.sqrt(cfg["costs"]["latency_ms"] / 3.6e6) * 1e4


def leg_cost(cfg, exchange, market, asset, notional, hourly_volume_usd=None, observed_spread_bps=None, hourly_vol=None) -> dict:
    fee = fee_rate(cfg, exchange, market) * notional
    slip_bps = half_spread_bps(cfg, asset, observed_spread_bps) + impact_bps(cfg, notional, hourly_volume_usd) + latency_bps(cfg, hourly_vol)
    return {"fee": fee, "slippage": slip_bps / 1e4 * notional, "slip_bps": slip_bps}


def borrow_cost(cfg, asset, notional, hours) -> float:
    return per_asset(cfg["borrow"]["apr"], asset) * notional * hours / 8760


def borrow_available(cfg, asset) -> bool:
    return bool(per_asset(cfg["borrow"]["available"], asset))


def mmr(cfg, notional, asset="BTC") -> float:
    """Maintenance margin rate from the configured tier table (alts use a multiplier: thinner books, stricter tiers)."""
    m = cfg["margin"]
    for cap, r in m["mmr_tiers"]:
        if notional <= cap:
            return r * (1 if asset in ("BTC", "ETH") else m.get("alt_mmr_multiplier", 1))
    return m["mmr_tiers"][-1][1]


def liquidation_move(leverage, maint_rate) -> float:
    """Approximate adverse price move (fraction) that liquidates an isolated position opened at `leverage`:
    long: P_liq = P0 * (1 - 1/L) / (1 - mmr); short: P_liq = P0 * (1 + 1/L) / (1 + mmr). Returns the smaller distance."""
    long_d = 1 - (1 - 1 / leverage) / (1 - maint_rate)
    short_d = (1 + 1 / leverage) / (1 + maint_rate) - 1
    return min(long_d, short_d)
