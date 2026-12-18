"""Paper engine with deterministic FAKE exchanges and clock (no network)."""
import os

import pytest

from fundarb import config
from fundarb.models import HOUR_MS, Book, FundingEvent, FundingSnapshot
from fundarb.paper import PaperEngine, report
from fundarb.store import Store
from fundarb.strategies import FundingStrategy
from tests import synth

CFG = config.load()
N = 24 * 30
NOW0 = synth.T0 + N * HOUR_MS + 5 * 60_000


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class FakeEx:
    def __init__(self, name, rate, clock, price=100.0):
        self.name, self.rate, self.clock, self.price = name, rate, clock, price
        self.settled = {}

    def snapshots(self, natives):
        t = self.clock()
        nxt = (t // (8 * HOUR_MS) + 1) * 8 * HOUR_MS
        return [FundingSnapshot(self.name, "BTCUSDT", "BTC", "USDT", t, self.rate, "predicted", 8, nxt, "exchange_api", None,
                                self.price, self.price, None, self.price - 0.01, self.price + 0.01, 1e8, 1e9)]

    def funding_history(self, native, a, b):
        return [FundingEvent(self.name, native, ts, r) for ts, r in self.settled.items() if a <= ts <= b]

    def _book(self):
        return Book(self.name, "BTCUSDT", [(self.price - 0.01 * i, 5.0) for i in range(1, 6)], [(self.price + 0.01 * i, 5.0) for i in range(1, 6)], self.clock())

    def spot_book(self, n, depth=20):
        return self._book()

    def perp_book(self, n, depth=20, spec=None):
        return self._book()


@pytest.fixture
def env(tmp_path):
    store = Store(str(tmp_path / "data"))
    ds = synth.dataset(n=N)
    for ex in ("exa", "exb"):
        store.save_specs(ex, [synth.spec(ex)], 0)
        rate = 0.0005 if ex == "exa" else 0.00005
        store.upsert("funding", ex, "BTCUSDT", synth.funding(N, lambda i: rate).to_dict("records"))
        store.upsert("perp", ex, "BTCUSDT", synth.bars(N, p0=100.0, vol=0.0005).to_dict("records"))
        store.upsert("spot", ex, "BTCUSDT", synth.bars(N, p0=100.0, vol=0.0005).to_dict("records"))
    clock = Clock(NOW0)
    ad = {"exa": FakeEx("exa", 0.0005, clock), "exb": FakeEx("exb", 0.00005, clock)}
    return store, clock, ad, str(tmp_path / "state.json")


def make(env, params=None):
    store, clock, ad, path = env
    eng = PaperEngine(CFG, FundingStrategy(params or {"mode": "spot_perp"}, CFG), ad, store, state_path=path, clock=clock, sleep=lambda s: None)
    eng.build_market(["BTC"])
    return eng


def test_paper_opens_hedged_position_and_settles_real_rate(env):
    store, clock, ad, path = env
    eng = make(env)
    eng.tick()
    assert len(eng.positions) == 1
    p = eng.positions[0]
    assert {l.market for l in p.legs} == {"spot", "perp"}
    assert sum(l.qty for l in p.legs) == pytest.approx(0, abs=1e-9)          # matched in base units
    nxt = (clock.t // (8 * HOUR_MS) + 1) * 8 * HOUR_MS
    clock.t = nxt + 2 * 60_000
    ad["exa"].settled[nxt] = 0.0004                                          # venue settles a different rate than projected
    eng.tick()
    ev = eng.state["funding_events"]
    assert len(ev) == 1 and ev[0]["rate"] == 0.0004 and ev[0]["rate_source"] == "exchange_settled"
    assert ev[0]["expected_payment"] > ev[0]["payment"] > 0                  # expected (projection) vs realised recorded
    r = report(eng.state)
    assert r["paper_only"] and r["funding_received"] == pytest.approx(ev[0]["payment"])


def test_state_persists_and_reloads(env):
    eng = make(env)
    eng.tick()
    eng2 = make(env)
    assert len(eng2.positions) == 1 and eng2.state["cash"] == pytest.approx(eng.state["cash"])
    assert os.path.exists(env[3])


def test_unpublished_settlement_falls_back_to_labelled_estimate(env):
    store, clock, ad, path = env
    eng = make(env)
    eng.tick()
    nxt = (clock.t // (8 * HOUR_MS) + 1) * 8 * HOUR_MS
    for i in range(6):
        clock.t = nxt + (2 + i) * 60_000
        eng.tick()
    ev = eng.state["funding_events"]
    assert ev and ev[0]["rate_source"] == "estimated_from_projection"


def test_liquidation_warning_and_close(env):
    store, clock, ad, path = env
    eng = make(env, {"mode": "spot_perp", "leverage": 5.0})
    eng.tick()
    for ex in ad.values():
        ex.price = 130.0                                                     # +30% gap: short perp at 5x is liquidated
    clock.t += HOUR_MS
    eng.tick()
    assert eng.state["liquidations"] and eng.state["closed"]
    assert eng.state["closed"][0]["exit_reason"] == "leg_liquidated"


def test_run_loop_bounded_and_records_session(env):
    eng = make(env)
    r = eng.run(minutes=0.0001, interval_s=0)
    assert eng.state["sessions"] and r["sessions"] == 1


def test_paper_has_no_order_code():
    src = open(os.path.join(os.path.dirname(__file__), "..", "fundarb", "paper.py")).read().lower()
    for bad in ("create_order", "place_order", "api_key", "apikey", "secret", "signature", "withdraw"):
        assert bad not in src


def test_paper_vs_backtest_per_day_comparison():
    from fundarb.reports import paper_vs_backtest
    st = {"sessions": [{"version": "perp_perp-v1.0-baseline"}], "equity_curve": [[0, 10000], [2 * 86_400_000, 10010]]}
    rp = {"net_pnl": 10.0, "funding_received": 12.0, "funding_paid": 1.0, "settlements": 6}
    bts = [{"id": "b1", "family": "perp_perp", "version": "perp_perp-v1.0-baseline", "synthetic_data": False,
            "metrics": {"days": 100.0, "net_profit": 300.0, "total_funding_received": 500.0, "total_funding_paid": 50.0, "settlements": 300}}]
    c = paper_vs_backtest(st, rp, bts)
    row = {r["metric"]: r for r in c["rows"]}
    assert c["backtest"] == "b1" and row["net_pnl"]["paper_per_day"] == 5.0 and row["net_pnl"]["backtest_per_day"] == 3.0
    assert paper_vs_backtest({"sessions": []}, rp, bts) is None


def test_paper_maker_entry_waits_for_trade_through_then_hedges(env, monkeypatch):
    import copy
    store, clock, ad, path = env
    cfg = copy.deepcopy(CFG)
    cfg["costs"]["maker"] = {**cfg["costs"].get("maker", {}), "fill_prob": 1.0}
    eng = PaperEngine(cfg, FundingStrategy({"mode": "spot_perp", "execution": "maker_taker"}, cfg), ad, store, state_path=path,
                      clock=clock, sleep=lambda s: None)
    eng.build_market(["BTC"])
    cash0 = eng.state["cash"]
    eng.tick()
    assert not eng.positions and len(eng.pending) == 1 and eng.state["maker_orders"][-1]["event"] == "posted"
    limit = eng.pending[0]["limit"]                                    # short perp rests at the ask
    assert limit == pytest.approx(100.01)
    clock.t += 60_000
    eng.tick()
    assert not eng.positions                                           # quotes unchanged: no trade-through, no fill
    ad["exa"].price = 100.05                                           # bid moves through the resting ask
    clock.t += 60_000
    eng.tick()
    assert len(eng.positions) == 1
    p = eng.positions[0]
    perp = next(l for l in p.legs if l.market == "perp")
    assert perp.entry_fill == limit and p.meta["execution"]["maker_leg"] == "exa:perp"
    assert sum(l.qty for l in p.legs) == pytest.approx(0, abs=1e-9)
    assert eng.state["cash"] < cash0


def test_paper_maker_entry_expires_without_cost(env):
    import copy
    store, clock, ad, path = env
    cfg = copy.deepcopy(CFG)
    cfg["costs"]["maker"] = {**cfg["costs"].get("maker", {}), "timeout_h": 1}
    eng = PaperEngine(cfg, FundingStrategy({"mode": "spot_perp", "execution": "maker_taker"}, cfg), ad, store, state_path=path,
                      clock=clock, sleep=lambda s: None)
    eng.build_market(["BTC"])
    cash0 = eng.state["cash"]
    eng.tick()
    clock.t += HOUR_MS + 60_000
    eng.process_pending(clock.t)
    assert not eng.positions and not eng.pending and eng.state["cash"] == cash0
    assert [o["event"] for o in eng.state["maker_orders"]] == ["posted", "expired"]
