"""Liquidation & margin stress report: representative hedged positions at several leverages, isolated vs cross margin,
under price gaps, basis divergence, one-venue wicks, margin-requirement increases and collateral depreciation.
Shows where ONE leg is liquidated while the hedge stays open (the central risk of 'delta-neutral' funding trades).
Output: results/liquidation_stress.json."""
from __future__ import annotations

import copy
import json
import os

from . import costs, margin
from .positions import Leg


def legs_for(kind, lev, price=100_000.0, notional=10_000.0, venues=("exa", "exb")):
    q = notional / price
    if kind == "spot_perp":
        return [Leg(venues[0], "BTC", "spot", "BTC-SPOT", q, price, price),
                Leg(venues[0], "BTC", "perp", "BTC-PERP", -q, price, price, margin=notional / lev)]
    return [Leg(venues[0], "BTC", "perp", "BTC-PERP", -q, price, price, margin=notional / lev),
            Leg(venues[1], "BTC", "perp", "BTC-PERP", q, price, price, margin=notional / lev)]


def run(cfg, leverages=(1, 2, 3, 5, 10), out="results/liquidation_stress.json"):
    rows = []
    for kind in ("spot_perp", "perp_perp"):
        for lev in leverages:
            legs = legs_for(kind, lev)
            prices = {(l.exchange, l.market): 100_000.0 for l in legs}
            scen = copy.deepcopy(margin.default_scenarios())
            for s in scen:
                if "venue" in s and "__first__" in s["venue"]:
                    s["venue"] = {legs[0].exchange: s["venue"].pop("__first__")}
            res = margin.stress(cfg, legs, prices, scen)
            mmr = costs.mmr(cfg, 10_000, "BTC")
            rows.append({"kind": kind, "leverage": lev, "approx_liq_move": costs.liquidation_move(lev, mmr) if lev > 1 else None,
                         "scenarios": [{"scenario": r["scenario"], "liquidated": r["liquidated"], "one_leg_liquidated": r["one_leg_liquidated"],
                                        "hedged_pnl_before_liquidation": r["pnl"]} for r in res]})
    # cross margin: spot on the same venue counts as collateral (after haircut)
    cross = []
    for lev in leverages:
        legs = legs_for("spot_perp", lev)
        for move in (0.2, 0.35, 0.5, 1.0):
            p = 100_000 * (1 + move)
            short = legs[1]
            iso = short.margin + short.upnl(p) <= costs.mmr(cfg, abs(short.qty) * p) * abs(short.qty) * p
            crs = margin.check_cross(cfg, legs, {id(short): p, id(legs[0]): p}, legs[0].qty * p)
            cross.append({"leverage": lev, "move_up": move, "isolated_liquidated": bool(iso), "cross_liquidated": bool(crs)})
    summary = {f"{r['kind']}@{r['leverage']}x": [s["scenario"] for s in r["scenarios"] if s["liquidated"]] for r in rows}
    doc = {"rows": rows, "cross_vs_isolated": cross, "summary": summary,
           "note": "One-leg liquidation turns a hedged position into a naked directional one; the funding differential does not make a position safe."}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(doc, open(out, "w"), indent=1)
    return doc
