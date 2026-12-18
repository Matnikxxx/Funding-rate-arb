import numpy as np
import pandas as pd
import pytest

from fundarb import config, costs, forecast, margin, portfolio, scanner
from fundarb.liquidation import run as stress_run
from fundarb.models import HOUR_MS, ContractSpec, FundingSnapshot
from fundarb.positions import Leg

CFG = config.load()
NOW = 1_700_000_000_000 // HOUR_MS * HOUR_MS


def snap(ex, rate, interval=8, mark=100.0, ts=NOW, vol=1e9, bid=99.99, ask=100.01, index=100.0):
    return FundingSnapshot(ex, "BTCUSDT", "BTC", "USDT", ts, rate, "predicted", interval, NOW + HOUR_MS, "exchange_api", None, mark, index,
                           None, bid, ask, 1e8, vol)


def spec(ex, interval=8, spot=True):
    return ContractSpec(ex, "BTCUSDT", "BTC", "USDT", "USDT", "linear", 1.0, interval, spot_native="BTCUSDT" if spot else None)


def hist(rate, interval=8, n=30):
    return pd.DataFrame({"ts": NOW - np.arange(n)[::-1] * interval * HOUR_MS, "rate": rate, "interval_h": float(interval)})


def test_spot_perp_positive_funding_economics():
    o = scanner.evaluate_spot_perp(CFG, snap("binance", 0.0005), spec("binance"), scanner.hist_stats(hist(0.0005), NOW), NOW, horizon_h=72, notional=10_000)
    assert o["side"] == "long_spot_short_perp"
    assert o["settlements"] == 9 and o["expected_funding"] == pytest.approx(9 * 5.0)
    assert o["fees"] > 0 and o["slippage"] > 0
    assert o["net_expected"] == pytest.approx(o["expected_funding"] - o["total_cost"])
    assert o["break_even_settlements"] == np.ceil(o["round_trip_cost"] / 5.0 - 1e-12)
    assert o["category"] == "spot_perp" and o["actionable"]


def test_negative_funding_requires_borrow_and_is_labelled():
    o = scanner.evaluate_spot_perp(CFG, snap("binance", -0.002), spec("binance"), scanner.hist_stats(hist(-0.002), NOW), NOW, horizon_h=72)
    assert o["side"] == "short_spot_long_perp" and o["borrow"] > 0
    assert "negative_funding" in o["tags"]


def test_perp_perp_uses_real_settlement_counts():
    a, b = snap("okx", 0.0004, 8), snap("hyperliquid", 0.00004, 1)       # 0.04%/8h vs 0.032%/8h-equivalent
    o = scanner.evaluate_perp_perp(CFG, a, spec("okx"), scanner.hist_stats(hist(0.0004), NOW), b, spec("hyperliquid", 1, False),
                                   scanner.hist_stats(hist(0.00004, 1, 200), NOW, interval_h=1), NOW, horizon_h=24, notional=10_000)
    assert o["short_exchange"] == "okx" and o["long_exchange"] == "hyperliquid"
    assert o["short_settlements"] == 3 and o["long_settlements"] == 24
    assert o["expected_funding"] == pytest.approx(3 * 4.0 - 24 * 0.4, abs=0.05)      # 12 received - 9.6 paid, not 0.04%-0.004%
    assert o["category"] == "insufficient_profit"


def test_classification_flags_stale_illiquid_and_liquidation_risk():
    stale = scanner.evaluate_spot_perp(CFG, snap("binance", 0.001, ts=NOW - 10 * 60_000), spec("binance"), {}, NOW)
    assert stale["category"] == "stale_data" and not stale["actionable"]
    thin = scanner.evaluate_spot_perp(CFG, snap("binance", 0.001, vol=1e5), spec("binance"), {}, NOW)
    assert thin["category"] == "insufficient_liquidity"
    cfg = config.load(overrides=["margin.leverage=20"])
    lev = scanner.evaluate_spot_perp(cfg, snap("binance", 0.001), spec("binance"), {}, NOW)
    assert "excessive_liquidation_risk" in lev["issues"]
    basis = scanner.evaluate_spot_perp(CFG, snap("binance", 0.001, mark=101.0), spec("binance"), {}, NOW)
    assert basis["category"] == "excessive_basis_risk"


def test_scan_ranks_by_score_not_apr():
    snaps = [snap("binance", 0.0005), snap("okx", 0.0001), snap("gate", 0.00005)]
    specs = {f"{s.exchange}:BTCUSDT": spec(s.exchange) for s in snaps}
    out = scanner.scan(CFG, snaps, specs, lambda ex, n: hist({"binance": 0.0005, "okx": 0.0001, "gate": 0.00005}[ex]), NOW)
    act = [o for o in out if o["actionable"]]
    assert act and act == sorted(act, key=lambda o: -o["score"])
    assert {o["type"] for o in out} == {"spot_perp", "perp_perp"}


def test_liquidation_price_formula_and_isolated_check():
    l = Leg("x", "BTC", "perp", "P", -1.0, 100.0, 100.0, margin=100 / 3)
    m = 0.004
    p = margin.liq_price(l, m)
    assert l.margin + l.upnl(p) == pytest.approx(m * abs(l.qty) * p)
    assert margin.check_isolated(CFG, l, 99, 101) is None
    lp = margin.check_isolated(CFG, l, 120, 140)
    assert 120 <= lp <= 140
    back = margin.liquidate(CFG, l, lp, 1)
    assert l.liquidated and back >= 0 and l.liquidation_loss > 0
    long_ = Leg("x", "BTC", "perp", "P", 1.0, 100.0, 100.0, margin=100 / 3)
    assert margin.liq_price(long_, m) < 100


def test_cross_margin_counts_spot_collateral():
    spot = Leg("x", "BTC", "spot", "S", 1.0, 100, 100)
    short = Leg("x", "BTC", "perp", "P", -1.0, 100, 100, margin=25)
    assert margin.check_cross(CFG, [spot, short], {id(short): 140, id(spot): 140}, 140)is False
    assert margin.check_isolated(CFG, short, 140, 140) is not None


def test_stress_finds_one_leg_liquidation_and_margin_increase(tmp_path):
    r = stress_run(CFG, leverages=(3, 10), out=str(tmp_path / "liq.json"))
    pp10 = next(x for x in r["rows"] if x["kind"] == "perp_perp" and x["leverage"] == 10)
    assert any(s["one_leg_liquidated"] for s in pp10["scenarios"])
    sp3 = next(x for x in r["rows"] if x["kind"] == "spot_perp" and x["leverage"] == 3)
    assert any(s["scenario"] == "gap_up_35pct" and s["liquidated"] for s in sp3["scenarios"])
    assert not any(s["scenario"] == "gap_down_20pct" and s["liquidated"] for s in sp3["scenarios"])   # short perp gains on a drop
    assert any(c["isolated_liquidated"] and not c["cross_liquidated"] for c in r["cross_vs_isolated"])
    assert costs.liquidation_move(3, 0.004) == pytest.approx(1 - (1 - 1 / 3) / 0.996, rel=0.5)


def test_portfolio_allocation_respects_limits():
    class P:
        def __init__(self, asset, ex, n):
            self.asset, self.meta = asset, {"notional": n, "key": "k0"}
            self.legs = [Leg(ex, asset, "perp", "x", 1.0, n, n)]
    cands = [{"key": f"k{i}", "type": "perp_perp", "asset": a, "exchanges": ["okx", e], "score": s}
             for i, (a, e, s) in enumerate([("BTC", "gate", 1.0), ("BTC", "bitget", 0.9), ("ETH", "gate", 0.8), ("SOL", "kucoin", 0.1)], 1)]
    lim = {"max_positions": 3, "max_position_pct": 0.3, "max_asset_pct": 0.4, "max_exchange_pct": 0.6, "min_score": 0.0}
    out = portfolio.allocate(cands, 10_000, 10_000, [P("BTC", "okx", 1000)], lim, 3.0)
    assert len(out) == 2                                     # one slot taken by the existing position
    assert out[0][0]["key"] == "k1" and out[0][1] == pytest.approx(3000)
    btc = sum(n for c, n in out if c["asset"] == "BTC") + 1000
    assert btc <= 4000 + 1e-6
    exp = portfolio.exposure([P("BTC", "okx", 1000)], lambda l: l.entry_mid, 10_000)
    assert exp["exchange_gross"]["okx"] == 1000


def test_forecast_models_and_honest_evaluation():
    rng = np.random.default_rng(1)
    x = np.zeros(600)
    for i in range(1, 600):
        x[i] = 0.00001 + 0.9 * x[i - 1] + rng.normal(0, 0.000005)
    assert forecast.predict(x, "last") == x[-1]
    assert forecast.predict(x, "mean", window=10) == pytest.approx(x[-10:].mean())
    ev = forecast.evaluate(x, horizon=1)
    assert ev["n_forecasts"] > 400 and ev["ar1"]["mae"] <= ev["mean"]["mae"]      # AR(1) data: AR(1) beats a flat mean
    assert set(ev) >= {"last", "mean", "ema", "ar1", "ridge", "best"}
    assert forecast.evaluate(x[:20])["note"]
    rev = forecast.reversal_model(np.sin(np.arange(400) / 5) + rng.normal(0, 0.1, 400), k=3, window=50)
    assert "brier_model" in rev and len(rev["buckets"]) == 4
    pers = forecast.persistence(x)
    assert pers["acf"][0] > 0.5


def test_forecast_is_causal():
    x = np.random.default_rng(0).normal(0, 1e-4, 300)
    y = x.copy()
    y[200:] += 1.0
    for m in forecast.METHODS:
        assert forecast.predict(x[:150], m) == forecast.predict(y[:150], m)


def test_breakeven_limit_uses_8h_equivalent_settlements_for_hourly_venues():
    # regression: a 1h venue needing 40 hourly settlements (= 5 eight-hour ones) to break even must pass max 9
    from fundarb import config
    from fundarb.strategies import FundingStrategy
    s = FundingStrategy({}, config.load())
    k = ("hyperliquid", "BTC")
    c = s._cand(None, 0, "perp_perp", "BTC", [k, ("okx", "BTC")], {}, 5e-5, 0.002, 1.0, 1.0, [], 1, 0.0)
    assert c is not None and round(c["breakeven_settlements"]) == 40
    assert s._cand(None, 0, "perp_perp", "BTC", [k, ("okx", "BTC")], {}, 5e-5, 0.0024 * 1.0, 1.0, 1.0, [], 1, 0.0) is not None
    assert s._cand(None, 0, "perp_perp", "BTC", [k, ("okx", "BTC")], {}, 5e-5, 0.0040, 1.0, 1.0, [], 1, 0.0) is None   # 80 h = 10 x 8h
