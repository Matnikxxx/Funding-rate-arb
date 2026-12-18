"""Maker (passive) execution model shared by the strategy's cost estimate, the backtester and the paper engine.

execution = "taker"        every leg crosses the spread (fee + half spread + impact + latency drift)
execution = "maker_taker"  one leg rests a limit order at the touch (buy at bid, sell at ask); when it fills, the other
                           leg is hedged immediately with a taker order. The maker leg is the one with the largest
                           expected saving vs taker (fee difference + half spread).

Fill rule (no queue data exists historically, so it is conservative): a resting order fills only if the market
TRADES THROUGH it by `through_bps` - in the backtest the next bars' low (buy) / high (sell); in paper trading the
opposite best quote - and then only with probability `fill_prob` (queue position). Orders expire after `timeout_h`:
entries are cancelled (free), discretionary exits fall back to taker; risk exits are always taker.

Adverse selection is real in this model: a passive buy fills only after the price fell through it, and the hedge
leg executes later at the then-current price, so legging P&L is booked on the legs (basis P&L).
The strategy's ex-ante cost estimate does NOT credit the spread captured: maker leg = maker fee + `adverse_bps`."""
from __future__ import annotations

from . import costs

DEFAULTS = {"through_bps": 1.0, "fill_prob": 0.8, "timeout_h": 3, "adverse_bps": 1.0}


def params(cfg) -> dict:
    return {**DEFAULTS, **cfg["costs"].get("maker", {})}


def saving_bps(cfg, exchange, market, asset) -> float:
    """Expected saving of a passive vs an aggressive fill on one leg, in bps (fee difference + half spread)."""
    return (costs.fee_rate(cfg, exchange, market, maker=False) - costs.fee_rate(cfg, exchange, market, maker=True)) * 1e4 \
        + costs.half_spread_bps(cfg, asset)


def maker_leg(cfg, legs, asset) -> int:
    """Index of the leg to work passively. legs: [((exchange, asset), market), ...]; ties keep the first leg."""
    s = [saving_bps(cfg, k[0], m, asset) for k, m in legs]
    return max(range(len(s)), key=lambda i: (s[i], -i))


def maker_cost(cfg, exchange, market, asset, notional) -> dict:
    """Ex-ante cost of a passive fill: maker fee (may be a rebate if configured negative) + adverse selection allowance."""
    a = params(cfg)["adverse_bps"]
    return {"fee": costs.fee_rate(cfg, exchange, market, maker=True) * notional, "slippage": a / 1e4 * notional, "slip_bps": a}


def limit_price(cfg, mid, side, asset, observed_spread_bps=None) -> float:
    """Passive price at the touch: buy at the bid, sell at the ask (side +1 buy, -1 sell)."""
    hs = costs.half_spread_bps(cfg, asset, observed_spread_bps)
    return mid * (1 - side * hs / 1e4)


def bar_fills(cfg, side, limit, low, high) -> bool:
    """Did a bar trade through a resting order? (before the queue-position draw)"""
    th = params(cfg)["through_bps"] / 1e4
    return low <= limit * (1 - th) if side > 0 else high >= limit * (1 + th)


def book_fills(cfg, side, limit, best_bid, best_ask) -> bool:
    """Live-book version: the opposite best quote has moved through our resting price."""
    th = params(cfg)["through_bps"] / 1e4
    return best_ask <= limit * (1 - th) if side > 0 else best_bid >= limit * (1 + th)
