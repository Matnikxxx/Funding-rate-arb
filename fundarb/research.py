"""Automated research cycle ("AI learning engine"). It is a deterministic, auditable loop - no paid LLM API:
 1 read every record (experiments, failures, lessons, versions)     2 rank weaknesses of the family from the failure DB
 3 pick the highest-priority untested hypothesis that addresses one (skips ones already tested on this dataset, and
   ones rejected twice before unless the dataset changed - the retest reason is recorded)
 4 build a candidate version from the current version (baseline or latest validated)
 5 validation window: candidate must beat its parent before the test window is touched
 6 out-of-sample test, walk-forward, sensitivity, cost and outage stress, regime breakdown, gates
 7 record experiment, backtests, failures, lesson, journal; transition the version (candidate/validated/rejected)
Promotion never happens because of a higher historical return alone: every gate must pass."""
from __future__ import annotations

import copy

from . import learning
from .learning import Records
from .validation import bt, core, full_validation, splits
from .versioning import FAMILIES, Versions

HYPOTHESES = {
    "H-FEE-1": {"addresses": ["excessive_fees", "negative_net"], "desc": "Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.",
                "apply": lambda p: {"entry_min_apr": round(p["entry_min_apr"] * 1.5, 4)}},
    "H-FEE-2": {"addresses": ["excessive_fees", "settlement_assumption"], "desc": "Amortise costs over a longer expected hold and double the minimum hold.",
                "apply": lambda p: {"horizon_h": int(p["horizon_h"] * 2), "min_hold_h": int(p["min_hold_h"] * 2)}},
    "H-REV-1": {"addresses": ["funding_reversal", "negative_net", "forecast_error"], "desc": "Require stronger sign persistence before entry (+0.15).",
                "apply": lambda p: {"min_persistence": min(0.95, round(p["min_persistence"] + 0.15, 3))}},
    "H-REV-2": {"addresses": ["forecast_error"], "desc": "Use an EMA forecaster instead of the plain trailing mean.",
                "apply": lambda p: {"forecast": "ema"}},
    "H-REV-3": {"addresses": ["funding_reversal", "forecast_error"], "desc": "Double the forecast lookback to smooth transient spikes.",
                "apply": lambda p: {"lookback_settlements": int(p["lookback_settlements"] * 2), "lookback_h": int(p["lookback_h"] * 2)}},
    "H-EXIT-1": {"addresses": ["funding_reversal"], "desc": "Exit earlier: raise the exit carry threshold to 5% APR.",
                 "apply": lambda p: {"exit_apr": round(p["exit_apr"] + 0.05, 3)}},
    "H-FC-1": {"addresses": ["forecast_error"], "desc": "Use the rolling AR(1) forecaster (mean reversion of funding).",
               "apply": lambda p: {"forecast": "ar1"}},
    "H-BAS-1": {"addresses": ["basis_divergence"], "desc": "Tighten the basis stop by 40%.",
                "apply": lambda p: {"basis_stop_bps": int(p["basis_stop_bps"] * 0.6)}},
    "H-LIQ-1": {"addresses": ["liquidation"], "desc": "Lower leverage to reduce one-leg liquidation risk.",
                "apply": lambda p: {"leverage": max(1.5, round(p["leverage"] * 0.6, 2))}},
    "H-SIZE-1": {"addresses": ["poor_sizing", "exchange_failure", "rule_violation"], "desc": "Smaller positions (60%) to stay inside displayed liquidity.",
                 "apply": lambda p: {"max_position_pct": round(p["max_position_pct"] * 0.6, 3)}},
    "H-EXEC-1": {"addresses": ["excessive_fees", "no_trades", "negative_net"], "desc": "Maker-taker execution: rest the cheaper leg at the touch "
                                                                                 "(fills only on a later trade-through), hedge with taker.",
                 "apply": lambda p: {"execution": "maker_taker"}},
    "H-FC-2": {"addresses": ["forecast_error"], "desc": "Shrink the funding forecast 50% toward the series' 90-day settled mean.",
               "apply": lambda p: {"forecast_shrink": 0.5}},
    "H-COMBO-1": {"addresses": ["no_trades", "excessive_fees", "negative_net"],
                  "desc": "Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle "
                          "+ maker-taker execution + forecast shrink 0.5.",
                  "apply": lambda p: {"horizon_h": 720, "min_hold_h": 168, "entry_min_apr": 0.06, "max_breakeven_settlements": 30,
                                      "execution": "maker_taker", "forecast_shrink": 0.5}},
    "H-NOTRADE-1": {"addresses": ["no_trades"], "desc": "Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.",
                    "apply": lambda p: {"entry_min_apr": round(p["entry_min_apr"] * 0.6, 4), "max_breakeven_settlements": p["max_breakeven_settlements"] + 3}},
    "H-NOTRADE-2": {"addresses": ["no_trades"], "desc": "Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) "
                                                         "and accept 6% net APR with up to 30 8h-equivalent break-even settlements.",
                    "apply": lambda p: {"horizon_h": 720, "min_hold_h": 168, "entry_min_apr": 0.06, "max_breakeven_settlements": 30}},
}


def baseline_evaluation(cfg, ds, fam, rec: Records, vers: Versions) -> dict:
    """Evaluate a family's current version on every window and record its failures (inputs for hypotheses)."""
    v = vers.current(fam)
    eid = rec.next_id("EXP", rec.experiments)
    sp = splits(ds)
    out = {"id": eid, "type": "evaluation", "family": fam, "version": v["id"], "at": learning.now_iso(),
           "data_fingerprint": ds.fingerprint, "synthetic_data": ds.synthetic, "windows": {}}
    fids = []
    for w in ("train", "validation"):          # the test window is reserved for candidate decisions
        r = bt(cfg, ds, v["params"], *sp[w])
        out["windows"][w] = core(r["metrics"])
        rec.add_backtest({"experiment_id": eid, "version": v["id"], "window": w, "metrics": core(r["metrics"]), "data_fingerprint": ds.fingerprint})
        fids += learning.record_failures(rec, learning.analyse(r, strategy_version=v["id"], experiment_id=eid, window=w, capital=r["metrics"]["capital"]))
    out["failures"] = fids
    rec.experiments.append(out)
    rec.journal(f"**{eid}** evaluated `{v['id']}` on train+validation ({'SYNTHETIC' if ds.synthetic else 'exchange'} data "
                f"`{ds.fingerprint}`): " + "; ".join(f"{w} net {m['net_profit']:.2f} ({m['trades']} trades)" for w, m in out["windows"].items())
                + f". Failures recorded: {', '.join(fids) or 'none'}.")
    return out


def choose_hypothesis(rec: Records, fam, parent_id, fingerprint):
    weak = learning.weaknesses(rec, fam)
    tested = {(e.get("hypothesis"), e.get("parent_version"), e.get("data_fingerprint")) for e in rec.experiments if e.get("hypothesis")}
    rejected_twice = {}
    for e in rec.experiments:
        if e.get("hypothesis") and e.get("decision") == "rejected" and e.get("family") == fam:
            rejected_twice[e["hypothesis"]] = rejected_twice.get(e["hypothesis"], 0) + 1
    order = []
    for cat, _ in weak:
        for h in learning.CATEGORIES.get(cat, ("", []))[1]:
            if h not in order:
                order.append(h)
    for h in HYPOTHESES:
        if h not in order:
            order.append(h)
    skipped = []
    for h in order:
        if (h, parent_id, fingerprint) in tested:
            skipped.append((h, "already tested on this parent and dataset"))
            continue
        prev_fps = {e.get("data_fingerprint") for e in rec.experiments if e.get("hypothesis") == h and e.get("family") == fam}
        if rejected_twice.get(h, 0) >= 2 and fingerprint in prev_fps:
            skipped.append((h, "rejected twice before on this dataset (lesson: do not repeat)"))
            continue
        retest = "new dataset since earlier rejection" if rejected_twice.get(h) else None
        return h, weak, skipped, retest
    return None, weak, skipped, None


def run_cycle(cfg, ds, fam, rec: Records | None = None, vers: Versions | None = None, wf_folds=4, sens=True) -> dict:
    rec, vers = rec or Records(), vers or Versions()
    rec.journal(f"Research cycle for **{fam}** started. Read {len(rec.experiments)} experiments, {len(rec.failures)} failures, "
                f"{rec.lessons_text().count('- **')} lessons, {len(vers.data['versions'])} versions.")
    if not any(e.get("type") == "evaluation" and e.get("family") == fam and e.get("data_fingerprint") == ds.fingerprint
               and e.get("version") == vers.current(fam)["id"] for e in rec.experiments):
        baseline_evaluation(cfg, ds, fam, rec, vers)
    parent = vers.current(fam)
    h, weak, skipped, retest = choose_hypothesis(rec, fam, parent["id"], ds.fingerprint)
    if h is None:
        rec.journal(f"{fam}: every hypothesis has been tested against `{parent['id']}` on dataset `{ds.fingerprint}`; "
                    f"no new experiment (collect more data or add hypotheses). Skipped: {skipped}.")
        rec.save()
        vers.save()
        return {"family": fam, "status": "exhausted", "skipped": skipped}
    H = HYPOTHESES[h]
    change = H["apply"](parent["params"])
    params = {**parent["params"], **change}
    eid = rec.next_id("EXP", rec.experiments)
    v = vers.new_version(fam, parent["id"], params, change, H["desc"], eid)
    exp = {"id": eid, "type": "hypothesis_test", "family": fam, "hypothesis": h, "hypothesis_text": H["desc"],
           "addresses": H["addresses"], "weaknesses_at_start": weak[:6], "skipped_hypotheses": skipped, "retest_reason": retest,
           "parent_version": parent["id"], "candidate_version": v["id"], "change": change, "at": learning.now_iso(),
           "data_fingerprint": ds.fingerprint, "synthetic_data": ds.synthetic}
    sp = splits(ds)
    pv = bt(cfg, ds, parent["params"], *sp["validation"])
    cv = bt(cfg, ds, params, *sp["validation"])
    exp["validation"] = {"parent": core(pv["metrics"]), "candidate": core(cv["metrics"])}
    for w, r, ver in (("validation", cv, v["id"]), ("validation", pv, parent["id"])):
        rec.add_backtest({"experiment_id": eid, "version": ver, "window": w, "metrics": core(r["metrics"]), "data_fingerprint": ds.fingerprint})
    better = (cv["metrics"].get("net_profit") or 0) > (pv["metrics"].get("net_profit") or 0)
    if not better:
        exp["decision"] = "rejected"
        exp["reason"] = "did not beat its parent on the validation window; test window left untouched"
        vers.transition(v["id"], "rejected", exp["reason"])
    else:
        vers.transition(v["id"], "candidate", "beat parent on validation")
        val = full_validation(cfg, ds, params, parent_params=parent["params"], wf_folds=wf_folds, sens=sens)
        R = val.pop("_results")
        for w, r in R.items():
            rec.add_backtest({"experiment_id": eid, "version": v["id"], "window": w, "metrics": core(r["metrics"]), "data_fingerprint": ds.fingerprint})
        learning.record_failures(rec, learning.analyse(R["test"], strategy_version=v["id"], experiment_id=eid, window="test",
                                                       capital=R["test"]["metrics"]["capital"]))
        exp["validation_full"] = val
        v.update(backtest=val["windows"]["train"], out_of_sample=val["windows"]["test"], walk_forward={"positive_share": val["walk_forward"]["positive_share"],
                 "total_net": val["walk_forward"]["total_net"]}, gates=val["gates"])
        if val["gates"]["all_pass"]:
            vers.transition(v["id"], "validated", "all promotion gates passed", val["gates"])
            exp["decision"] = "validated"
            exp["reason"] = "all gates passed"
        else:
            failed = [k for k, g in val["gates"].items() if isinstance(g, dict) and g["pass"] is False]
            vers.transition(v["id"], "rejected", f"gates failed: {failed}")
            exp["decision"] = "rejected"
            exp["reason"] = f"beat parent on validation but failed gates {failed}"
    # mark the failures this hypothesis addressed
    for f in rec.failures:
        if f["category"] in H["addresses"] and str(f["strategy_version"]).startswith(fam) and f["validation_status"] == "open":
            f["validation_status"] = "validated_fix" if exp["decision"] == "validated" else f"tested_not_fixed:{eid}"
    rec.experiments.append(exp)
    lid = f"L-{eid}"
    pvn, cvn = exp["validation"]["parent"]["net_profit"], exp["validation"]["candidate"]["net_profit"]
    rec.lesson(lid, f"[{fam}] {h} ({H['desc']}) -> **{exp['decision']}**. Validation net {cvn:.2f} vs parent {pvn:.2f}. {exp['reason']}."
               + (" (SYNTHETIC data: engine check only.)" if ds.synthetic else ""))
    rec.journal(f"**{eid}** {fam}: weaknesses {[w for w, _ in weak[:4]]} -> tested {h} on `{parent['id']}` -> `{v['id']}`: "
                f"**{exp['decision']}** ({exp['reason']}).")
    rec.save()
    vers.save()
    return exp
