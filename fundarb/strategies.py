"""Funding-rate strategies. One parameterised engine expresses every researched family:
  mode=spot_perp   : long spot / short perp when funding > 0 (short spot via borrow / long perp when < 0, if allowed)
  mode=perp_perp   : short the higher-funding perp, long the lower one on another venue (same asset, base-matched)
  mode=both        : portfolio of both, ranked by risk-adjusted expected net return
  filter=none | mean_reversion (enter on extreme z, exit on normalisation) | momentum (persistent same-sign streak)
         | adaptive (entry hurdle scales with volatility and costs)
The rule IDs in comments refer to docs/strategies/funding_rules.md. Decisions use only settled funding up to t
(projected rates are not reconstructible historically, see FR-BT-02) and prices that have printed by t."""
from __future__ import annotations

import itertools
import math

import numpy as np

from . import costs, execution, forecast, portfolio
from .models import HOUR_MS

DEFAULTS = {
    "mode": "both",
    "filter": "none",
    "forecast": "mean",              # FR-FC-01: forecaster used to estimate forward funding
    "lookback_settlements": 21,       # ~7 days of 8h settlements (hourly venues use lookback_h instead)
    "lookback_h": 168,
    "horizon_h": 168,                 # FR-EN-02: costs are amortised over this expected holding period
    "entry_min_apr": 0.12,            # FR-EN-01: minimum expected NET APR on notional after round-trip costs
    "exit_apr": 0.0,                  # FR-EX-01: exit when forecast gross carry APR falls below this
    "min_hold_h": 24,                 # FR-EX-03: avoid churn (risk exits ignore it)
    "max_hold_h": 2160,               # FR-EX-02
    "max_breakeven_settlements": 9,   # FR-EN-03
    "min_persistence": 0.6,           # FR-EN-04: share of lookback settlements with the carry's sign
    "basis_stop_bps": 150,            # FR-RK-03: spot-perp basis divergence stop
    "entry_max_basis_bps": 50,        # FR-RK-03: do not enter a spot-perp pair already this far apart
    "reentry_cooldown_h": 24,         # FR-EX-04: no re-entry into the same pair right after an exit (anti-churn)
    "allow_short_spot": False,        # FR-SP-02: negative-funding spot short needs borrow -> off by default
    "z_entry": 2.0, "z_exit": 0.5, "z_window": 90,
    "momentum_streak": 6,
    "adaptive_k": 1.0,
    "max_positions": 4, "max_position_pct": 0.3, "max_asset_pct": 0.5, "max_exchange_pct": 0.6, "min_score": 0.0,
    "leverage": 3.0,                  # FR-RK-01
    "execution": "taker",             # FR-COST-03: taker | maker_taker (one passive leg, taker hedge on fill)
    "forecast_shrink": 0.0,           # FR-FC-02: weight pulling each forecast toward the series' long-run mean
    "shrink_prior_h": 2160,           # long-run window for the shrinkage prior (90 days, settled history only)
}


def round_trip_cost_frac(cfg, mkt, legs, asset, notional, t, execution_mode="taker"):
    """Open + close cost as a fraction of notional for the given legs [(exchange_key, market)].
    maker_taker: the leg chosen by execution.maker_leg is costed as a passive fill on both entry and exit."""
    mi = execution.maker_leg(cfg, legs, asset) if execution_mode == "maker_taker" else None
    tot = 0.0
    for i, (k, market) in enumerate(legs):
        if i == mi:
            c = execution.maker_cost(cfg, k[0], market, asset, notional)
        else:
            s = mkt.series(market, k)
            hv = s.volume_usd(t) if s else None
            vol = s.vol_h(t) if s else None
            c = costs.leg_cost(cfg, k[0], market, asset, notional, hv, None, vol)
        tot += c["fee"] + c["slippage"]
    return 2 * tot / notional


class FundingStrategy:
    def __init__(self, params: dict | None, cfg: dict, name="funding"):
        self.p = {**DEFAULTS, **(params or {})}
        self.cfg = cfg
        self.name = name
        self._fc = {}
        self.last_exit: dict[str, int] = {}

    def notify_exit(self, key, t):
        self.last_exit[key] = t

    # ---- forecasting (cached per new settlement) --------------------------------------------------------------
    def fc(self, mkt, k, t):
        f = mkt.funding[k]
        j = f.upto(t)
        c = self._fc.get(k)
        if c and c[0] == j:
            return c[1]
        if j < 3:
            v = None
        else:
            iv = float(np.median(f.interval[max(0, j - 10):j]))
            n = max(3, int(min(self.p["lookback_settlements"] * 8 / iv if iv < 8 else self.p["lookback_settlements"], 24 * 30)))
            n = max(n, int(self.p["lookback_h"] / iv))
            x = f.hourly[max(0, j - max(n, self.p["z_window"])):j]
            xs = x[-n:]
            pred = forecast.predict(xs, self.p["forecast"], window=len(xs))
            if self.p["forecast_shrink"] > 0:          # counter selection bias: ranking on a forecast picks its errors
                prior = f.hourly[max(0, j - int(self.p["shrink_prior_h"] / iv)):j].mean()
                pred = forecast.shrink(pred, prior, self.p["forecast_shrink"])
            zw = x[-self.p["z_window"]:]
            sd = zw.std()
            streak = 0
            for v_ in xs[::-1]:
                if np.sign(v_) != np.sign(xs[-1]) or v_ == 0:
                    break
                streak += 1
            v = {"pred": pred, "pos_frac": float((xs > 0).mean()), "z": float((xs[-1] - zw.mean()) / sd) if sd > 0 else 0.0,
                 "streak": streak, "last": float(xs[-1]), "std": float(xs.std()), "interval": iv,
                 "trend": float(xs[-3:].mean() - xs[:3].mean()) if len(xs) >= 6 else 0.0}
        self._fc[k] = (j, v)
        return v

    # ---- candidate generation ---------------------------------------------------------------------------------
    def _filter_ok(self, fcs, sign):
        flt = self.p["filter"]
        if flt == "mean_reversion":
            return any(f["z"] * sign >= self.p["z_entry"] for f in fcs)
        if flt == "momentum":
            return any(f["streak"] >= self.p["momentum_streak"] and np.sign(f["last"]) == sign and f["trend"] * sign >= 0 for f in fcs)
        return True

    def _hurdle(self, mkt, k, t, rt):
        h = self.p["entry_min_apr"]
        if self.p["filter"] == "adaptive":
            s = mkt.perp[k]
            v_now, v_ref = s.vol_h(t, 72), s.vol_h(t, 24 * 60)
            if v_now and v_ref:
                h *= (v_now / v_ref) ** self.p["adaptive_k"]
            h += rt * 8760 / self.p["horizon_h"] * 0.5        # costlier venues need more edge
        return h

    def candidates(self, mkt, t) -> list[dict]:
        P = self.p
        out = []
        keys = [k for k in mkt.keys() if mkt.price("perp", k, t) is not None]
        fcs = {k: self.fc(mkt, k, t) for k in keys}
        if P["mode"] in ("spot_perp", "both"):
            for k in keys:
                f = fcs[k]
                if not f or k not in mkt.spot or mkt.price("spot", k, t) is None:
                    continue
                sign = 1 if f["pred"] > 0 else -1          # +1: short perp receives
                edge = abs(f["pred"])
                if sign < 0:
                    if not P["allow_short_spot"] or not costs.borrow_available(self.cfg, k[1]):
                        continue
                    edge -= costs.per_asset(self.cfg["borrow"]["apr"], k[1]) / 8760
                ps, pp = mkt.price("spot", k, t), mkt.price("perp", k, t)
                if abs(pp / ps - 1) * 1e4 > P["entry_max_basis_bps"]:
                    continue
                persist = f["pos_frac"] if sign > 0 else 1 - f["pos_frac"]
                rt = round_trip_cost_frac(self.cfg, mkt, [(k, "perp"), (k, "spot")], k[1], 10_000, t, P["execution"])
                c = self._cand(mkt, t, "spot_perp", k[1], [k], {"perp": (k, -sign), "spot": (k, sign)}, edge, rt, persist,
                               f["interval"], [f], sign, f["std"])
                if c:
                    out.append(c)
        if P["mode"] in ("perp_perp", "both"):
            by_asset = {}
            for k in keys:
                if fcs[k]:
                    by_asset.setdefault(k[1], []).append(k)
            for asset, ks in by_asset.items():
                for a, b in itertools.combinations(ks, 2):
                    hi, lo = (a, b) if fcs[a]["pred"] >= fcs[b]["pred"] else (b, a)
                    edge = fcs[hi]["pred"] - fcs[lo]["pred"]
                    if edge <= 0:
                        continue
                    rt = round_trip_cost_frac(self.cfg, mkt, [(hi, "perp"), (lo, "perp")], asset, 10_000, t, P["execution"])
                    persist = self._diff_persistence(mkt, hi, lo, t)
                    c = self._cand(mkt, t, "perp_perp", asset, [hi, lo], {"short": hi, "long": lo}, edge, rt, persist,
                                   fcs[hi]["interval"], [fcs[hi]], 1,                # break-even counted in receiving-leg settlements
                                   math.hypot(fcs[hi]["std"], fcs[lo]["std"]))
                    if c:
                        out.append(c)
        return out

    def _diff_persistence(self, mkt, hi, lo, t, n=None):
        """Share of recent settlements on `hi` where hi's hourly rate exceeded lo's latest settled hourly rate."""
        fh, fl = mkt.funding[hi], mkt.funding[lo]
        jh, jl = fh.upto(t), fl.upto(t)
        n = n or max(self.p["lookback_settlements"], 8)
        if jh < 3 or jl < 1:
            return 0.0
        th, xh = fh.t[max(0, jh - n):jh], fh.hourly[max(0, jh - n):jh]
        il = np.searchsorted(fl.t[:jl], th, side="right") - 1
        ok = il >= 0
        if not ok.any():
            return 0.0
        return float((xh[ok] > fl.hourly[il[ok]]).mean())

    def _cand(self, mkt, t, typ, asset, ks, legs, edge, rt, persist, interval, fcs, sign, fvol):
        P = self.p
        H = P["horizon_h"]
        net_apr = (edge * H - rt) / H * 8760
        be = rt / (edge * interval) if edge > 0 else math.inf
        # limit is in 8h-equivalent settlements so 1h venues are not held to an 8x stricter bar
        ok = (net_apr >= self._hurdle(mkt, ks[0], t, rt) and be * interval / 8 <= P["max_breakeven_settlements"]
              and persist >= P["min_persistence"] and self._filter_ok(fcs, sign))
        if not ok:
            return None
        key = f"{typ}:{asset}:" + "/".join(k[0] for k in ks)
        if t - self.last_exit.get(key, -10 ** 15) < P["reentry_cooldown_h"] * HOUR_MS:
            return None
        risk = 1 + fvol * 8760 * 2
        return {"key": key, "type": typ, "asset": asset, "legs": legs, "exchanges": sorted({k[0] for k in ks}),
                "edge_hourly": edge, "rt_cost": rt, "net_apr": net_apr, "breakeven_settlements": be, "persistence": persist,
                "score": net_apr * persist / risk, "sign": sign}

    # ---- exits ------------------------------------------------------------------------------------------------
    def exit_reason(self, mkt, t, pos) -> str | None:
        P = self.p
        held = (t - pos.open_ts) / HOUR_MS
        if any(l.liquidated for l in pos.legs):
            return "leg_liquidated"
        if held >= P["max_hold_h"]:
            return "max_hold"
        if pos.type == "spot_perp":
            k = pos.meta["perp_key"]
            ps, pp = mkt.price("spot", k, t), mkt.price("perp", k, t)
            if ps and pp and abs(pp / ps - 1) * 1e4 > P["basis_stop_bps"]:
                return "basis_stop"
            f = self.fc(mkt, k, t)
            carry = (f["pred"] * pos.meta["sign"]) if f else 0
        else:
            fs, fl = self.fc(mkt, pos.meta["short_key"], t), self.fc(mkt, pos.meta["long_key"], t)
            carry = (fs["pred"] - fl["pred"]) if fs and fl else 0
            f = fs
        if held < P["min_hold_h"]:
            return None
        if carry * 8760 < P["exit_apr"]:
            return "carry_below_exit"
        if P["filter"] == "mean_reversion" and f and f["z"] * pos.meta.get("sign", 1) < P["z_exit"]:
            return "z_normalised"
        if P["filter"] == "momentum" and f and np.sign(f["last"]) != pos.meta.get("sign", 1):
            return "momentum_flip"
        return None

    def select(self, mkt, t, open_positions, equity, free_cash, pending=()):
        cands = self.candidates(mkt, t)
        lim = {k: self.p[k] for k in ("max_positions", "max_position_pct", "max_asset_pct", "max_exchange_pct", "min_score")}
        return portfolio.allocate(cands, equity, free_cash, open_positions, lim, self.p["leverage"], pending)
