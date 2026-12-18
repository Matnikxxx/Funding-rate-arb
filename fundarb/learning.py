"""Persistent learning records and failure analysis.
Files (research/): experiment_registry.json, failure_database.json, lessons_learned.md, strategy_versions.json,
backtest_history.json, research_journal.md. Records are append-only: nothing is deleted, rejected work stays.
Every backtest / paper session is analysed into classified failures with root cause, evidence, severity and the
corrective hypothesis; the research cycle reads these before proposing anything."""
from __future__ import annotations

import json
import os

from .versioning import RESEARCH, now_iso

CATEGORIES = {
    "funding_reversal": ("Funding turned against the position after entry.", ["H-REV-1", "H-EXIT-1", "H-REV-3"]),
    "forecast_error": ("Realised funding far from the entry forecast.", ["H-FC-1", "H-FC-2", "H-REV-2", "H-REV-3"]),
    "excessive_fees": ("Round-trip costs exceeded the funding earned.", ["H-FEE-1", "H-FEE-2", "H-EXEC-1", "H-COMBO-1"]),
    "basis_divergence": ("Price/basis P&L between legs offset the funding.", ["H-BAS-1"]),
    "liquidation": ("A leg was liquidated (margin ran out on one venue).", ["H-LIQ-1"]),
    "poor_sizing": ("Orders hit the liquidity cap or were too small to place.", ["H-SIZE-1"]),
    "settlement_assumption": ("A settlement was not credited because the position did not qualify.", ["H-FEE-2"]),
    "exchange_failure": ("A leg failed to fill or close because the venue/data was unavailable.", ["H-SIZE-1"]),
    "data_quality": ("Gaps in the history used for decisions.", []),
    "rule_violation": ("Residual directional exposure beyond tolerance (hedge mismatch).", ["H-SIZE-1"]),
    "backtest_bug": ("Accounting identity broken: equity change != sum of trade P&L.", []),
    "no_trades": ("The strategy never found an entry meeting its rules.", ["H-COMBO-1", "H-NOTRADE-1", "H-NOTRADE-2", "H-FEE-2", "H-EXEC-1"]),
    "negative_net": ("Strategy lost money overall after costs.", ["H-FEE-1", "H-REV-1", "H-EXEC-1"]),
}


def _load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default


class Records:
    def __init__(self, root=RESEARCH):
        self.root = root
        os.makedirs(root, exist_ok=True)
        self.p = {k: os.path.join(root, f) for k, f in (("exp", "experiment_registry.json"), ("fail", "failure_database.json"),
                                                         ("bt", "backtest_history.json"), ("lessons", "lessons_learned.md"),
                                                         ("journal", "research_journal.md"))}
        self.experiments = _load(self.p["exp"], {"experiments": []})["experiments"]
        self.failures = _load(self.p["fail"], {"failures": []})["failures"]
        self.backtests = _load(self.p["bt"], {"backtests": []})["backtests"]

    def save(self):
        json.dump({"experiments": self.experiments}, open(self.p["exp"], "w"), indent=1, default=str)
        json.dump({"failures": self.failures}, open(self.p["fail"], "w"), indent=1, default=str)
        json.dump({"backtests": self.backtests}, open(self.p["bt"], "w"), indent=1, default=str)

    def next_id(self, prefix, items):
        return f"{prefix}-{len(items) + 1:04d}"

    def journal(self, text):
        new = not os.path.exists(self.p["journal"])
        with open(self.p["journal"], "a") as f:
            if new:
                f.write("# Research journal\n\nAppend-only log written by the research engine (`python -m fundarb research`).\n")
            f.write(f"\n## {now_iso()}\n\n{text.strip()}\n")

    def lesson(self, lid, text):
        new = not os.path.exists(self.p["lessons"])
        with open(self.p["lessons"], "a") as f:
            if new:
                f.write("# Lessons learned\n\nAppend-only. Each lesson cites the experiment that produced it.\n")
            f.write(f"\n- **{lid}** ({now_iso()[:10]}): {text.strip()}\n")

    def add_backtest(self, rec):
        rec = {"id": self.next_id("BT", self.backtests), "at": now_iso(), **rec}
        self.backtests.append(rec)
        return rec["id"]

    def lessons_text(self):
        return open(self.p["lessons"]).read() if os.path.exists(self.p["lessons"]) else ""


def analyse(result: dict, *, strategy_version: str, experiment_id: str, window: str, capital: float) -> list[dict]:
    """Classify everything that went wrong in one backtest/paper result into failure records."""
    m, trades, ev = result["metrics"], result["trades"], result.get("event_counts", {})
    found: dict[str, dict] = {}

    def add(cat, trade_ids, loss, evidence):
        r = found.setdefault(cat, {"trades": [], "loss": 0.0, "evidence": []})
        r["trades"] += trade_ids
        r["loss"] += loss
        r["evidence"].append(evidence)

    for t in trades:
        cost = t["fees"] + t["slippage"] + t["borrow"]
        if t["net_funding"] < 0:
            add("funding_reversal", [t["id"]], -t["net_funding"], f"{t['id']} net funding {t['net_funding']:.2f}")
        if t["expected_funding"] > 0 and abs(t["funding_forecast_error"]) > 0.5 * t["expected_funding"] and t["hold_h"] >= 24:
            add("forecast_error", [t["id"]], max(0, -t["funding_forecast_error"]),
                f"{t['id']} expected {t['expected_funding']:.2f} realised {t['net_funding']:.2f}")
        if t["net_pnl"] < 0 and cost > max(t["net_funding"], 0):
            add("excessive_fees", [t["id"]], cost - max(t["net_funding"], 0), f"{t['id']} costs {cost:.2f} vs funding {t['net_funding']:.2f}")
        if t["basis_pnl"] < -0.5 * max(abs(t["net_funding"]), 1e-9) and t["basis_pnl"] < 0 or t["exit_reason"] == "basis_stop":
            add("basis_divergence", [t["id"]], max(0, -t["basis_pnl"]), f"{t['id']} basis {t['basis_pnl']:.2f} exit {t['exit_reason']}")
        if t["liquidated_legs"]:
            add("liquidation", [t["id"]], t["liquidation_loss"], f"{t['id']} liquidated legs {t['liquidated_legs']} loss {t['liquidation_loss']:.2f}")
        if t["exit_reason"] == "leg_fill_failed":
            add("exchange_failure", [t["id"]], t["fees"] + t["slippage"], f"{t['id']} entry leg failed and was unwound")
    if ev.get("partial_fill_liquidity_cap") or ev.get("entry_skipped_size"):
        add("poor_sizing", [], 0.0, f"liquidity-capped entries {ev.get('partial_fill_liquidity_cap', 0)}, skipped {ev.get('entry_skipped_size', 0)}")
    if ev.get("settlement_not_qualified"):
        add("settlement_assumption", [], 0.0, f"{ev['settlement_not_qualified']} settlements not credited (boundary rule)")
    if ev.get("leg_fill_failed") or ev.get("close_deferred_venue_unavailable"):
        add("exchange_failure", [], 0.0, f"leg failures {ev.get('leg_fill_failed', 0)}, deferred closes {ev.get('close_deferred_venue_unavailable', 0)}")
    if (m.get("residual_directional_exposure_max_usd") or 0) > 0.02 * capital:
        add("rule_violation", [], 0.0, f"max residual delta {m['residual_directional_exposure_max_usd']:.2f} USD")
    if abs(m.get("accounting_residual") or 0) > 1e-6 * capital:
        add("backtest_bug", [], abs(m["accounting_residual"]), f"accounting residual {m['accounting_residual']}")
    if not m.get("trades"):
        add("no_trades", [], 0.0, "zero trades in window")
    elif (m.get("net_profit") or 0) < 0:
        add("negative_net", [], -m["net_profit"], f"net {m['net_profit']:.2f}")
    if result.get("synthetic_data"):
        add("data_quality", [], 0.0, "SYNTHETIC data: results are engine checks, not evidence")
    out = []
    for cat, r in found.items():
        sev = "high" if r["loss"] > 0.01 * capital or cat in ("liquidation", "backtest_bug") else "medium" if r["loss"] > 0.001 * capital else "low"
        out.append({"date": now_iso(), "strategy_version": strategy_version, "experiment_id": experiment_id, "window": window,
                    "category": cat, "description": CATEGORIES[cat][0], "root_cause": _root_cause(cat, r, m),
                    "evidence": {"trades": r["trades"][:20], "n_trades": len(r["trades"]), "loss_usd": round(r["loss"], 4),
                                 "notes": r["evidence"][:10]},
                    "severity": sev, "corrective_action": CATEGORIES[cat][1], "validation_status": "open"})
    return out


def _root_cause(cat, r, m):
    if cat == "excessive_fees":
        return (f"Fees+slippage {m.get('total_fees', 0) + m.get('total_slippage', 0):.2f} vs net funding "
                f"{m.get('net_funding_income', 0):.2f}: positions closed before funding recovered round-trip costs.")
    if cat == "funding_reversal":
        return "Entry forecast assumed persistence; funding sign/size changed while the position was open."
    if cat == "forecast_error":
        return "Trailing-mean forecast did not anticipate the move in funding during the holding period."
    if cat == "basis_divergence":
        return "The two legs' prices did not move together (perp premium/discount changed)."
    if cat == "liquidation":
        return "Leverage left too little margin for an intra-bar move on a single venue; the hedge on the other venue did not help."
    if cat == "no_trades":
        return "Entry hurdle (net APR after costs, break-even, persistence) not met by any candidate in this window."
    if cat == "negative_net":
        return "Aggregate of the trade-level failures above."
    return CATEGORIES[cat][0]


def record_failures(rec: Records, failures: list[dict]) -> list[str]:
    ids = []
    for f in failures:
        f = {"id": rec.next_id("F", rec.failures), **f}
        rec.failures.append(f)
        ids.append(f["id"])
    return ids


def weaknesses(rec: Records, family: str) -> list[tuple[str, float]]:
    """Failure categories for a family, weighted by severity and recency, from the whole history."""
    w = {"high": 3.0, "medium": 2.0, "low": 1.0}
    score: dict[str, float] = {}
    fam = [f for f in rec.failures if str(f.get("strategy_version", "")).startswith(family)]
    for i, f in enumerate(fam):
        if f["validation_status"] in ("validated_fix",):
            continue
        score[f["category"]] = score.get(f["category"], 0) + w[f["severity"]] * (1 + i / max(len(fam), 1))
    return sorted(score.items(), key=lambda x: -x[1])
