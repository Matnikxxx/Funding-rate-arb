"""Funding mechanics: sign convention, interval normalisation, linear/inverse payments, settlement eligibility,
settlement schedules and expected cash flows for hedged positions.

Convention (verified per exchange in docs/research/funding_market_mechanics.md; every supported venue uses it):
    rate > 0  -> longs pay shorts
    rate < 0  -> shorts pay longs
Payment to a holder = -sign(position) * notional * rate (positive = received).
"""
from __future__ import annotations

import math

from .models import HOUR_MS


# ---- normalisation -------------------------------------------------------------------------------------------------
def hourly(rate: float, interval_h: float) -> float:
    """Per-interval rate -> per-hour rate. 0.02%/4h and 0.04%/8h are both 0.005%/h."""
    if not interval_h or interval_h <= 0:
        raise ValueError(f"bad funding interval {interval_h!r}")
    return rate / interval_h


def normalise(rate: float, interval_h: float) -> dict:
    h = hourly(rate, interval_h)
    return {"per_interval": rate, "interval_h": interval_h, "hourly": h, "per_8h": h * 8, "daily": h * 24, "apr": h * 24 * 365}


def clamp(rate: float, cap: float | None = None, floor: float | None = None) -> float:
    if cap is not None:
        rate = min(rate, cap)
    if floor is not None:
        rate = max(rate, floor)
    return rate


# ---- payments ------------------------------------------------------------------------------------------------------
def notional(qty: float, price: float, kind: str = "linear", contract_size: float = 1.0) -> float:
    """Position value used for funding.
    linear : qty = base units (already multiplied by contract size) -> quote value = |qty| * price
    inverse: qty = contracts, contract_size = USD face value per contract -> coin value = |qty| * face / price"""
    if kind == "linear":
        return abs(qty) * price
    if kind == "inverse":
        return abs(qty) * contract_size / price
    raise ValueError(f"unknown contract kind {kind!r}")


def payment(qty: float, price: float, rate: float, kind: str = "linear", contract_size: float = 1.0) -> float:
    """Funding cash flow to the holder of a signed position (qty > 0 long, < 0 short). Positive = received.
    Linear pays in the settlement (quote) currency; inverse pays in the base coin."""
    if qty == 0:
        return 0.0
    return -math.copysign(1.0, qty) * notional(qty, price, kind, contract_size) * rate


def payment_usd(qty: float, price: float, rate: float, kind: str = "linear", contract_size: float = 1.0) -> float:
    """payment() expressed in USD (inverse coin payments converted at the same reference price)."""
    p = payment(qty, price, rate, kind, contract_size)
    return p * price if kind == "inverse" else p


# ---- settlement schedule & eligibility -----------------------------------------------------------------------------
def next_settlement(ts: int, interval_h: float, anchor_ms: int = 0) -> int:
    """First settlement strictly after ts on a UTC grid of `interval_h` hours starting at anchor (default 00:00 UTC).
    Use only when the exchange does not publish nextFundingTime; callers must label it RECONSTRUCTED."""
    step = int(interval_h * HOUR_MS)
    return anchor_ms + ((ts - anchor_ms) // step + 1) * step


def settlements_between(start: int, end: int, interval_h: float, first: int | None = None) -> list[int]:
    """Settlement timestamps in (start, end]. `first` = known next settlement (from the exchange), else grid-derived."""
    step = int(interval_h * HOUR_MS)
    t = first if first is not None else next_settlement(start, interval_h)
    while t <= start:
        t += step
    out = []
    while t <= end:
        out.append(t)
        t += step
    return out


def qualifies(open_ts: int, close_ts: int | None, settle_ts: int, buffer_ms: int, receiving: bool) -> bool:
    """Was the position held at settlement? Exchanges pay whoever holds a position AT the settlement timestamp; with
    timestamp precision and processing delays near the boundary we are deliberately asymmetric:
    a RECEIPT is only counted when the position clearly spans the settlement by `buffer_ms` on both sides;
    a PAYMENT is counted whenever the position might have been open at settlement."""
    if receiving:
        return open_ts <= settle_ts - buffer_ms and (close_ts is None or close_ts > settle_ts + buffer_ms)
    return open_ts <= settle_ts + buffer_ms and (close_ts is None or close_ts >= settle_ts - buffer_ms)


# ---- expected economics --------------------------------------------------------------------------------------------
def leg_expected_funding(qty: float, price: float, rate_per_interval: float, interval_h: float, start: int, horizon_h: float,
                         first_settle: int | None = None, kind="linear", contract_size=1.0) -> dict:
    """Expected USD funding for one perp leg over [start, start+horizon] counting the venue's OWN settlement events,
    assuming the per-interval rate stays at `rate_per_interval` (an estimate, never guaranteed)."""
    ts = settlements_between(start, start + int(horizon_h * HOUR_MS), interval_h, first_settle)
    per = payment_usd(qty, price, rate_per_interval, kind, contract_size)
    return {"settlements": len(ts), "per_settlement": per, "total": per * len(ts), "times": ts}


def break_even_settlements(round_trip_cost: float, funding_per_settlement: float) -> float:
    """Settlements needed to recover opening + closing costs. inf when funding does not pay."""
    if funding_per_settlement <= 0:
        return math.inf
    return math.ceil(round_trip_cost / funding_per_settlement - 1e-12)


def break_even_hours(round_trip_cost: float, funding_per_hour: float) -> float:
    return round_trip_cost / funding_per_hour if funding_per_hour > 0 else math.inf
