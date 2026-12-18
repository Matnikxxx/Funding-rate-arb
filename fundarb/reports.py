"""Builds the static dashboard (site/: index.html + app.js + style.css + data.json) and Markdown/CSV reports (reports/)
from everything the platform has written: research records, backtests, validation, forecasts, connectivity, scanner,
liquidation stress, paper state and data coverage. Missing inputs are shown as missing, never invented."""
from __future__ import annotations

import csv
import glob
import json
import math
import os
import shutil

from .config import ROOT
from .versioning import RESEARCH


def _j(path, default=None):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def _t(path):
    try:
        return open(path).read()
    except OSError:
        return None


def _finite(x):
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: _finite(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_finite(v) for v in x]
    return x


def gather(cfg) -> dict:
    bts = []
    for p in sorted(glob.glob("results/backtests/*.json")):
        d = _j(p)
        if d:
            bts.append({k: d.get(k) for k in ("id", "family", "version", "synthetic_data", "metrics", "params", "curve", "coverage", "event_counts")}
                       | {"trades": d.get("trades", [])[-300:]})
    latest = {}
    for b in bts:
        latest[b["family"]] = b
    paper = _j("state/paper/state.json")
    from .paper import report as paper_report
    docs = {}
    for p in ["docs/strategies/funding_rules.md", "docs/strategies/funding_rate_arbitrage.md", "docs/strategies/spot_perpetual_arbitrage.md",
              "docs/strategies/perpetual_perpetual_arbitrage.md", "docs/research/funding_research.md",
              "docs/research/funding_market_mechanics.md", "KNOWN_LIMITATIONS.md", "FUNDING_RATE_RESEARCH.md"]:
        t = _t(os.path.join(ROOT, p))
        if t:
            docs[p] = t
    return {
        "generated": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"),
        "paper_only": True, "config": cfg,
        "connectivity": _j("results/connectivity.json"), "scanner": _j("results/scanner/latest.json"),
        "coverage": _j(os.path.join(cfg["data"]["dir"], "coverage.json"), {}), "forecast": _j("results/forecast.json"),
        "liquidation": _j("results/liquidation_stress.json"),
        "validation": {os.path.basename(p)[:-5]: _j(p) for p in glob.glob("results/validation/*.json")},
        "backtests_latest": latest, "backtest_index": [{k: b[k] for k in ("id", "family", "version", "synthetic_data")} | {"metrics": b["metrics"]} for b in bts],
        "versions": _j(os.path.join(RESEARCH, "strategy_versions.json"), {"versions": []}),
        "experiments": (_j(os.path.join(RESEARCH, "experiment_registry.json"), {"experiments": []}) or {})["experiments"][-200:],
        "failures": (_j(os.path.join(RESEARCH, "failure_database.json"), {"failures": []}) or {})["failures"][-300:],
        "backtest_history": (_j(os.path.join(RESEARCH, "backtest_history.json"), {"backtests": []}) or {})["backtests"][-300:],
        "lessons": _t(os.path.join(RESEARCH, "lessons_learned.md")), "journal": _t(os.path.join(RESEARCH, "research_journal.md")),
        "rules": _j(os.path.join(RESEARCH, "rules.json")),
        "paper": {"state": {k: v for k, v in paper.items() if k not in ("fills",)} | {"fills": paper.get("fills", [])[-200:]}, "report": paper_report(paper)} if paper else None,
        "docs": docs,
        "reports": sorted(os.path.basename(p) for p in glob.glob("reports/*")),
    }


def paper_vs_backtest(paper_state, rp, backtests):
    """Per-day comparison of the paper account with the latest backtest of the same strategy version (or family)."""
    if not paper_state or not paper_state.get("sessions"):
        return None
    ver = next((s.get("version") for s in reversed(paper_state["sessions"]) if s.get("version")), None)
    fam = ver.split("-v")[0] if ver else None
    bt = next((b for b in reversed(backtests) if b.get("version") == ver), None) or next((b for b in reversed(backtests) if b.get("family") == fam), None)
    if not bt:
        return {"version": ver, "backtest": None, "note": "no backtest of this family to compare with"}
    curve = paper_state.get("equity_curve") or []
    days_p = max((curve[-1][0] - curve[0][0]) / 86_400_000, 1e-9) if len(curve) > 1 else None
    m = bt["metrics"]
    days_b = m.get("days")

    def per_day(v, d):
        return v / d if isinstance(v, (int, float)) and d else None
    row = lambda name, pv, bv: {"metric": name, "paper_per_day": per_day(pv, days_p), "backtest_per_day": per_day(bv, days_b)}
    return {"version": ver, "backtest": bt["id"], "synthetic_backtest": bt.get("synthetic_data"), "paper_days": days_p, "backtest_days": days_b,
            "rows": [row("net_pnl", rp["net_pnl"], m.get("net_profit")),
                     row("funding_received", rp["funding_received"], m.get("total_funding_received")),
                     row("funding_paid", rp["funding_paid"], m.get("total_funding_paid")),
                     row("settlements", rp["settlements"], m.get("settlements"))],
            "note": "Rates are per day of observed time; short paper sessions are not statistically comparable."}


def write_reports(d):
    os.makedirs("reports", exist_ok=True)
    L = ["# Backtest report", "", f"Generated {d['generated']}. Net figures are after fees, slippage, borrow and liquidation losses.", "",
         "| Family | Version | Data | Net profit | ROI | Funding (net) | Fees | Slippage | Basis P&L | Max DD | Sharpe | Trades |", "|---" * 12 + "|"]
    for fam, b in d["backtests_latest"].items():
        m = b["metrics"]
        f = lambda k, fmt="{:.2f}": fmt.format(m[k]) if isinstance(m.get(k), (int, float)) else "n/a"
        L.append(f"| {fam} | {b['version']} | {'SYNTHETIC' if b['synthetic_data'] else 'exchange'} | {f('net_profit')} | {f('net_roi', '{:.3%}')} | "
                 f"{f('net_funding_income')} | {f('total_fees')} | {f('total_slippage')} | {f('basis_pnl')} | {f('max_drawdown', '{:.3%}')} | {f('sharpe')} | {m.get('trades')} |")
    open("reports/backtest_report.md", "w").write("\n".join(L) + "\n")
    R = ["# Research report", "", f"Generated {d['generated']}.", "", "## Strategy versions", "", "| Version | Status | Parent | Reason |", "|---|---|---|---|"]
    for v in d["versions"]["versions"]:
        R.append(f"| {v['id']} | {v['status']} | {v.get('parent') or ''} | {v['reason'][:120]} |")
    R += ["", "## Experiments", "", "| ID | Family | Hypothesis | Decision | Reason |", "|---|---|---|---|---|"]
    for e in d["experiments"]:
        R.append(f"| {e['id']} | {e['family']} | {e.get('hypothesis') or e.get('type')} | {e.get('decision', '')} | {str(e.get('reason', ''))[:140]} |")
    R += ["", "## Lessons", "", d["lessons"] or "_none yet_"]
    open("reports/research_report.md", "w").write("\n".join(R) + "\n")
    if d["paper"]:
        st, rp = d["paper"]["state"], d["paper"]["report"]
        P = ["# Paper trading report (SIMULATED - no real orders)", "", "```", json.dumps(rp, indent=1), "```", "", "## Funding events", "",
             "| Time (ms) | Position | Exchange | Rate | Source | Payment | Expected |", "|---|---|---|---|---|---|---|"]
        cmp_ = paper_vs_backtest(st, rp, d["backtest_index"])
        if cmp_:
            P[5:5] = ["## Paper vs backtest", "", "```", json.dumps(cmp_, indent=1, default=str), "```", ""]
        for e in st["funding_events"][-200:]:
            P.append(f"| {e['ts']} | {e['position']} | {e['exchange']} | {e['rate']:.6f} | {e['rate_source']} | {e['payment']:.4f} | {e.get('expected_payment')} |")
        open("reports/paper_report.md", "w").write("\n".join(P) + "\n")
        if st["closed"]:
            with open("reports/paper_trades.csv", "w", newline="") as f:
                w = csv.DictWriter(f, [k for k in st["closed"][0] if k not in ("entry",)], extrasaction="ignore")
                w.writeheader()
                w.writerows(st["closed"])
    if d["coverage"]:
        with open("reports/data_coverage.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["series", "rows", "first", "last", "gaps", "missing_points", "sources"])
            for k, v in d["coverage"].items():
                w.writerow([k, v["rows"], v["first"], v["last"], v["gaps"], v["missing_points"], json.dumps(v["sources"])])


def build(cfg, out="site"):
    d = gather(cfg)
    write_reports(d)
    d["reports"] = sorted(os.path.basename(p) for p in glob.glob("reports/*"))
    os.makedirs(out, exist_ok=True)
    for f in ("index.html", "app.js", "style.css"):
        shutil.copy(os.path.join(ROOT, "dashboard", f), os.path.join(out, f))
    os.makedirs(os.path.join(out, "reports"), exist_ok=True)
    for p in glob.glob("reports/*"):
        shutil.copy(p, os.path.join(out, "reports"))
    # browsers reject NaN/Infinity in JSON (e.g. an infinite break-even), so they become null
    txt = json.dumps(d, default=str)
    json.dump(_finite(json.loads(txt)), open(os.path.join(out, "data.json"), "w"), allow_nan=False)
    return {"site": out, "bytes": os.path.getsize(os.path.join(out, "data.json")), "reports": d["reports"]}
