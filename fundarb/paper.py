"""Paper trading on live PUBLIC market data. PAPER ONLY: there is no order endpoint, no key, no signing anywhere.
Each tick: live funding snapshots -> settle due funding events (actual settled rate once the venue publishes it,
expected vs realised recorded) -> margin/liquidation checks at live mark -> strategy exits/entries -> simulated fills by
walking the live order book (partial fills matched across legs) -> state saved. A GitHub Actions job is not a server:
the session runs for a bounded time; state persists between runs (state/paper/state.json).
    python -m fundarb paper --minutes 30 --interval 60"""
from __future__ import annotations

import dataclasses as dc
import json
import logging
import math
import os
import signal
import time

import numpy as np

from . import costs, exchanges, execution, margin, mechanics, portfolio
from .backtest.data import Dataset
from .collect import collect, resolve
from .exchanges.base import ExchangeError
from .fill import walk
from .models import DAY_MS, HOUR_MS, now_ms
from .positions import Leg, Position
from .store import Store
from .strategies import FundingStrategy

log = logging.getLogger("fundarb.paper")
STATE = os.path.join("state", "paper", "state.json")


class LiveMarket(Dataset):
    """Historical series for statistics + live price overlay for decisions."""

    def __init__(self, base: Dataset):
        super().__init__()
        self.specs, self.perp, self.spot, self.funding, self.fingerprint = base.specs, base.perp, base.spot, base.funding, base.fingerprint
        self.live: dict = {}          # (market, key) -> price
        self.snap: dict = {}          # key -> FundingSnapshot

    def price(self, market, k, t):
        return self.live.get((market, k))


def leg_to_dict(l: Leg):
    return dc.asdict(l)


def pos_to_dict(p: Position):
    d = dc.asdict(p)
    d["legs"] = [leg_to_dict(l) for l in p.legs]
    d["meta"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in p.meta.items()}
    return d


def pos_from_dict(d):
    legs = [Leg(**{**l, "funding_log": [tuple(x) for x in l.get("funding_log", [])]}) for l in d["legs"]]
    meta = {k: (tuple(v) if k.endswith("_key") and isinstance(v, list) else v) for k, v in d["meta"].items()}
    return Position(d["id"], d["type"], d["asset"], legs, d["open_ts"], meta, d.get("close_ts"), d.get("exit_reason"))


class PaperEngine:
    def __init__(self, cfg, strategy: FundingStrategy, adapters: dict, store: Store, state_path=STATE, clock=now_ms,
                 sleep=time.sleep, capital=None):
        self.cfg, self.s, self.ad, self.store, self.path, self.clock, self.sleep = cfg, strategy, adapters, store, state_path, clock, sleep
        self.state = self._load(capital or cfg["paper"]["capital"])
        self.positions = [pos_from_dict(p) for p in self.state["open_positions"]]
        self.stop = False
        self.mkt: LiveMarket | None = None
        # shortcut: resting maker orders live in memory and are cancelled when a session ends (logged in
        # state["maker_orders"]); persist them only if sessions ever need to hand over working orders.
        self.pending = []
        self.rng = np.random.default_rng(cfg["backtest"]["seed"])
        self.mk = execution.params(cfg)

    # ---- state ----------------------------------------------------------------------------------------------
    def _load(self, capital):
        if os.path.exists(self.path):
            return json.load(open(self.path))
        return {"paper_only": True, "capital": capital, "cash": capital, "created": now_ms(), "open_positions": [], "closed": [],
                "funding_events": [], "pending_settlements": [], "liquidations": [], "fills": [], "sessions": [], "equity_curve": [],
                "warnings": []}

    def save(self):
        self.state["open_positions"] = [pos_to_dict(p) for p in self.positions]
        self.state["updated"] = self.clock()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        json.dump(self.state, open(tmp, "w"), indent=1, default=str)
        os.replace(tmp, self.path)      # atomic: an interrupted run never leaves a half-written state

    # ---- market ---------------------------------------------------------------------------------------------
    def build_market(self, assets):
        ds = Dataset.from_store(self.store, list(self.ad), assets)
        self.mkt = LiveMarket(ds)
        return self.mkt

    def refresh(self):
        now = self.clock()
        for name, ad in self.ad.items():
            natives = [sp.native for (ex, a), sp in self.mkt.specs.items() if ex == name]
            if not natives:
                continue
            try:
                for s in ad.snapshots(natives):
                    k = (name, s.asset)
                    if k in self.mkt.specs and self.mkt.specs[k].native == s.native:
                        self.mkt.snap[k] = s
                        if s.mark:
                            self.mkt.live[("perp", k)] = s.mark
            except ExchangeError as e:
                self.state["warnings"].append({"ts": now, "exchange": name, "error": str(e)[:200]})
                for k in [k for k in self.mkt.specs if k[0] == name]:
                    self.mkt.live.pop(("perp", k), None)          # stale venue: unavailable, not guessed
        for k, sp in self.mkt.specs.items():
            if k in self.mkt.spot and sp.spot_native:
                try:
                    b = self.ad[k[0]].spot_book(sp.spot_native, 20)
                    self.mkt.live[("spot", k)] = (b.bids[0][0] + b.asks[0][0]) / 2
                    self.mkt._books = getattr(self.mkt, "_books", {})
                    self.mkt._books[("spot", k)] = b
                except (ExchangeError, IndexError):
                    self.mkt.live.pop(("spot", k), None)

    def book(self, market, k):
        sp = self.mkt.specs[k]
        if market == "spot":
            cached = getattr(self.mkt, "_books", {}).get(("spot", k))
            return cached or self.ad[k[0]].spot_book(sp.spot_native, 20)
        return self.ad[k[0]].perp_book(sp.native, 20, sp)

    # ---- accounting -----------------------------------------------------------------------------------------
    def leg_price(self, l):
        return self.mkt.live.get((l.market, (l.exchange, l.asset))) or l.entry_mid

    def equity(self):
        return self.state["cash"] + sum(l.value(self.leg_price(l)) for p in self.positions for l in p.legs if l.open)

    # ---- funding settlement ---------------------------------------------------------------------------------
    def settle_due(self, now):
        delay = 60_000
        for p in self.positions:
            for l in p.legs:
                if l.market != "perp" or not l.open:
                    continue
                k = (l.exchange, l.asset)
                snap = self.mkt.snap.get(k)
                meta = p.meta.setdefault("next_settle", {})
                nxt = meta.get(l.exchange)
                if nxt is None and snap and snap.next_funding_ts:
                    meta[l.exchange] = snap.next_funding_ts
                    meta[f"expected_rate_{l.exchange}"] = snap.rate
                    continue
                if nxt is not None and nxt <= l.open_ts:      # stale schedule (entered after it): skip to the next one
                    meta[l.exchange] = snap.next_funding_ts if snap else None
                    continue
                if nxt is None or now < nxt + delay:
                    if snap and snap.next_funding_ts == nxt:
                        meta[f"expected_rate_{l.exchange}"] = snap.rate     # latest projection before settlement
                    continue
                rate, source = self._settled_rate(l, nxt)
                if rate is None:
                    tries = meta.setdefault(f"tries_{l.exchange}", 0) + 1
                    meta[f"tries_{l.exchange}"] = tries
                    if tries < 5:
                        continue
                    rate, source = meta.get(f"expected_rate_{l.exchange}"), "estimated_from_projection"
                    if rate is None:
                        continue
                ref = (snap.oracle if l.price_ref == "oracle" and snap and snap.oracle else None) or self.leg_price(l)
                pay = mechanics.payment_usd(l.qty, ref, rate, l.kind, l.contract_size)
                if mechanics.qualifies(l.open_ts, None, nxt, self.cfg["settlement"]["buffer_s"] * 1000, receiving=pay > 0):
                    l.margin += pay
                    l.settlements += 1
                    if pay >= 0:
                        l.funding_received += pay
                    else:
                        l.funding_paid -= pay
                    exp_rate = meta.get(f"expected_rate_{l.exchange}")
                    exp_pay = mechanics.payment_usd(l.qty, ref, exp_rate, l.kind, l.contract_size) if exp_rate is not None else None
                    self.state["funding_events"].append({"ts": nxt, "position": p.id, "exchange": l.exchange, "asset": l.asset, "rate": rate,
                                                         "rate_source": source, "ref_price": ref, "payment": pay,
                                                         "expected_rate": exp_rate, "expected_payment": exp_pay})
                meta[l.exchange] = None
                meta.pop(f"tries_{l.exchange}", None)

    def _settled_rate(self, l, ts):
        try:
            ev = self.ad[l.exchange].funding_history(l.native, ts - HOUR_MS, ts + HOUR_MS)
        except ExchangeError:
            return None, None
        hit = [e for e in ev if abs(e.ts - ts) <= 60_000]
        return (hit[0].rate, "exchange_settled") if hit else (None, None)

    # ---- margin ---------------------------------------------------------------------------------------------
    def margin_checks(self, now):
        for p in self.positions:
            for l in p.legs:
                if l.open and margin.needs_margin(l):
                    px = self.leg_price(l)
                    ratio = margin.margin_ratio(self.cfg, l, px)
                    if ratio <= 1:
                        back = margin.liquidate(self.cfg, l, px, now)
                        self.state["cash"] += back
                        self.state["liquidations"].append({"ts": now, "position": p.id, "leg": f"{l.exchange}:{l.market}", "price": px, "loss": l.liquidation_loss})
                    elif ratio < self.cfg["margin"]["topup_trigger_ratio"]:
                        amt = margin.topup_amount(self.cfg, l, px)
                        if 0 < amt < self.state["cash"]:
                            self.state["cash"] -= amt + self.cfg["margin"]["transfer_fee_usd"]
                            l.margin += amt
                            self.state["warnings"].append({"ts": now, "position": p.id, "warning": f"margin ratio {ratio:.2f}: topped up {amt:.2f}"})

    # ---- execution ------------------------------------------------------------------------------------------
    def _fill(self, k, market, qty, now):
        try:
            b = self.book(market, k)
        except ExchangeError as e:
            return None, str(e)
        side = "buy" if qty > 0 else "sell"
        f = walk(b.asks if side == "buy" else b.bids, side, qty=abs(qty))
        if not f.filled:
            return None, "empty book"
        mid = (b.bids[0][0] + b.asks[0][0]) / 2
        fee = costs.fee_rate(self.cfg, k[0], market) * f.notional
        lat = costs.latency_bps(self.cfg, self.mkt.series(market, k).vol_h(now) if self.mkt.series(market, k) else None) / 1e4
        px = f.avg * (1 + lat if side == "buy" else 1 - lat)
        return {"qty": math.copysign(f.filled, qty), "px": px, "mid": mid, "fee": fee, "slippage": abs(px - mid) * f.filled,
                "levels": f.levels, "complete": f.complete}, None

    def open(self, cand, notional, now):
        if cand["type"] == "spot_perp":
            k, sgn = cand["legs"]["perp"]
            plan = [(k, "perp", sgn), (k, "spot", cand["legs"]["spot"][1])]
        else:
            plan = [(cand["legs"]["short"], "perp", -1), (cand["legs"]["long"], "perp", 1)]
        px = [self.mkt.price(m, k, now) for k, m, _ in plan]
        if any(x is None for x in px):
            return None
        qty = notional / float(np.mean(px))
        if self.s.p.get("execution") == "maker_taker":
            return self._post_maker(cand, plan, qty, notional, now)
        return self._open_plan(cand, plan, qty, now, {})

    def _log_maker(self, now, event, key, **kw):
        self.state.setdefault("maker_orders", []).append({"ts": now, "event": event, "key": key, **kw})

    def _hedge_capacity(self, plan, mi, qty):
        """Base quantity the other leg(s) can take now (book depth); a maker fill never exceeds it."""
        cap = qty
        for i, (k, m, sgn) in enumerate(plan):
            if i != mi:
                try:
                    b = self.book(m, k)
                    cap = min(cap, walk(b.asks if sgn > 0 else b.bids, "buy" if sgn > 0 else "sell", qty=qty).filled)
                except (ExchangeError, IndexError):
                    return 0.0
        return cap

    def _post_maker(self, cand, plan, qty, notional, now):
        mi = execution.maker_leg(self.cfg, [(k, m) for k, m, _ in plan], cand["asset"])
        k, m, sgn = plan[mi]
        qty = self._hedge_capacity(plan, mi, qty)
        if qty <= 0:
            self._log_maker(now, "not_posted", cand["key"], error="no hedge liquidity")
            return None
        try:
            b = self.book(m, k)
            limit = b.bids[0][0] if sgn > 0 else b.asks[0][0]          # join the touch on our side
        except (ExchangeError, IndexError) as e:
            self._log_maker(now, "not_posted", cand["key"], error=str(e)[:120])
            return None
        self.pending.append({"kind": "open", "cand": cand, "plan": plan, "qty": qty, "mi": mi, "side": sgn, "limit": limit,
                             "placed": now, "need": portfolio.capital_need(cand, notional, self.s.p["leverage"]), "notional": notional})
        self._log_maker(now, "posted", cand["key"], leg=f"{k[0]}:{m}", side=sgn, limit=limit, qty=qty)
        return None

    def _maker_fill(self, k, m, side, limit, qty, now):
        try:
            b = self.book(m, k)
            hit = execution.book_fills(self.cfg, side, limit, b.bids[0][0], b.asks[0][0])
        except (ExchangeError, IndexError):
            return None
        if not hit or self.rng.random() >= self.mk["fill_prob"]:
            return None
        return {"qty": math.copysign(abs(qty), side), "px": limit, "mid": limit, "slippage": 0.0, "levels": 0, "complete": True,
                "fee": costs.fee_rate(self.cfg, k[0], m, maker=True) * abs(qty) * limit, "maker": True}

    def process_pending(self, now):
        keep = []
        for o in self.pending:
            age_h = (now - o["placed"]) / HOUR_MS
            if o["kind"] == "open":
                k, m, sgn = o["plan"][o["mi"]]
                # partial maker fill sized to what can be hedged right now; the rest of the resting order is cancelled
                q = self._hedge_capacity(o["plan"], o["mi"], o["qty"]) if now > o["placed"] else 0.0
                fl = self._maker_fill(k, m, sgn, o["limit"], q, now) if q > 0 else None
                if fl:
                    self._log_maker(now, "filled", o["cand"]["key"], age_h=age_h)
                    p = self._open_plan(o["cand"], o["plan"], q, now, {o["mi"]: fl})
                    if p:
                        p.meta["execution"] = {"mode": "maker_taker", "maker_leg": f"{k[0]}:{m}", "entry_wait_h": age_h}
                elif age_h >= self.mk["timeout_h"]:
                    self._log_maker(now, "expired", o["cand"]["key"])
                else:
                    keep.append(o)
            else:
                p = o["pos"]
                if p not in self.positions:
                    continue
                l = p.legs[o["mi"]]
                fl = self._maker_fill((l.exchange, l.asset), l.market, -1 if l.qty > 0 else 1, o["limit"], l.qty, now) if now > o["placed"] else None
                if fl:
                    self._log_maker(now, "filled", p.meta.get("key"), kind="close", age_h=age_h)
                    self._close_leg(l, now, fl)
                    self.close(p, now, o["reason"])
                elif age_h >= self.mk["timeout_h"]:
                    self._log_maker(now, "expired", p.meta.get("key"), kind="close")
                    p.meta["maker_close_expired"] = True
                    self.close(p, now, o["reason"])
                else:
                    keep.append(o)
        self.pending = keep

    def request_close(self, p, now, reason):
        """Risk exits (liquidation, basis stop) and expired maker exits are taker; others rest a passive order first."""
        if self.s.p.get("execution") != "maker_taker" or reason in ("leg_liquidated", "basis_stop") or p.meta.get("maker_close_expired"):
            self.pending = [o for o in self.pending if o.get("pos") is not p]
            return self.close(p, now, reason)
        if any(o.get("pos") is p for o in self.pending):
            return None
        mi = execution.maker_leg(self.cfg, [((l.exchange, l.asset), l.market) for l in p.legs], p.asset)
        l = p.legs[mi]
        try:
            b = self.book(l.market, (l.exchange, l.asset))
            limit = b.asks[0][0] if l.qty > 0 else b.bids[0][0]
        except (ExchangeError, IndexError):
            return self.close(p, now, reason)
        self.pending.append({"kind": "close", "pos": p, "mi": mi, "reason": reason, "placed": now, "limit": limit})
        self._log_maker(now, "posted", p.meta.get("key"), kind="close", leg=f"{l.exchange}:{l.market}", limit=limit)

    def _open_plan(self, cand, plan, qty, now, fills):
        """Fill the legs, pre-determined (maker) fills first; later legs match the first leg's filled base quantity."""
        legs = []
        for n, i in enumerate(sorted(range(len(plan)), key=lambda i: i not in fills)):
            k, m, sgn = plan[i]
            want = sgn * (qty if n == 0 else abs(legs[0].qty))      # second leg matches what the first actually filled
            fl, err = (fills[i], None) if i in fills else self._fill(k, m, want, now)
            if fl is None:
                self.state["warnings"].append({"ts": now, "key": cand["key"], "warning": f"leg {k}:{m} failed: {err}; unwinding"})
                for l in legs:
                    self._close_leg(l, now)
                return None
            sp = self.mkt.specs[k]
            l = Leg(k[0], k[1], m, sp.native if m == "perp" else sp.spot_native, fl["qty"], fl["px"], fl["mid"], kind=sp.kind if m == "perp" else "linear",
                    contract_size=sp.contract_size if m == "perp" else 1.0, price_ref=sp.price_ref if m == "perp" else "mark",
                    fees=fl["fee"], slippage=fl["slippage"], open_ts=now)
            self.state["cash"] -= fl["fee"]
            if margin.needs_margin(l):
                l.margin = abs(l.qty) * l.entry_fill / self.s.p["leverage"]
                self.state["cash"] -= l.margin
            else:
                self.state["cash"] -= l.qty * l.entry_fill
            legs.append(l)
            self.state["fills"].append({"ts": now, "key": cand["key"], "leg": f"{k[0]}:{m}", "qty": fl["qty"], "px": fl["px"], "mid": fl["mid"],
                                        "fee": fl["fee"], "levels": fl["levels"], "complete": fl["complete"]})
        if len(legs) == 2 and abs(abs(legs[0].qty) - abs(legs[1].qty)) > 1e-9 * abs(legs[0].qty):
            self.state["warnings"].append({"ts": now, "key": cand["key"], "warning": f"hedge mismatch {legs[0].qty + legs[1].qty:.8f} base"})
        meta = {"key": cand["key"], "notional": abs(legs[0].qty) * legs[0].entry_mid, "expected_hourly_edge": cand["edge_hourly"],
                "sign": cand["sign"], "net_apr_at_entry": cand["net_apr"]}
        if cand["type"] == "spot_perp":
            meta["perp_key"] = cand["legs"]["perp"][0]
        else:
            meta["short_key"], meta["long_key"] = cand["legs"]["short"], cand["legs"]["long"]
        meta["next_settle"] = {}
        for l in legs:                       # schedule the first settlement from the snapshot seen at entry
            sn = self.mkt.snap.get((l.exchange, l.asset)) if l.market == "perp" else None
            if sn and sn.next_funding_ts:
                meta["next_settle"][l.exchange] = sn.next_funding_ts
                meta["next_settle"][f"expected_rate_{l.exchange}"] = sn.rate
        p = Position(f"PP{len(self.state['closed']) + len(self.positions) + 1}-{now}", cand["type"], cand["asset"], legs, now, meta)
        self.positions.append(p)
        return p

    def _close_leg(self, l, now, fl=None):
        k = (l.exchange, l.asset)
        fl, err = (fl, None) if fl else self._fill(k, l.market, -l.qty, now)
        if fl is None:
            px = self.leg_price(l)
            fl = {"px": px, "mid": px, "fee": costs.fee_rate(self.cfg, l.exchange, l.market) * abs(l.qty) * px, "slippage": 0.0}
            self.state["warnings"].append({"ts": now, "warning": f"close {k}:{l.market} used last price (book unavailable: {err})"})
        l.fees += fl["fee"]
        l.slippage += fl["slippage"]
        l.exit_fill, l.exit_mid, l.close_ts = fl["px"], fl["mid"], now
        self.state["cash"] -= fl["fee"]
        if l.market == "spot" and l.qty > 0:
            self.state["cash"] += l.qty * fl["px"]
        else:
            self.state["cash"] += l.margin + l.qty * (fl["px"] - l.entry_fill)
        l.margin = 0.0

    def close(self, p, now, reason):
        for l in p.legs:
            if l.open:
                self._close_leg(l, now)
        p.close_ts, p.exit_reason = now, reason
        self.s.notify_exit(p.meta.get("key"), now)
        self.positions.remove(p)
        self.state["closed"].append(p.summary())

    # ---- loop -----------------------------------------------------------------------------------------------
    def tick(self):
        now = self.clock()
        self.refresh()
        self.settle_due(now)
        self.margin_checks(now)
        if self.pending:
            self.process_pending(now)
        for p in list(self.positions):
            r = self.s.exit_reason(self.mkt, now, p)
            if r:
                self.request_close(p, now, r)
        pend = [(o["cand"], o["notional"]) for o in self.pending if o["kind"] == "open"]
        reserved = sum(o["need"] for o in self.pending if o["kind"] == "open")
        for cand, n in self.s.select(self.mkt, now, self.positions, self.equity(), self.state["cash"] - reserved, pend):
            self.open(cand, n, now)
        self.state["equity_curve"].append([now, self.equity()])
        self.state["equity_curve"] = self.state["equity_curve"][-5000:]
        self.save()

    def run(self, minutes, interval_s):
        end = time.monotonic() + minutes * 60
        sess = {"start": self.clock(), "ticks": 0, "version": getattr(self, "version", None)}

        def _stop(*_):
            self.stop = True
        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)
        while not self.stop and time.monotonic() < end:
            try:
                self.tick()
                sess["ticks"] += 1
            except Exception as e:        # a bad tick is logged; state is saved and the loop continues
                log.exception("tick failed")
                self.state["warnings"].append({"ts": self.clock(), "warning": f"tick error {type(e).__name__}: {e}"})
                self.save()
            if self.stop:
                break
            self.sleep(interval_s)
        for o in self.pending:             # resting paper orders do not outlive the session
            self._log_maker(self.clock(), "cancelled_session_end", o["cand"]["key"] if o["kind"] == "open" else o["pos"].meta.get("key"))
        self.pending = []
        sess["end"] = self.clock()
        sess["stopped_by_signal"] = self.stop
        self.state["sessions"].append(sess)
        self.save()
        return report(self.state)


def report(state) -> dict:
    fe = state["funding_events"]
    closed = state["closed"]
    eq = state["equity_curve"][-1][1] if state["equity_curve"] else state["cash"]
    exp = [e for e in fe if e.get("expected_payment") is not None]
    return {"paper_only": True, "capital": state["capital"], "equity": eq, "net_pnl": eq - state["capital"],
            "cash": state["cash"], "open_positions": len(state["open_positions"]), "closed_positions": len(closed),
            "funding_received": sum(e["payment"] for e in fe if e["payment"] > 0),
            "funding_paid": -sum(e["payment"] for e in fe if e["payment"] < 0),
            "settlements": len(fe), "estimated_settlements": sum(1 for e in fe if e["rate_source"] != "exchange_settled"),
            "expected_vs_realised": {"n": len(exp), "expected": sum(e["expected_payment"] for e in exp), "realised": sum(e["payment"] for e in exp)},
            "liquidations": len(state["liquidations"]), "warnings": len(state["warnings"]), "sessions": len(state["sessions"])}


def run_session(cfg, minutes, interval_s, exchange_names, assets, params, reset=False, history_days=45, version=None):
    if reset and os.path.exists(STATE):
        os.remove(STATE)
    store = Store(cfg["data"]["dir"])
    collect(cfg, store, exchange_names, assets, history_days)        # warm-up history for the strategy's statistics
    ad = {n: exchanges.get(n) for n in exchange_names}
    eng = PaperEngine(cfg, FundingStrategy(params, cfg), ad, store)
    eng.version = version
    eng.build_market(assets)
    return eng.run(minutes, interval_s)
