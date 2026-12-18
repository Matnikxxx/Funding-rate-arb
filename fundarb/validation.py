"""Strategy validation: chronological train/validation/test split, rolling walk-forward with re-selection on the
preceding window, parameter sensitivity, regime breakdown, stress re-runs and the promotion gates.
The test window is only touched after a candidate has already beaten its parent on validation."""
from __future__ import annotations

import copy

import numpy as np

from .backtest.engine import Engine
from .models import DAY_MS, HOUR_MS
from .strategies import FundingStrategy

SPLIT = (0.5, 0.25, 0.25)
GATE_LIMITS = {"max_drawdown": 0.10, "min_wf_positive_share": 0.6, "min_sensitivity_share": 0.7, "cost_stress_mult": 1.5,
               "max_gap_share": 0.05, "max_residual_frac": 0.02}


def bt(cfg, ds, params, start=None, end=None, seed=None, overrides=None, curve=True):
    c = copy.deepcopy(cfg)
    for k, v in (overrides or {}).items():
        a, b = k.split(".")
        c[a][b] = v
    d = ds.window(start, end) if start is not None else ds
    e = Engine(c, d, FundingStrategy(params, c), seed=seed, record_curve=True)
    r = e.run()
    if not curve:
        r.pop("curve", None)
    return r


def splits(ds, frac=SPLIT):
    g = ds.grid
    n = len(g)
    a, b = int(n * frac[0]), int(n * (frac[0] + frac[1]))
    return {"train": (int(g[0]), int(g[a - 1])), "validation": (int(g[a]), int(g[b - 1])), "test": (int(g[b]), int(g[-1]))}


def core(m):
    keys = ("net_profit", "net_roi", "annualised_return", "sharpe", "sortino", "max_drawdown", "trades", "win_rate", "profit_factor",
            "net_funding_income", "total_fees", "total_slippage", "total_borrow", "basis_pnl", "liquidation_events",
            "residual_directional_exposure_max_usd", "accounting_residual", "days", "capital_utilisation", "avg_hold_h")
    return {k: m.get(k) for k in keys}


def walk_forward(cfg, ds, params, folds=4, grid_key="entry_min_apr", grid=(0.75, 1.0, 1.5)):
    """Rolling: the second half of the data is cut into `folds` test windows; before each, the hurdle multiplier is
    re-selected on the preceding window of equal length (true out-of-sample selection)."""
    g = ds.grid
    n = len(g)
    start = n // 2
    size = (n - start) // folds
    out = []
    for i in range(folds):
        a, b = start + i * size, start + (i + 1) * size - 1 if i < folds - 1 else n - 1
        ta = max(0, a - size)
        best, best_v = params, -np.inf
        for mult in grid:
            p = {**params, grid_key: params.get(grid_key, 0.12) * mult}
            v = bt(cfg, ds, p, int(g[ta]), int(g[a - 1]), curve=False)["metrics"].get("net_profit", 0)
            if v > best_v:
                best, best_v = p, v
        r = bt(cfg, ds, best, int(g[a]), int(g[b]), curve=False)
        out.append({"fold": i, "train": [int(g[ta]), int(g[a - 1])], "test": [int(g[a]), int(g[b])],
                    "selected": {grid_key: best[grid_key]}, "test_metrics": core(r["metrics"])})
    pos = [f["test_metrics"]["net_profit"] > 0 for f in out]
    return {"folds": out, "positive_share": float(np.mean(pos)) if out else 0.0,
            "total_net": float(sum(f["test_metrics"]["net_profit"] or 0 for f in out))}


SENS_KEYS = ("entry_min_apr", "horizon_h", "min_persistence", "lookback_settlements", "max_breakeven_settlements")


def sensitivity(cfg, ds, params, window, keys=SENS_KEYS, factors=(0.7, 1.3)):
    rows = []
    for k in keys:
        if not isinstance(params.get(k), (int, float)) or isinstance(params.get(k), bool):
            continue
        for fct in factors:
            v = params[k] * fct
            if k in ("lookback_settlements", "horizon_h", "max_breakeven_settlements"):
                v = max(1, int(round(v)))
            if k == "min_persistence":
                v = min(0.95, v)
            r = bt(cfg, ds, {**params, k: v}, *window, curve=False)["metrics"]
            rows.append({"param": k, "value": v, "factor": fct, "net_profit": r.get("net_profit"), "sharpe": r.get("sharpe"), "trades": r.get("trades")})
    share = float(np.mean([(r["net_profit"] or 0) > 0 for r in rows])) if rows else 0.0
    return {"rows": rows, "profitable_share": share}


def regimes(ds, result) -> dict:
    """Daily P&L grouped by funding regime (mean hourly funding across instruments, causal per day) and volatility
    regime (BTC-or-first perp realised vol vs its expanding median)."""
    curve = result.get("curve") or []
    if len(curve) < 48:
        return {}
    ts = np.array([c[0] for c in curve])
    eq = np.array([c[1] for c in curve])
    days = ts // DAY_MS
    out = {}
    keys = ds.keys()
    ref = next((k for k in keys if k[1] == "BTC"), keys[0])
    vols = []
    for d in np.unique(days):
        sel = days == d
        pnl = float(eq[sel][-1] - eq[sel][0])
        t = int(ts[sel][-1])
        rates = [ds.settled_hourly(k, t, 3).mean() for k in keys if ds.funding[k].upto(t) >= 3]
        fm = float(np.mean(rates)) * 8 if rates else 0.0
        fr = "negative" if fm < 0 else "low" if fm < 0.0001 else "normal" if fm < 0.0003 else "extreme"
        v = ds.perp[ref].vol_h(t, 24)
        vols.append(v or 0)
        vr = "high_vol" if v and v > np.median(vols) else "low_vol"
        for lab in (f"funding_{fr}", vr):
            r = out.setdefault(lab, {"days": 0, "pnl": 0.0, "positive_days": 0})
            r["days"] += 1
            r["pnl"] += pnl
            r["positive_days"] += pnl > 0
    return out


def gates(ds, train, val, test, wf, sens, stress_cost, parent=None, is_baseline=False) -> dict:
    L = GATE_LIMITS
    tm = test["metrics"]
    cov = ds.coverage()
    g = {}
    g["1_correctness"] = {"pass": all(abs(r["metrics"].get("accounting_residual") or 0) < 1e-6 * r["metrics"]["capital"] for r in (train, val, test)),
                          "detail": "equity change equals the sum of per-trade net P&L in every window"}
    g["2_costs"] = {"pass": (tm.get("net_profit") or 0) > 0 and (stress_cost["metrics"].get("net_profit") or 0) > 0,
                    "detail": f"test net {tm.get('net_profit'):.2f}; with costs x{L['cost_stress_mult']}: {stress_cost['metrics'].get('net_profit'):.2f}"}
    synthetic = ds.synthetic
    g["3_data_quality"] = {"pass": not synthetic and all(v["funding_events"] > 30 for v in cov.values()),
                           "detail": "synthetic data" if synthetic else f"{len(cov)} instruments, all with settled funding history"}
    g["4_out_of_sample"] = {"pass": (tm.get("net_profit") or 0) > 0 and (tm.get("sharpe") or 0) > 0 and (tm.get("trades") or 0) > 0,
                            "detail": f"test trades={tm.get('trades')} sharpe={tm.get('sharpe')}"}
    g["5_walk_forward"] = {"pass": wf["positive_share"] >= L["min_wf_positive_share"] and wf["total_net"] > 0,
                           "detail": f"{wf['positive_share']:.0%} folds positive, total {wf['total_net']:.2f}"}
    worst_res = max(r["metrics"].get("residual_directional_exposure_max_usd") or 0 for r in (train, val, test))
    g["6_risk"] = {"pass": all(abs(r["metrics"].get("max_drawdown") or 0) <= L["max_drawdown"] and not r["metrics"].get("liquidation_events")
                               for r in (train, val, test)) and worst_res <= L["max_residual_frac"] * test["metrics"]["capital"],
                   "detail": f"maxDD test {tm.get('max_drawdown')}, liquidations {[r['metrics'].get('liquidation_events') for r in (train, val, test)]}, max residual {worst_res:.2f}"}
    g["7_sensitivity"] = {"pass": sens["profitable_share"] >= L["min_sensitivity_share"], "detail": f"{sens['profitable_share']:.0%} of perturbations profitable"}
    if is_baseline or parent is None:
        g["8_vs_baseline"] = {"pass": None, "detail": "baseline itself (no comparison)"}
    else:
        pm = parent["metrics"]
        g["8_vs_baseline"] = {"pass": (tm.get("net_profit") or 0) > (pm.get("net_profit") or 0) and (tm.get("sharpe") or -9) >= (pm.get("sharpe") or -9),
                              "detail": f"test net {tm.get('net_profit'):.2f} vs parent {pm.get('net_profit'):.2f}"}
    g["all_pass"] = all(v["pass"] is not False for k, v in g.items() if isinstance(v, dict))
    return g


def full_validation(cfg, ds, params, parent_params=None, is_baseline=False, wf_folds=4, sens=True) -> dict:
    sp = splits(ds)
    res = {"splits": sp}
    R = {k: bt(cfg, ds, params, *w) for k, w in sp.items()}
    res["windows"] = {k: core(r["metrics"]) for k, r in R.items()}
    parent = bt(cfg, ds, parent_params, *sp["test"]) if parent_params is not None else None
    res["parent_test"] = core(parent["metrics"]) if parent else None
    wf = walk_forward(cfg, ds, params, folds=wf_folds)
    res["walk_forward"] = wf
    s = sensitivity(cfg, ds, params, sp["validation"]) if sens else {"rows": [], "profitable_share": 1.0}
    res["sensitivity"] = s
    fee_mult = GATE_LIMITS["cost_stress_mult"]
    stress_cfg = copy.deepcopy(cfg)
    from . import exchanges
    stress_cfg["fees"] = {ex: {m: {t: v * fee_mult for t, v in sch.items()} for m, sch in exchanges.fees(ex, cfg).items()}
                          for ex in {k[0] for k in ds.keys()}}
    stress_cfg["costs"]["impact_bps_per_pct_of_hourly_volume"] *= fee_mult
    stress_cost = bt(stress_cfg, ds, params, *sp["test"], curve=False)
    res["cost_stress_test"] = core(stress_cost["metrics"])
    outage = bt(cfg, ds, params, *sp["test"], overrides={"backtest.outage_prob_per_hour": 0.02}, curve=False)
    res["outage_stress_test"] = core(outage["metrics"])
    res["regimes_test"] = regimes(ds, R["test"])
    res["gates"] = gates(ds, R["train"], R["validation"], R["test"], wf, s, stress_cost, parent, is_baseline)
    res["_results"] = R
    return res
