"""Backtester correctness on SYNTHETIC data (engine checks only)."""
import copy

import numpy as np
import pytest

from fundarb import config
from fundarb.backtest.engine import Engine
from fundarb.models import HOUR_MS
from fundarb.strategies import FundingStrategy
from tests import synth

CFG = config.load()


def run(ds, params=None, cfg=CFG, **kw):
    return Engine(cfg, ds, FundingStrategy(params or {}, cfg), **kw).run()


@pytest.mark.parametrize("mode", ["spot_perp", "perp_perp", "both"])
def test_accounting_identity_and_costs(mode):
    r = run(synth.dataset(), {"mode": mode})
    m = r["metrics"]
    assert m["trades"] >= 1 and r["synthetic_data"]
    assert abs(m["accounting_residual"]) < 1e-6
    assert m["total_fees"] > 0 and m["total_slippage"] > 0
    assert m["net_profit"] == pytest.approx(m["net_funding_income"] - m["total_fees"] - m["total_slippage"] - m["total_borrow"]
                                            + m["basis_pnl"] - m["liquidation_losses"] - m["transfer_fees"], abs=1e-6)


def test_funding_only_at_settlement_events_and_per_leg():
    r = run(synth.dataset(), {"mode": "spot_perp"})
    t = r["trades"][0]
    assert t["funding_paid"] == 0 and t["funding_received"] > 0
    assert t["settlements"] == pytest.approx(t["hold_h"] / 8, abs=1.5)


def test_each_credited_payment_equals_qty_price_rate_at_settlement():
    ds = synth.dataset()
    e = Engine(CFG, ds, FundingStrategy({"mode": "spot_perp"}, CFG))
    e.run()
    legs = [l for p in e.closed for l in p.legs if l.market == "perp"]
    assert legs and all(l.funding_log for l in legs)
    for l in legs:
        for ts, rate, ref, pay in l.funding_log:
            assert ts % (8 * HOUR_MS) == synth.T0 % (8 * HOUR_MS)          # only on settlement timestamps
            assert pay == pytest.approx(-l.qty * ref * rate)
            assert ref == pytest.approx(ds.perp[(l.exchange, "BTC")].price(ts))


def test_no_lookahead_future_changes_do_not_affect_past_decisions():
    base = synth.dataset()
    cut = int(base.grid[len(base.grid) // 2])
    alt = synth.dataset(rate_a=lambda i: 0.0005 if i < 90 else -0.01)      # funding collapses only after the cut (90*8h=720h)
    r1, r2 = run(base, {"mode": "spot_perp"}), run(alt, {"mode": "spot_perp"})
    before = lambda r: [(t["open_ts"], round(t["notional"], 6)) for t in r["trades"] if t["open_ts"] < cut]
    opens1 = [p for p in r1["trades"]]
    assert before(r1) == before(r2)
    c1 = [c for c in r1["curve"] if c[0] <= cut]
    c2 = [c for c in r2["curve"] if c[0] <= cut]
    assert c1 == c2


def test_negative_funding_flips_perp_perp_direction_and_pays_less():
    ds = synth.dataset(rate_a=lambda i: -0.0006, rate_b=lambda i: -0.00005)
    r = run(ds, {"mode": "perp_perp"})
    t = r["trades"][0]
    assert t["legs"][0].startswith("exb:perp:short") and t["legs"][1].startswith("exa:perp:long")
    assert t["net_funding"] > 0 and t["funding_paid"] > 0          # pays a little on exb, receives more on exa


def test_different_settlement_intervals_counted_separately():
    ds = synth.dataset(rate_a=lambda i: 0.0006, rate_b=lambda i: 0.00001, interval_b=1)
    r = run(ds, {"mode": "perp_perp"})
    t = r["trades"][0]
    assert t["settlements"] > t["hold_h"]            # 1h venue settles ~8x as often as the 8h venue


def test_one_leg_liquidation_on_price_gap():
    ds = synth.dataset(perp_jump=("exa", 24 * 30, 0.6))      # +60% gap on the short perp venue only
    r = run(ds, {"mode": "perp_perp", "leverage": 3.0})
    assert r["metrics"]["liquidation_events"] >= 1
    ev = [e for e in r["events"] if e["event"] == "liquidation"]
    assert ev and ev[0]["leg"] == "exa:perp"
    assert any(t["exit_reason"] == "leg_liquidated" for t in r["trades"])
    assert abs(r["metrics"]["accounting_residual"]) < 1e-6


def test_cross_margin_spot_collateral_protects_spot_perp():
    ds = synth.dataset(perp_jump=("exa", 24 * 30, 0.7))
    cfg = copy.deepcopy(CFG)
    iso = run(ds, {"mode": "spot_perp", "leverage": 3.0}, cfg)
    cfg["margin"]["mode"] = "cross"
    crs = run(synth.dataset(perp_jump=("exa", 24 * 30, 0.7)), {"mode": "spot_perp", "leverage": 3.0}, cfg)
    assert iso["metrics"]["liquidation_events"] >= 1
    assert crs["metrics"]["liquidation_events"] <= iso["metrics"]["liquidation_events"]


def test_partial_fill_liquidity_cap_and_matching():
    cfg = copy.deepcopy(CFG)
    cfg["costs"]["max_participation"] = 0.00005           # tiny participation: the liquidity cap binds
    r = run(synth.dataset(), {"mode": "perp_perp"}, cfg)
    assert r["event_counts"].get("partial_fill_liquidity_cap", 0) + r["event_counts"].get("entry_skipped_size", 0) >= 1
    assert r["metrics"]["residual_directional_exposure_max_usd"] < 10.0      # same base qty; only cross-venue price noise


def test_outages_and_missed_fills_are_handled():
    cfg = copy.deepcopy(CFG)
    cfg["backtest"]["outage_prob_per_hour"] = 0.2
    cfg["costs"]["missed_fill_prob"] = 0.3
    r = run(synth.dataset(), {"mode": "perp_perp", "min_hold_h": 1}, cfg)
    assert abs(r["metrics"]["accounting_residual"]) < 1e-6
    assert r["event_counts"].get("leg_fill_failed", 0) >= 1


def test_spot_short_negative_funding_pays_borrow():
    ds = synth.dataset(rate_a=lambda i: -0.0008)
    r = run(ds, {"mode": "spot_perp", "allow_short_spot": True})
    t = [t for t in r["trades"] if t["type"] == "spot_perp"][0]
    assert "exa:spot:short" in t["legs"] and t["borrow"] > 0 and t["net_funding"] > 0


def test_no_trade_when_costs_exceed_funding():
    r = run(synth.dataset(rate_a=lambda i: 0.00002, rate_b=lambda i: 0.00001), {"mode": "both"})
    assert r["metrics"]["trades"] == 0 and r["metrics"]["net_profit"] == 0
