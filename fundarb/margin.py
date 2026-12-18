"""Margin and liquidation engine. Each exchange account is modelled independently: a profit on one venue cannot
cover a loss on another without a (delayed, costly) transfer. A delta-neutral pair can still be liquidated on one leg.

Isolated mode: each perp leg (and margin-borrowed spot short) has its own posted margin; funding is credited/debited to
that margin. Liquidation when margin + uPnL <= MMR * notional, checked at the intra-bar WORST price (low for longs,
high for shorts). Liquidation price for a signed qty q, entry e, margin M, maintenance rate m:
        P_liq = (q*e - M) / (q * (1 - m*sign(q)))
On liquidation the leg is closed at P_liq and a liquidation fee (fraction of notional) is taken from what is left; in
isolated mode the loss cannot exceed the posted margin.
Cross mode: all perp legs on one exchange share the account, and spot holdings on that exchange count as collateral
after a haircut; breach liquidates every perp leg on that exchange."""
from __future__ import annotations

import math

from . import costs
from .positions import Leg


def maint_rate(cfg, leg: Leg, price) -> float:
    return costs.mmr(cfg, abs(leg.qty) * price, leg.asset)


def liq_price(leg: Leg, m: float) -> float | None:
    q = leg.qty
    if q == 0:
        return None
    p = (q * leg.entry_fill - leg.margin) / (q * (1 - m * math.copysign(1, q)))
    return p if p > 0 else None


def margin_ratio(cfg, leg: Leg, price) -> float:
    """(margin + uPnL) / maintenance requirement. < 1 means liquidation."""
    req = maint_rate(cfg, leg, price) * abs(leg.qty) * price
    return (leg.margin + leg.upnl(price)) / req if req > 0 else math.inf


def needs_margin(leg: Leg) -> bool:
    return leg.market == "perp" or (leg.market == "spot" and leg.qty < 0)


def check_isolated(cfg, leg: Leg, low, high):
    """Returns the liquidation price if the bar's worst price breaches maintenance, else None."""
    if not needs_margin(leg) or not leg.open:
        return None
    worst = low if leg.qty > 0 else high
    m = maint_rate(cfg, leg, worst)
    if leg.margin + leg.upnl(worst) > m * abs(leg.qty) * worst:
        return None
    p = liq_price(leg, m)
    if p is None:
        return worst
    return min(max(p, low), high)


def liquidate(cfg, leg: Leg, price, ts) -> float:
    """Close the leg at `price`. Returns cash returned to the strategy (never negative in isolated mode)."""
    fee = cfg["margin"]["liquidation_fee"] * abs(leg.qty) * price
    remaining = leg.margin + leg.upnl(price) - fee
    leg.liquidated, leg.exit_fill, leg.exit_mid, leg.close_ts = True, price, price, ts
    # The price move up to the liquidation price is basis P&L; the liquidation fee is a loss. In isolated mode a loss
    # beyond the posted margin (gap through the bankruptcy price) is absorbed by the exchange, so it reduces the loss.
    leg.liquidation_loss = fee - max(-remaining, 0.0)
    return max(remaining, 0.0)


def check_cross(cfg, legs: list[Leg], worst_prices: dict, spot_values: float) -> bool:
    """Account-level check for one exchange. worst_prices: id(leg) -> worst price. True = account liquidated."""
    perps = [l for l in legs if l.open and needs_margin(l)]
    if not perps:
        return False
    eq = sum(l.margin + l.upnl(worst_prices[id(l)]) for l in perps) + spot_values * (1 - cfg["margin"]["spot_collateral_haircut"])
    req = sum(maint_rate(cfg, l, worst_prices[id(l)]) * abs(l.qty) * worst_prices[id(l)] for l in perps)
    return eq <= req


def topup_amount(cfg, leg: Leg, price) -> float:
    """Collateral needed to bring the margin ratio back to the target (0 if above the trigger)."""
    mr = margin_ratio(cfg, leg, price)
    m = cfg["margin"]
    if mr >= m["topup_trigger_ratio"]:
        return 0.0
    req = maint_rate(cfg, leg, price) * abs(leg.qty) * price
    return max(0.0, m["topup_target_ratio"] * req - (leg.margin + leg.upnl(price)))


# ---- stress testing ----------------------------------------------------------------------------------------------
def stress(cfg, legs: list[Leg], prices: dict, scenarios=None) -> list[dict]:
    """Apply shocks to a set of open legs (one hedged position). prices: (exchange, market) -> current price.
    Scenarios move each leg's price by its own shock, so basis divergence and one-venue gaps are expressible."""
    scenarios = scenarios or default_scenarios()
    out = []
    for sc in scenarios:
        res = {"scenario": sc["name"], "legs": [], "liquidated": [], "pnl": 0.0}
        for l in legs:
            p0 = prices[(l.exchange, l.market)]
            shock = sc.get("shock", {}).get(l.market, sc.get("all", 0.0)) + sc.get("venue", {}).get(l.exchange, 0.0)
            p = p0 * (1 + shock)
            mm = maint_rate(cfg, l, p) * sc.get("mmr_mult", 1.0)
            margin = l.margin * (1 - sc.get("collateral_drop", 0.0))
            eq = margin + l.upnl(p) if needs_margin(l) else None
            liq = needs_margin(l) and eq <= mm * abs(l.qty) * p
            res["legs"].append({"leg": f"{l.exchange}:{l.market}", "price": p, "equity": eq, "liquidated": bool(liq)})
            if liq:
                res["liquidated"].append(f"{l.exchange}:{l.market}")
            res["pnl"] += l.upnl(p)
        res["one_leg_liquidated"] = len(res["liquidated"]) == 1
        out.append(res)
    return out


def default_scenarios():
    return [
        {"name": "gap_up_20pct", "all": 0.20},
        {"name": "gap_down_20pct", "all": -0.20},
        {"name": "gap_up_35pct", "all": 0.35},
        {"name": "basis_divergence_perp_+3pct", "all": 0.10, "shock": {"perp": 0.13, "spot": 0.10}},
        {"name": "one_venue_wick_+15pct", "venue": {"__first__": 0.15}},
        {"name": "margin_requirement_x3_with_+15pct", "all": 0.15, "mmr_mult": 3.0},
        {"name": "collateral_depreciation_10pct_with_+15pct", "all": 0.15, "collateral_drop": 0.10},
    ]
