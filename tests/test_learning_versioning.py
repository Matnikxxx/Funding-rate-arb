import json
import os
import shutil

import pytest

from fundarb import baselines, config, learning, research
from fundarb.backtest.engine import Engine
from fundarb.strategies import FundingStrategy
from fundarb.versioning import RESEARCH, Versions, sha
from tests import synth

CFG = config.load()


def test_repo_baselines_are_intact_and_locked():
    v = Versions()
    fams = {x["family"] for x in v.data["versions"] if x["status"] == "baseline"}
    assert fams == {"spot_perp", "perp_perp", "mean_reversion", "momentum", "portfolio", "adaptive"}
    for f in fams:
        assert v.verify_baseline(v.baseline(f))


def test_baseline_tampering_detected_and_immutable(tmp_path):
    v = Versions(str(tmp_path))
    baselines.init(v)
    b = v.baseline("spot_perp")
    with pytest.raises(RuntimeError):
        v.transition(b["id"], "retired", "x")
    with pytest.raises(RuntimeError):
        v.create_baseline("spot_perp", {}, [], "x")
    p = tmp_path / "baselines" / "spot_perp.json"
    doc = json.load(open(p))
    doc["params"]["entry_min_apr"] = 0.01
    json.dump(doc, open(p, "w"))
    with pytest.raises(RuntimeError, match="IMMUTABLE"):
        Versions(str(tmp_path)).baseline("spot_perp")


def test_version_transitions_and_promotion_requires_gates(tmp_path):
    v = Versions(str(tmp_path))
    baselines.init(v)
    nv = v.new_version("perp_perp", "perp_perp-v1.0-baseline", {"a": 1}, {"a": 1}, "test", "EXP-1")
    with pytest.raises(ValueError):
        v.transition(nv["id"], "validated", "skip", {"all_pass": True})          # must pass through candidate
    v.transition(nv["id"], "candidate", "beat parent")
    with pytest.raises(ValueError):
        v.transition(nv["id"], "validated", "no gates", {"all_pass": False})
    v.transition(nv["id"], "validated", "ok", {"all_pass": True})
    assert v.current("perp_perp")["id"] == nv["id"]
    assert v.data["transitions"][-1]["to"] == "validated"


def test_failure_analysis_classifies():
    ds = synth.dataset(perp_jump=("exa", 24 * 30, 0.7))
    r = Engine(CFG, ds, FundingStrategy({"mode": "perp_perp"}, CFG)).run()
    f = learning.analyse(r, strategy_version="perp_perp-v1.0-baseline", experiment_id="EXP-T", window="full", capital=10_000)
    cats = {x["category"] for x in f}
    assert "liquidation" in cats and "data_quality" in cats              # synthetic data is always flagged
    liq = next(x for x in f if x["category"] == "liquidation")
    assert liq["severity"] == "high" and liq["corrective_action"] == ["H-LIQ-1"] and liq["root_cause"]
    none = learning.analyse(Engine(CFG, synth.dataset(rate_a=lambda i: 1e-6), FundingStrategy({}, CFG)).run(),
                            strategy_version="x", experiment_id="E", window="w", capital=10_000)
    assert "no_trades" in {x["category"] for x in none}


def test_research_cycle_learns_from_records(tmp_path):
    root = str(tmp_path)
    rec, vers = learning.Records(root), Versions(root)
    baselines.init(vers)
    ds = synth.dataset(n=24 * 90, rate_a=lambda i: 0.0005 if (i // 30) % 2 == 0 else -0.0002)
    e1 = research.run_cycle(CFG, ds, "spot_perp", rec, vers, wf_folds=2, sens=False)
    assert e1["hypothesis"] and e1["decision"] in ("validated", "rejected")
    assert e1["weaknesses_at_start"]                                    # failure DB was read before choosing
    first_cat = e1["weaknesses_at_start"][0][0]
    assert e1["hypothesis"] in learning.CATEGORIES[first_cat][1] or e1["hypothesis"] in research.HYPOTHESES
    rec2, vers2 = learning.Records(root), Versions(root)                # reload from disk: records persisted
    e2 = research.run_cycle(CFG, ds, "spot_perp", rec2, vers2, wf_folds=2, sens=False)
    assert e2["hypothesis"] != e1["hypothesis"] or e2["parent_version"] != e1["parent_version"]   # no blind repetition
    assert any(s[0] == e1["hypothesis"] for s in e2["skipped_hypotheses"]) or e2["parent_version"] != e1["parent_version"]
    for f in ("experiment_registry.json", "failure_database.json", "backtest_history.json", "strategy_versions.json", "lessons_learned.md", "research_journal.md"):
        assert os.path.exists(os.path.join(root, f))
    assert "SYNTHETIC" in open(os.path.join(root, "lessons_learned.md")).read()
    rej = [v for v in Versions(root).data["versions"] if v["status"] == "rejected"]
    for v in rej:                                                       # rejected experiments are kept
        assert v["experiment_id"]
    # promotion must never happen on synthetic data (data-quality gate)
    assert not any(v["status"] == "validated" for v in Versions(root).data["versions"])


def test_exhaustion_is_recorded(tmp_path):
    root = str(tmp_path)
    rec, vers = learning.Records(root), Versions(root)
    baselines.init(vers)
    ds = synth.dataset(n=24 * 40)
    saved = dict(research.HYPOTHESES)
    try:
        for k in list(research.HYPOTHESES)[1:]:
            del research.HYPOTHESES[k]
        research.run_cycle(CFG, ds, "perp_perp", rec, vers, wf_folds=2, sens=False)
        r = research.run_cycle(CFG, ds, "perp_perp", rec, vers, wf_folds=2, sens=False)
        assert r["status"] == "exhausted"
        assert "every hypothesis has been tested" in open(os.path.join(root, "research_journal.md")).read()
    finally:
        research.HYPOTHESES.clear()
        research.HYPOTHESES.update(saved)
