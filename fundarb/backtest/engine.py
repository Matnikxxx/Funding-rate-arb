"""Event-driven funding backtester. Per hourly step t (bar close times):
  1. arrive pending collateral transfers
  2. settle funding for every perp leg whose venue settled in (t_prev, t] - per-leg, per-venue, only if the leg
     qualifies under the settlement rule (mechanics.qualifies), using the settled rate and the reference price at the
     settlement time; borrow cost accrues on spot shorts
  3. margin: intra-bar worst-price liquidation checks per exchange account (isolated or cross), collateral top-ups
  4. strategy exits, then entries (decisions see only data printed by t)
  5. execution at t + latency: fees, spread, impact, latency drift, participation cap (partial fills), random missed
     fills and venue outages (missing data = venue unavailable); hedge legs are matched in base units after lot rounding
  6. mark-to-market equity
With execution=maker_taker (fundarb/execution.py) entries and discretionary exits first rest a passive order on one leg;
it fills only when a LATER bar trades through it (checked at that bar's close, so no look-ahead), then the other leg is
hedged with a taker order at that close. Unfilled entries are cancelled after timeout_h; exits fall back to taker.
Capital for resting entries is reserved. Risk exits (liquidation, basis stop, end of test) are always taker.
Funding income and price (basis) P&L are tracked separately on every leg."""
from __future__ import annotations

import math

import numpy as np

from .. import costs, execution, margin, mechanics, portfolio
from ..models import HOUR_MS
from ..positions import Leg, Position


class Broker:
    def __init__(self, cfg, ds, rng):
        self.cfg, self.ds, self.rng = cfg, ds, rng
        self.outage_p = cfg["backtest"].get("outage_prob_per_hour", 0.0)
        self.events = []
        self._down = {}

    def venue_up(self, ex, t):
        if self.outage_p <= 0:
            return True
        if (ex, t) not in self._down:
            self._down[(ex, t)] = self.rng.random() >= self.outage_p
        return self._down[(ex, t)]

    def step(self, k, market):
        sp = self.ds.specs[k]
        if market == "perp":
            return (sp.lot or 0) * (sp.contract_size or 1) or 1e-8
        return 1e-8

    def quote(self, k, market, t, qty):
        """Fill price, slippage cost, fee for a signed qty (buy > 0). None when the venue/data is unavailable."""
        s = self.ds.series(market, k)
        mid = s.price(t) if s else None
        if mid is None or not self.venue_up(k[0], t):
            return None
        notional = abs(qty) * mid
        c = costs.leg_cost(self.cfg, k[0], market, k[1], notional, s.volume_usd(t), None, s.vol_h(t))
        px = mid * (1 + math.copysign(c["slip_bps"] / 1e4, qty))
        return {"mid": mid, "px": px, "fee": c["fee"], "slippage": abs(px - mid) * abs(qty)}

    def max_qty(self, k, market, t):
        s = self.ds.series(market, k)
        hv, p = s.volume_usd(t), s.price(t)
        if hv is None or not p:
            return math.inf
        return self.cfg["costs"]["max_participation"] * hv / p

    def missed(self):
        return self.rng.random() < self.cfg["costs"].get("missed_fill_prob", 0.0)


class Engine:
    def __init__(self, cfg, ds, strategy, capital=None, seed=None, record_curve=True):
        self.cfg, self.ds, self.s = cfg, ds, strategy
        self.capital = capital or cfg["backtest"]["capital"]
        self.cash = self.capital
        self.rng = np.random.default_rng(cfg["backtest"]["seed"] if seed is None else seed)
        self.broker = Broker(cfg, ds, self.rng)
        self.positions: list[Position] = []
        self.closed: list[Position] = []
        self.transfers = []        # (arrive_ts, leg, amount)
        self.curve = []
        self.events = []
        self.buffer = cfg["settlement"]["buffer_s"] * 1000
        self.lat = int(cfg["costs"]["latency_ms"])
        self.mode = cfg["margin"]["mode"]
        self.leverage = strategy.p.get("leverage", cfg["margin"]["leverage"])
        self.transfer_fees = 0.0
        self.margin_util = []
        self._n = 0
        self.record_curve = record_curve
        self.exec = strategy.p.get("execution", "taker")
        self.mk = execution.params(cfg)
        self.pending = []          # resting maker orders: {"kind": "open"|"close", ...}

    # ---- accounting helpers -------------------------------------------------------------------------------------
    def price(self, l: Leg, t):
        return self.ds.price(l.market, (l.exchange, l.asset), t)

    def last_price(self, l: Leg, t):
        s = self.ds.series(l.market, (l.exchange, l.asset))
        i = s.last_idx(t)
        return float(s.close[i]) if i >= 0 else l.entry_mid

    def equity(self, t):
        return self.cash + sum(l.value(self.last_price(l, t)) for p in self.positions for l in p.legs if l.open) + \
            sum(a for _, _, a in self.transfers)

    # ---- funding ------------------------------------------------------------------------------------------------
    def settle(self, t_prev, t):
        for p in self.positions:
            for l in p.legs:
                if l.market == "spot" and l.qty < 0 and l.open:          # borrow cost on spot shorts, hourly
                    c = costs.borrow_cost(self.cfg, l.asset, abs(l.qty) * self.last_price(l, t), (t - t_prev) / HOUR_MS)
                    l.borrow += c
                    l.margin -= c
                if l.market != "perp" or not l.open:
                    continue
                k = (l.exchange, l.asset)
                f = self.ds.funding[k]
                for i in f.between(t_prev, t):
                    ts, rate = int(f.t[i]), float(f.rate[i])
                    ref = f.mark[i] if np.isfinite(f.mark[i]) else (self.ds.perp[k].price(ts) or self.last_price(l, ts))
                    pay = mechanics.payment(l.qty, ref, rate, l.kind, l.contract_size)
                    if l.kind == "inverse":
                        pay *= ref
                    if not mechanics.qualifies(l.open_ts, l.close_ts, ts, self.buffer, receiving=pay > 0):
                        self.events.append({"ts": ts, "event": "settlement_not_qualified", "position": p.id, "leg": l.exchange})
                        continue
                    l.margin += pay
                    l.settlements += 1
                    if pay >= 0:
                        l.funding_received += pay
                    else:
                        l.funding_paid += -pay
                    l.funding_log.append((ts, rate, ref, pay))

    # ---- margin -------------------------------------------------------------------------------------------------
    def margin_step(self, t):
        for arr, l, amt in [x for x in self.transfers if x[0] <= t]:
            if l.open:
                l.margin += amt
            else:
                self.cash += amt
        self.transfers = [x for x in self.transfers if x[0] > t]
        by_ex = {}
        for p in self.positions:
            for l in p.legs:
                if l.open:
                    by_ex.setdefault(l.exchange, []).append((p, l))
        for ex, pls in by_ex.items():
            worst = {}
            for p, l in pls:
                s = self.ds.series(l.market, (l.exchange, l.asset))
                i = s.idx(t)
                lo, hi = (s.low[i], s.high[i]) if i >= 0 else (self.last_price(l, t),) * 2
                worst[id(l)] = (lo, hi)
            if self.mode == "cross":
                spot_val = sum(l.qty * worst[id(l)][0] for _, l in pls if l.market == "spot" and l.qty > 0)
                wp = {id(l): (worst[id(l)][0] if l.qty > 0 else worst[id(l)][1]) for _, l in pls}
                if margin.check_cross(self.cfg, [l for _, l in pls], wp, spot_val):
                    for p, l in pls:
                        if margin.needs_margin(l):
                            self._liquidate(p, l, wp[id(l)], t)
                continue
            for p, l in pls:
                lp = margin.check_isolated(self.cfg, l, *worst[id(l)])
                if lp is not None:
                    self._liquidate(p, l, lp, t)
                elif margin.needs_margin(l):
                    px = self.last_price(l, t)
                    self.margin_util.append(margin.margin_ratio(self.cfg, l, px))
                    amt = margin.topup_amount(self.cfg, l, px)
                    pending = any(x[1] is l for x in self.transfers)
                    if amt > 0 and not pending and self.cash > amt + self.cfg["margin"]["transfer_fee_usd"]:
                        fee = self.cfg["margin"]["transfer_fee_usd"]
                        self.cash -= amt + fee
                        self.transfer_fees += fee
                        self.transfers.append((t + int(self.cfg["margin"]["transfer_delay_h"] * HOUR_MS), l, amt))
                        self.events.append({"ts": t, "event": "collateral_topup", "position": p.id, "leg": l.exchange, "amount": amt})

    def _liquidate(self, p, l, px, t):
        back = margin.liquidate(self.cfg, l, px, t)
        self.cash += back
        self.events.append({"ts": t, "event": "liquidation", "position": p.id, "leg": f"{l.exchange}:{l.market}", "price": px,
                            "loss": l.liquidation_loss})

    # ---- execution ----------------------------------------------------------------------------------------------
    def _fill_leg(self, k, market, qty, t):
        q = self.broker.quote(k, market, t, qty)
        if q is None or self.broker.missed():
            return None
        return q

    @staticmethod
    def _plan(cand):
        if cand["type"] == "spot_perp":
            k, sign = cand["legs"]["perp"]
            return [(k, "perp", sign), (k, "spot", cand["legs"]["spot"][1])]
        return [(cand["legs"]["short"], "perp", -1), (cand["legs"]["long"], "perp", 1)]

    def open_position(self, cand, notional, t):
        sized = self._size(cand, notional, t)
        if sized is None:
            return None
        plan, qty, prices = sized
        if self.exec != "maker_taker":
            return self._open_legs(cand, plan, qty, prices, t, {})
        mi = execution.maker_leg(self.cfg, [(k, m) for k, m, _ in plan], cand["asset"])
        k, m, sgn = plan[mi]
        if not self.broker.venue_up(k[0], t):
            self.events.append({"ts": t, "event": "maker_not_posted_venue_down", "key": cand["key"]})
            return None
        self.pending.append({"kind": "open", "cand": cand, "notional": notional, "plan": plan, "qty": qty, "prices": prices, "mi": mi,
                             "side": sgn, "limit": execution.limit_price(self.cfg, prices[mi], sgn, cand["asset"]), "placed": t,
                             "need": portfolio.capital_need(cand, notional, self.leverage)})
        self.events.append({"ts": t, "event": "maker_posted", "key": cand["key"], "leg": f"{k[0]}:{m}"})
        return None

    def _size(self, cand, notional, t):
        ds, br = self.ds, self.broker
        plan = self._plan(cand)
        prices = [ds.price(m, k, t) for k, m, _ in plan]
        if any(p is None for p in prices):
            return None
        qty = notional / np.mean(prices)
        qty = min([qty] + [br.max_qty(k, m, t) for k, m, _ in plan])
        step = max(br.step(k, m) for k, m, _ in plan)              # both legs must be expressible in base units
        qty = math.floor(qty / step + 1e-9) * step
        if qty <= 0 or qty * np.mean(prices) < 10:
            self.events.append({"ts": t, "event": "entry_skipped_size", "key": cand["key"]})
            return None
        if qty < notional / np.mean(prices) * 0.999:
            self.events.append({"ts": t, "event": "partial_fill_liquidity_cap", "key": cand["key"], "filled_frac": qty * np.mean(prices) / notional})
        return plan, qty, prices

    def _open_legs(self, cand, plan, qty, prices, t, fills):
        """Execute the legs; `fills` maps a plan index to an already-determined (maker) fill, executed first."""
        ds = self.ds
        te = t + self.lat
        legs = []
        for i in sorted(range(len(plan)), key=lambda i: i not in fills):
            k, m, sgn = plan[i]
            q = fills.get(i) or self._fill_leg(k, m, sgn * qty, t)
            if q is None:
                self.events.append({"ts": t, "event": "leg_fill_failed", "key": cand["key"], "leg": f"{k[0]}:{m}", "unwound": len(legs)})
                for l in legs:                                       # unwind the already-filled leg (costs are real)
                    self._close_leg(l, t, force=True)
                if legs:
                    pos = Position(f"P{self._n}-failed", cand["type"], cand["asset"], legs, te, {"key": cand["key"]}, te, "leg_fill_failed")
                    self._n += 1
                    self.closed.append(pos)
                return None
            sp = ds.specs[k]
            l = Leg(k[0], k[1], m, sp.native if m == "perp" else (sp.spot_native or ""), sgn * qty, q["px"], q["mid"],
                    kind=sp.kind if m == "perp" else "linear", contract_size=sp.contract_size if m == "perp" else 1.0,
                    price_ref=sp.price_ref if m == "perp" else "mark", fees=q["fee"], slippage=q["slippage"], open_ts=te)
            self.cash -= q["fee"]
            if margin.needs_margin(l):
                l.margin = qty * q["px"] / self.leverage
                self.cash -= l.margin
            else:
                self.cash -= qty * q["px"]
            legs.append(l)
        meta = {"key": cand["key"], "notional": qty * np.mean(prices), "expected_hourly_edge": cand["edge_hourly"], "sign": cand["sign"],
                "net_apr_at_entry": cand["net_apr"], "rt_cost": cand["rt_cost"], "breakeven_settlements": cand["breakeven_settlements"],
                "persistence": cand["persistence"]}
        if cand["type"] == "spot_perp":
            meta["perp_key"] = cand["legs"]["perp"][0]
        else:
            meta["short_key"], meta["long_key"] = cand["legs"]["short"], cand["legs"]["long"]
        pos = Position(f"P{self._n}", cand["type"], cand["asset"], legs, te, meta)
        self._n += 1
        self.positions.append(pos)
        return pos

    def _close_leg(self, l: Leg, t, force=False, q=None):
        k = (l.exchange, l.asset)
        q = q or self.broker.quote(k, l.market, t, -l.qty)
        if q is None:
            if not force:
                return False
            px = self.last_price(l, t)                              # forced unwind at last price + double slippage
            q = {"mid": px, "px": px * (1 - math.copysign(0.002, l.qty)), "fee": costs.fee_rate(self.cfg, l.exchange, l.market) * abs(l.qty) * px}
            q["slippage"] = abs(q["px"] - px) * abs(l.qty)
        l.fees += q["fee"]
        l.slippage += q["slippage"]
        l.exit_fill, l.exit_mid, l.close_ts = q["px"], q["mid"], t + self.lat
        self.cash -= q["fee"]
        if l.market == "spot" and l.qty > 0:
            self.cash += l.qty * q["px"]
        else:
            self.cash += l.margin + l.qty * (q["px"] - l.entry_fill)
        l.margin = 0.0
        return True

    # ---- passive (maker) orders -----------------------------------------------------------------------------
    RISK_EXITS = ("leg_liquidated", "basis_stop", "end_of_test")

    def _maker_fill(self, k, market, side, limit, qty, t):
        """Maker fill dict if the bar closing at t traded through `limit` (and the queue draw succeeds), else None."""
        s = self.ds.series(market, k)
        i = s.idx(t) if s else -1
        if i < 0 or not self.broker.venue_up(k[0], t):
            return None
        if not execution.bar_fills(self.cfg, side, limit, float(s.low[i]), float(s.high[i])):
            return None
        if self.rng.random() >= self.mk["fill_prob"]:
            return None
        fee = costs.fee_rate(self.cfg, k[0], market, maker=True) * abs(qty) * limit
        return {"mid": limit, "px": limit, "fee": fee, "slippage": 0.0, "maker": True}

    def process_pending(self, t):
        keep = []
        for o in self.pending:
            age_h = (t - o["placed"]) / HOUR_MS
            if o["kind"] == "open":
                k, m, sgn = o["plan"][o["mi"]]
                q = self._maker_fill(k, m, sgn, o["limit"], o["qty"], t) if age_h > 0 else None
                if q is not None:
                    self.events.append({"ts": t, "event": "maker_filled", "key": o["cand"]["key"], "kind": "open", "age_h": age_h})
                    prices = [self.ds.price(mm, kk, t) or px for (kk, mm, _), px in zip(o["plan"], o["prices"])]
                    pos = self._open_legs(o["cand"], o["plan"], o["qty"], prices, t, {o["mi"]: q})
                    if pos is None:
                        self.events.append({"ts": t, "event": "maker_hedge_failed", "key": o["cand"]["key"]})
                    else:
                        pos.meta["execution"] = {"mode": "maker_taker", "maker_leg": f"{k[0]}:{m}", "entry_wait_h": age_h}
                elif age_h >= self.mk["timeout_h"]:
                    self.events.append({"ts": t, "event": "maker_expired", "key": o["cand"]["key"], "kind": "open"})
                else:
                    keep.append(o)
            else:
                p = o["pos"]
                if p not in self.positions:
                    continue
                l = p.legs[o["mi"]]
                q = self._maker_fill((l.exchange, l.asset), l.market, -1 if l.qty > 0 else 1, o["limit"], l.qty, t) if age_h > 0 else None
                if q is not None:
                    self.events.append({"ts": t, "event": "maker_filled", "key": p.meta.get("key"), "kind": "close", "age_h": age_h})
                    self._close_leg(l, t, q=q)
                    self._finish_close(p, t, o["reason"])
                elif age_h >= self.mk["timeout_h"]:
                    self.events.append({"ts": t, "event": "maker_expired", "key": p.meta.get("key"), "kind": "close"})
                    p.meta["maker_close_expired"] = True
                    self.close_position(p, t, o["reason"])
                else:
                    keep.append(o)
        self.pending = keep

    def request_close(self, p, t, reason):
        """Exit: taker for risk exits (or after a maker exit expired); otherwise rest a passive order on one leg."""
        if self.exec != "maker_taker" or reason in self.RISK_EXITS or p.meta.get("maker_close_expired"):
            self.pending = [o for o in self.pending if o.get("pos") is not p]
            return self.close_position(p, t, reason)
        if any(o.get("pos") is p for o in self.pending):
            return False
        mi = execution.maker_leg(self.cfg, [((l.exchange, l.asset), l.market) for l in p.legs], p.asset)
        l = p.legs[mi]
        mid = self.last_price(l, t)
        self.pending.append({"kind": "close", "pos": p, "mi": mi, "reason": reason, "placed": t,
                             "limit": execution.limit_price(self.cfg, mid, -1 if l.qty > 0 else 1, p.asset)})
        self.events.append({"ts": t, "event": "maker_posted", "key": p.meta.get("key"), "kind": "close", "leg": f"{l.exchange}:{l.market}"})
        return False

    def reserved(self):
        return sum(o["need"] for o in self.pending if o["kind"] == "open")

    def _finish_close(self, p, t, reason):
        for l in p.legs:                    # hedge legs: taker, forced (never leave the maker leg's partner naked)
            if l.open:
                self._close_leg(l, t, force=True)
        p.close_ts, p.exit_reason = t + self.lat, reason
        self.s.notify_exit(p.meta.get("key"), t)
        self.positions.remove(p)
        self.closed.append(p)

    def close_position(self, p, t, reason):
        legs = [l for l in p.legs if l.open]
        if not all(self.broker.quote((l.exchange, l.asset), l.market, t, -l.qty) for l in legs) and reason != "end_of_test":
            self.events.append({"ts": t, "event": "close_deferred_venue_unavailable", "position": p.id})
            return False
        self._finish_close(p, t, reason)
        return True

    # ---- main loop ----------------------------------------------------------------------------------------------
    def run(self):
        grid = self.ds.grid
        every = max(1, int(self.cfg["backtest"].get("decision_every_h", 1)))
        t_prev = int(grid[0]) - HOUR_MS if len(grid) else 0
        for i, t in enumerate(grid):
            t = int(t)
            self.settle(t_prev, t)
            self.margin_step(t)
            if self.pending:
                self.process_pending(t)
            if i % every == 0:
                for p in list(self.positions):
                    r = self.s.exit_reason(self.ds, t, p)
                    if r:
                        self.request_close(p, t, r)
                eq = self.equity(t)
                pend = [(o["cand"], o["notional"]) for o in self.pending if o["kind"] == "open"]
                for cand, n in self.s.select(self.ds, t, self.positions, eq, self.cash - self.reserved(), pend):
                    self.open_position(cand, n, t)
            if self.record_curve:
                gross = sum(abs(l.qty) * self.last_price(l, t) for p in self.positions for l in p.legs if l.open)
                net_delta = sum(l.qty * self.last_price(l, t) for p in self.positions for l in p.legs if l.open)
                self.curve.append((t, self.equity(t), gross, net_delta))
            t_prev = t
        if len(grid):
            for o in self.pending:
                if o["kind"] == "open":
                    self.events.append({"ts": int(grid[-1]), "event": "maker_cancelled_end", "key": o["cand"]["key"]})
            self.pending = []
            for p in list(self.positions):
                self.close_position(p, int(grid[-1]), "end_of_test")
            if self.record_curve:
                self.curve.append((int(grid[-1]) + self.lat, self.equity(int(grid[-1])), 0.0, 0.0))
        return self.result()

    def result(self):
        from .metrics import summarize
        trades = [p.summary() for p in self.closed]
        return {"metrics": summarize(self, trades), "trades": trades, "events": self.events[-2000:],
                "event_counts": _count(self.events), "curve": self.curve,
                "synthetic_data": self.ds.synthetic, "coverage": self.ds.coverage(), "params": self.s.p,
                "data_fingerprint": self.ds.fingerprint}


def _count(events):
    c = {}
    for e in events:
        c[e["event"]] = c.get(e["event"], 0) + 1
    return c
