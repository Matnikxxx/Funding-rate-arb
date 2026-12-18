"""Maker execution model and forecast shrinkage (SYNTHETIC data for the engine checks)."""
import copy

import numpy as np
import pytest

from fundarb import config, execution, forecast, portfolio
from fundarb.backtest.engine import Engine
from fundarb.models import HOUR_MS
from fundarb.strategies import FundingStrategy, round_trip_cost_frac
from tests import synth

CFG = config.load()


def run(params, cfg=CFG, ds=None):
    e = Engine(cfg, ds or synth.dataset(), FundingStrategy(params, cfg))
    return e, e.run()


def with_maker(**kw):
    c = copy.deepcopy(CFG)
    c["costs"]["maker"] = {**c["costs"].get("maker", {}), **kw}
    return c


def test_fill_rules_need_a_trade_through():
    c = with_maker(through_bps=1.0)
    assert execution.bar_fills(c, +1, 100.0, low=99.98, high=101) is True        # low 2 bps below a resting bid
    assert execution.bar_fills(c, +1, 100.0, low=99.995, high=101) is False      # touched, not traded through
    assert execution.bar_fills(c, -1, 100.0, low=99, high=100.02) is True
    assert execution.book_fills(c, +1, 100.0, best_bid=99.9, best_ask=99.98) is True
    assert execution.book_fills(c, +1, 100.0, best_bid=99.9, best_ask=100.0) is False
    assert execution.limit_price(c, 100.0, +1, "BTC") < 100.0 < execution.limit_price(c, 100.0, -1, "BTC")


def test_maker_leg_is_the_largest_saving_and_cost_estimate_is_lower():
    legs = [(("hyperliquid", "BTC"), "perp"), (("bitget", "BTC"), "perp")]
    assert execution.maker_leg(CFG, legs, "BTC") == 1                            # bitget taker 6 bps vs hyperliquid 4.5
    ds = synth.dataset()
    t = int(ds.grid[500])
    pl = [(("exa", "BTC"), "perp"), (("exb", "BTC"), "perp")]
    assert round_trip_cost_frac(CFG, ds, pl, "BTC", 10_000, t, "maker_taker") < round_trip_cost_frac(CFG, ds, pl, "BTC", 10_000, t)


@pytest.mark.parametrize("mode", ["spot_perp", "perp_perp"])
def test_maker_taker_backtest_fills_causally_and_keeps_accounting(mode):
    e, r = run({"mode": mode, "execution": "maker_taker"}, with_maker(fill_prob=1.0))
    m = r["metrics"]
    assert m["trades"] >= 1 and abs(m["accounting_residual"]) < 1e-6
    assert m["maker"]["maker_filled_open"] >= 1 and 0 < m["maker"]["fill_rate"] <= 1
    posted = {ev["key"]: ev["ts"] for ev in e.events if ev["event"] == "maker_posted" and ev.get("kind", "open") == "open"}
    for ev in e.events:
        if ev["event"] == "maker_filled" and ev["kind"] == "open":
            assert ev["age_h"] >= 1                                              # never filled on the bar it was placed
    for p in e.closed:
        if p.meta.get("execution"):
            mk = p.meta["execution"]["maker_leg"]
            leg = next(l for l in p.legs if f"{l.exchange}:{l.market}" == mk)
            assert leg.entry_fill == leg.entry_mid and p.open_ts > posted.get(p.meta["key"], 0)   # passive fill at the limit


def test_maker_lowers_fees_vs_taker_on_the_same_data():
    _, rt = run({"mode": "perp_perp"})
    _, rm = run({"mode": "perp_perp", "execution": "maker_taker"}, with_maker(fill_prob=1.0))
    ft = rt["metrics"]["total_fees"] / max(rt["metrics"]["trades"], 1)
    fm = rm["metrics"]["total_fees"] / max(rm["metrics"]["trades"], 1)
    assert fm < ft


def test_unfilled_entries_expire_at_no_cost_and_release_capital():
    e, r = run({"mode": "perp_perp", "execution": "maker_taker"}, with_maker(fill_prob=0.0, timeout_h=2))
    m = r["metrics"]
    assert m["trades"] == 0 and m["net_profit"] == pytest.approx(0.0, abs=1e-9)
    assert m["maker"]["maker_expired_open"] >= 1 and not e.pending and e.reserved() == 0


def test_pending_entries_count_against_portfolio_limits():
    c = {"key": "k1", "asset": "BTC", "exchanges": ["a", "b"], "type": "perp_perp", "score": 1.0}
    c2 = dict(c, key="k2")
    lim = {"max_positions": 1, "max_position_pct": 0.3, "max_asset_pct": 0.5, "max_exchange_pct": 0.6, "min_score": 0}
    assert portfolio.allocate([c2], 10_000, 10_000, [], lim, 3, pending=[(c, 3000)]) == []      # slot taken by the resting order
    lim["max_positions"] = 3
    out = portfolio.allocate([c, c2], 10_000, 10_000, [], lim, 3, pending=[(c, 3000)])
    assert [x[0]["key"] for x in out] == ["k2"] and out[0][1] == pytest.approx(2000)          # same key blocked; asset cap 5000-3000


def test_shrink_and_shrunk_forecaster():
    assert forecast.shrink(10.0, 2.0, 0.25) == pytest.approx(8.0)
    assert forecast.shrink(10.0, 2.0, 5) == 2.0 and forecast.shrink(10.0, 2.0, -1) == 10.0
    x = np.r_[np.full(200, 1.0), np.full(21, 3.0)]
    assert forecast.predict(x, "shrunk", window=21) == pytest.approx(0.5 * 3 + 0.5 * x[-210:].mean())


def test_strategy_shrinkage_pulls_forecast_toward_long_run_mean():
    ds = synth.dataset(rate_a=lambda i: 0.002 if i > 150 else 0.0002)     # recent spike well above its 90-day mean
    k, t = ("exa", "BTC"), int(ds.grid[-1])
    raw = FundingStrategy({}, CFG).fc(ds, k, t)["pred"]
    shr = FundingStrategy({"forecast_shrink": 0.5}, CFG).fc(ds, k, t)["pred"]
    prior = ds.funding[k].hourly[:ds.funding[k].upto(t)][-int(2160 / 8):].mean()
    assert shr == pytest.approx(0.5 * raw + 0.5 * prior) and prior < shr < raw


def test_allocate_terminates_when_cash_binds():
    from fundarb import portfolio
    c = {"key": "k", "asset": "BTC", "exchanges": ["a", "b"], "type": "spot_perp", "score": 1.0}
    lim = {"max_positions": 5, "max_position_pct": 1.0, "max_asset_pct": 1.0, "max_exchange_pct": 1.0, "min_notional": 1}
    for cash in (1234.5678901, 100 * (0.1 + 0.2), 1e4 / 3):
        out = portfolio.allocate([c], 1e9, cash, [], lim, 3.0)
        assert out and portfolio.capital_need(c, out[0][1], 3.0) <= cash
