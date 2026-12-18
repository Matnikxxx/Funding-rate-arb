"""Funding opportunity scanner. Computes full round-trip economics per candidate from live snapshots plus settled
history, classifies every candidate, and ranks by risk-adjusted expected net return (never by headline APR).

Expected funding: the first settlement inside the horizon uses the exchange's projected rate (an estimate); later
settlements use the trailing settled mean (default 7d). Each leg counts its OWN settlement events (different intervals
are handled by counting real settlements, not by subtracting displayed percentages)."""
from __future__ import annotations

import itertools
import math

import numpy as np

from . import costs, mechanics
from .models import DAY_MS, HOUR_MS, FundingSnapshot, ContractSpec

CATEGORIES = ["spot_perp", "perp_perp", "negative_funding", "mean_reversion_candidate", "momentum_candidate",
              "insufficient_profit", "insufficient_liquidity", "excessive_basis_risk", "excessive_liquidation_risk", "stale_data"]


def hist_stats(events_df, now_ms, days=7, interval_h=8.0) -> dict:
    """Trailing statistics of SETTLED funding (ts <= now only): hourly-normalised mean/std, z of the last print,
    sign persistence, and the streak of consecutive same-sign settlements."""
    if events_df is None or len(events_df) == 0:
        return {"n": 0}
    d = events_df[(events_df["ts"] <= now_ms) & (events_df["ts"] > now_ms - days * DAY_MS)]
    if len(d) < 3:
        return {"n": len(d)}
    ih = d["interval_h"].fillna(interval_h).to_numpy() if "interval_h" in d else np.full(len(d), interval_h)
    h = d["rate"].to_numpy() / ih
    long = events_df[(events_df["ts"] <= now_ms) & (events_df["ts"] > now_ms - 30 * DAY_MS)]
    lh = long["rate"].to_numpy() / (long["interval_h"].fillna(interval_h).to_numpy() if "interval_h" in long else interval_h)
    sd = float(np.std(lh, ddof=1)) if len(lh) > 2 else float("nan")
    sign = np.sign(h[-1])
    streak = 0
    for x in h[::-1]:
        if np.sign(x) != sign or x == 0:
            break
        streak += 1
    return {"n": len(d), "mean_hourly": float(h.mean()), "std_hourly": float(np.std(h, ddof=1)), "last_hourly": float(h[-1]),
            "z_last": float((h[-1] - lh.mean()) / sd) if sd and sd > 0 else 0.0, "positive_frac": float((h > 0).mean()),
            "streak": streak, "trend": float(h[-3:].mean() - h[:3].mean()) if len(h) >= 6 else 0.0}


def _leg_rates(snap: FundingSnapshot, hist: dict):
    proj = snap.rate if snap.rate is not None else None
    later = hist.get("mean_hourly", None)
    later_interval = later * snap.interval_h if later is not None else proj
    return proj if proj is not None else later_interval, later_interval


def expected_leg(snap: FundingSnapshot, spec: ContractSpec, qty, price, hist, now, horizon_h):
    """USD funding expected for a signed qty over the horizon, settlement by settlement."""
    first_rate, later_rate = _leg_rates(snap, hist)
    if first_rate is None:
        return None
    times = mechanics.settlements_between(now, now + int(horizon_h * HOUR_MS), snap.interval_h, snap.next_funding_ts)
    ref = (snap.oracle if spec.price_ref == "oracle" and snap.oracle else None) or snap.mark or price
    flows = [mechanics.payment_usd(qty, ref, first_rate if i == 0 else later_rate, spec.kind, spec.contract_size) for i in range(len(times))]
    return {"settlements": len(times), "flows": flows, "total": float(sum(flows)), "projected_rate": first_rate,
            "est_rate": later_rate, "next_settlement": times[0] if times else snap.next_funding_ts}


def _checks(cfg, snaps, now, basis_bps):
    sc = cfg["scanner"]
    issues = []
    for s in snaps:
        if s.ts and now - s.ts > sc["stale_after_s"] * 1000:
            issues.append("stale_data")
        if s.volume_24h_usd is not None and s.volume_24h_usd < sc["min_volume_24h_usd"]:
            issues.append("insufficient_liquidity")
        if s.spread_bps is not None and s.spread_bps > sc["max_spread_bps"]:
            issues.append("insufficient_liquidity")
    if basis_bps is not None and abs(basis_bps) > sc["max_basis_bps"]:
        issues.append("excessive_basis_risk")
    lev = cfg["margin"]["leverage"]
    if costs.liquidation_move(lev, costs.mmr(cfg, sc["notional_usd"], snaps[0].asset)) < sc["max_liq_move_pct"]:
        issues.append("excessive_liquidation_risk")
    return issues


def _finish(o, cfg, hists, horizon_h):
    net = o["expected_funding"] - o["total_cost"]
    o["net_expected"] = net
    o["net_return_on_capital"] = net / o["capital_required"] if o["capital_required"] else 0.0
    o["net_apr_on_capital"] = o["net_return_on_capital"] * 8760 / horizon_h
    per_settle = o["receiving_flow_per_settlement"]
    o["break_even_settlements"] = mechanics.break_even_settlements(o["round_trip_cost"], per_settle)
    o["break_even_hours"] = mechanics.break_even_hours(o["round_trip_cost"], o["expected_funding"] / horizon_h if o["expected_funding"] > 0 else 0)
    persist = np.mean([h.get("positive_frac", 0.5) if o["direction_sign"].get(k, 1) > 0 else 1 - h.get("positive_frac", 0.5)
                       for k, h in hists.items()]) if hists else 0.5
    vol = np.mean([h.get("std_hourly", 0) or 0 for h in hists.values()]) if hists else 0
    o["persistence"] = float(persist)
    o["funding_vol_hourly"] = float(vol)
    risk = 1 + (vol * horizon_h * o["notional"] / max(o["capital_required"], 1e-9)) * 10 + (0.5 if o["issues"] else 0)
    o["score"] = float(o["net_apr_on_capital"] * persist / risk)
    tags = list(o["issues"])
    if any(h.get("z_last", 0) and abs(h["z_last"]) >= 2 for h in hists.values()):
        tags.append("mean_reversion_candidate")
    if any(h.get("streak", 0) >= 6 and h.get("trend", 0) * h.get("last_hourly", 0) > 0 for h in hists.values()):
        tags.append("momentum_candidate")
    if o["type"] == "spot_perp" and o["side"] == "short_spot_long_perp":
        tags.append("negative_funding")
    o["tags"] = sorted(set(tags))
    if o["issues"]:
        o["category"] = o["issues"][0]
    elif net <= 0:
        o["category"] = "insufficient_profit"
    elif o["type"] == "spot_perp" and o["side"] == "short_spot_long_perp":
        o["category"] = "negative_funding"
    else:
        o["category"] = o["type"]
    o["actionable"] = o["category"] in ("spot_perp", "perp_perp", "negative_funding")
    return o


def evaluate_spot_perp(cfg, snap: FundingSnapshot, spec: ContractSpec, hist: dict, now, horizon_h=None, notional=None):
    horizon_h = horizon_h or cfg["scanner"]["horizon_h"]
    notional = notional or cfg["scanner"]["notional_usd"]
    price = snap.mark or snap.mid
    if not price:
        return None
    probe = expected_leg(snap, spec, -notional / price, price, hist, now, horizon_h)     # short perp
    if probe is None:
        return None
    short_perp = probe["total"] >= 0
    qty_perp = -notional / price if short_perp else notional / price
    leg = probe if short_perp else expected_leg(snap, spec, qty_perp, price, hist, now, horizon_h)
    if not short_perp and not costs.borrow_available(cfg, spec.asset):
        issues = ["insufficient_profit"]
    else:
        issues = []
    hv = (snap.volume_24h_usd or 0) / 24
    c_perp = costs.leg_cost(cfg, spec.exchange, "perp", spec.asset, notional, hv, snap.spread_bps)
    c_spot = costs.leg_cost(cfg, spec.exchange, "spot", spec.asset, notional, hv, None)
    borrow = 0.0 if short_perp else costs.borrow_cost(cfg, spec.asset, notional, horizon_h)
    rt = 2 * (c_perp["fee"] + c_perp["slippage"] + c_spot["fee"] + c_spot["slippage"])
    lev = cfg["margin"]["leverage"]
    o = {"type": "spot_perp", "asset": spec.asset, "exchange": spec.exchange, "contract": spec.native, "spot": spec.spot_native,
         "side": "long_spot_short_perp" if short_perp else "short_spot_long_perp", "direction_sign": {spec.key: -1 if short_perp else 1},
         "notional": notional, "funding_rate": snap.rate, "rate_kind": snap.rate_kind, "interval_h": snap.interval_h,
         "next_settlement": snap.next_funding_ts, "normalised": mechanics.normalise(snap.rate or 0, snap.interval_h),
         "hist_mean_hourly": hist.get("mean_hourly"), "projected_rate": leg["projected_rate"], "est_rate": leg["est_rate"],
         "basis_bps": snap.basis_bps, "spread_bps": snap.spread_bps, "volume_24h_usd": snap.volume_24h_usd,
         "open_interest_usd": snap.open_interest_usd, "horizon_h": horizon_h, "settlements": leg["settlements"],
         "expected_funding": leg["total"], "fees": 2 * (c_perp["fee"] + c_spot["fee"]),
         "slippage": 2 * (c_perp["slippage"] + c_spot["slippage"]), "borrow": borrow, "round_trip_cost": rt, "total_cost": rt + borrow,
         "capital_required": notional + notional / lev, "receiving_flow_per_settlement": leg["flows"][0] if leg["flows"] else 0,
         "issues": issues + _checks(cfg, [snap], now, snap.basis_bps)}
    return _finish(o, cfg, {spec.key: hist}, horizon_h)


def evaluate_perp_perp(cfg, a: FundingSnapshot, sa: ContractSpec, ha, b: FundingSnapshot, sb: ContractSpec, hb, now,
                       horizon_h=None, notional=None):
    """Short the leg whose expected funding (for a short) is larger, long the other; matched in BASE units."""
    horizon_h = horizon_h or cfg["scanner"]["horizon_h"]
    notional = notional or cfg["scanner"]["notional_usd"]
    pa, pb = a.mark or a.mid, b.mark or b.mid
    if not pa or not pb:
        return None
    qty = notional / ((pa + pb) / 2)
    ea_s, eb_s = expected_leg(a, sa, -qty, pa, ha, now, horizon_h), expected_leg(b, sb, -qty, pb, hb, now, horizon_h)
    if ea_s is None or eb_s is None:
        return None
    if ea_s["total"] >= eb_s["total"]:
        (ss, sspec, sh, sp), (ls, lspec, lh, lp) = (a, sa, ha, pa), (b, sb, hb, pb)
    else:
        (ss, sspec, sh, sp), (ls, lspec, lh, lp) = (b, sb, hb, pb), (a, sa, ha, pa)
    short = expected_leg(ss, sspec, -qty, sp, sh, now, horizon_h)
    long_ = expected_leg(ls, lspec, qty, lp, lh, now, horizon_h)
    cs = costs.leg_cost(cfg, sspec.exchange, "perp", sspec.asset, qty * sp, (ss.volume_24h_usd or 0) / 24, ss.spread_bps)
    cl = costs.leg_cost(cfg, lspec.exchange, "perp", lspec.asset, qty * lp, (ls.volume_24h_usd or 0) / 24, ls.spread_bps)
    rt = 2 * (cs["fee"] + cs["slippage"] + cl["fee"] + cl["slippage"])
    lev = cfg["margin"]["leverage"]
    basis = (sp / lp - 1) * 1e4
    per = (short["flows"][0] if short["flows"] else 0) + (long_["flows"][0] if long_["flows"] else 0)
    o = {"type": "perp_perp", "asset": sspec.asset, "short_exchange": sspec.exchange, "short_contract": sspec.native,
         "long_exchange": lspec.exchange, "long_contract": lspec.native, "exchange": f"{sspec.exchange}/{lspec.exchange}",
         "side": f"short {sspec.exchange} / long {lspec.exchange}", "direction_sign": {sspec.key: -1, lspec.key: 1},
         "notional": qty * (sp + lp) / 2, "qty_base": qty,
         "short_rate": ss.rate, "long_rate": ls.rate, "short_interval_h": ss.interval_h, "long_interval_h": ls.interval_h,
         "short_hourly": mechanics.hourly(ss.rate or 0, ss.interval_h), "long_hourly": mechanics.hourly(ls.rate or 0, ls.interval_h),
         "funding_rate": (ss.rate or 0), "interval_h": min(ss.interval_h, ls.interval_h),
         "next_settlement": min(x for x in (short["next_settlement"], long_["next_settlement"]) if x) if (short["next_settlement"] or long_["next_settlement"]) else None,
         "normalised": {"hourly_diff": mechanics.hourly(ss.rate or 0, ss.interval_h) - mechanics.hourly(ls.rate or 0, ls.interval_h)},
         "hist_mean_hourly": (sh.get("mean_hourly") or 0) - (lh.get("mean_hourly") or 0) if sh.get("n") and lh.get("n") else None,
         "basis_bps": basis, "spread_bps": max(x for x in (ss.spread_bps, ls.spread_bps, 0) if x is not None),
         "volume_24h_usd": min(x for x in (ss.volume_24h_usd, ls.volume_24h_usd, math.inf) if x is not None),
         "horizon_h": horizon_h, "short_settlements": short["settlements"], "long_settlements": long_["settlements"],
         "expected_funding_short_leg": short["total"], "expected_funding_long_leg": long_["total"],
         "expected_funding": short["total"] + long_["total"], "fees": 2 * (cs["fee"] + cl["fee"]),
         "slippage": 2 * (cs["slippage"] + cl["slippage"]), "borrow": 0.0, "round_trip_cost": rt, "total_cost": rt,
         "capital_required": 2 * qty * max(sp, lp) / lev * 1.5, "receiving_flow_per_settlement": per,
         "issues": _checks(cfg, [ss, ls], now, basis)}
    return _finish(o, cfg, {sspec.key: sh, lspec.key: lh}, horizon_h)


def scan(cfg, snaps: list[FundingSnapshot], specs: dict, hist_lookup, now, assets=None) -> list[dict]:
    """snaps: one per (exchange, contract). specs: key -> ContractSpec. hist_lookup(exchange, native) -> settled df."""
    by_asset: dict[str, list] = {}
    for s in snaps:
        sp = specs.get(f"{s.exchange}:{s.native}")
        if sp is None or (assets and s.asset not in assets) or s.rate is None:
            continue
        by_asset.setdefault(s.asset, []).append((s, sp, hist_stats(hist_lookup(s.exchange, s.native), now, interval_h=s.interval_h)))
    out = []
    for asset, rows in by_asset.items():
        for s, sp, h in rows:
            if sp.spot_native:
                o = evaluate_spot_perp(cfg, s, sp, h, now)
                if o:
                    out.append(o)
        for (s1, sp1, h1), (s2, sp2, h2) in itertools.combinations(rows, 2):
            if s1.exchange == s2.exchange:
                continue
            o = evaluate_perp_perp(cfg, s1, sp1, h1, s2, sp2, h2, now)
            if o:
                out.append(o)
    out.sort(key=lambda o: (o["actionable"], o["score"]), reverse=True)
    return out
