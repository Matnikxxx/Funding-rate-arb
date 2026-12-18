"""Portfolio allocation and exposure monitoring. Ranks candidates by risk-adjusted expected NET return (score), then
allocates simulated capital greedily under position, asset, exchange and total-capital constraints. Used by the
backtester, the paper engine and the scanner."""
from __future__ import annotations

from collections import defaultdict


def capital_need(c: dict, notional: float, leverage: float) -> float:
    if c["type"] == "spot_perp":
        return notional + notional / leverage * 1.5          # spot outright + perp margin with buffer
    return 2 * notional / leverage * 1.5                      # two perp margins with buffer


def allocate(cands: list[dict], equity: float, free_cash: float, open_positions: list, limits: dict, leverage: float,
             pending=()) -> list[tuple[dict, float]]:
    """Returns [(candidate, notional)]. Existing positions and resting (pending) entry orders count against every limit.
    pending: [(candidate, notional)] of entries whose maker order has not filled yet (their capital is already reserved)."""
    asset_used, ex_used = defaultdict(float), defaultdict(float)
    keys_open = set()
    for p in open_positions:
        n = p.meta.get("notional", 0)
        asset_used[p.asset] += n
        for l in p.legs:
            ex_used[l.exchange] += abs(l.qty) * l.entry_mid
        keys_open.add(p.meta.get("key"))
    for c, n in pending:
        asset_used[c["asset"]] += n
        for ex in c["exchanges"]:
            ex_used[ex] += n
        keys_open.add(c["key"])
    slots = limits["max_positions"] - len(open_positions) - len(pending)
    out = []
    for c in sorted(cands, key=lambda c: c["score"], reverse=True):
        if slots <= 0:
            break
        if c["key"] in keys_open or c["score"] <= limits.get("min_score", 0):
            continue
        n = limits["max_position_pct"] * equity
        n = min(n, limits["max_asset_pct"] * equity - asset_used[c["asset"]])
        for ex in c["exchanges"]:
            n = min(n, limits["max_exchange_pct"] * equity - ex_used[ex])
        if n > 0 and capital_need(c, n, leverage) > free_cash:   # need is linear in n; a while-loop here never ended on float ulps
            n = free_cash / capital_need(c, 1.0, leverage) * (1 - 1e-12)
        if n < limits.get("min_notional", 10):
            continue
        out.append((c, n))
        keys_open.add(c["key"])
        asset_used[c["asset"]] += n
        for ex in c["exchanges"]:
            ex_used[ex] += n
        free_cash -= capital_need(c, n, leverage)
        slots -= 1
    return out


def exposure(open_positions: list, prices, equity: float) -> dict:
    """Asset/exchange/collateral exposure and residual directional (delta) exposure. prices(leg) -> price."""
    by_asset, by_ex, delta = defaultdict(float), defaultdict(float), defaultdict(float)
    margin = defaultdict(float)
    for p in open_positions:
        for l in p.legs:
            if not l.open:
                continue
            px = prices(l)
            v = abs(l.qty) * px
            by_asset[p.asset] += v / 2
            by_ex[l.exchange] += v
            delta[p.asset] += l.qty * px
            margin[l.exchange] += l.margin if l.market == "perp" or l.qty < 0 else l.qty * px
    eq = max(equity, 1e-9)
    return {"asset_gross": dict(by_asset), "exchange_gross": dict(by_ex), "residual_delta_usd": dict(delta),
            "collateral_by_exchange": dict(margin), "max_exchange_share": max(by_ex.values(), default=0) / eq,
            "max_asset_share": max(by_asset.values(), default=0) / eq,
            "gross_leverage": sum(by_ex.values()) / eq}
