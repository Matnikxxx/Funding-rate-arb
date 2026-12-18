"""Strategy versions with an immutable baseline per family.
Baselines live in research/baselines/<family>.json and are hash-locked: the sha256 of their canonical JSON is stored in
research/strategy_versions.json and checked on every load (tests/test_versioning.py). A baseline's params and status can
never change. Other versions move only along allowed transitions; promotion to `validated` requires every gate."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os

from .config import ROOT

RESEARCH = os.path.join(ROOT, "research")
STATUSES = ("baseline", "experimental", "candidate", "validated", "retired", "rejected")
TRANSITIONS = {"experimental": {"candidate", "rejected", "retired"}, "candidate": {"validated", "rejected", "retired"},
               "validated": {"retired"}, "retired": set(), "rejected": set(), "baseline": set()}

FAMILIES = {
    "spot_perp": {"mode": "spot_perp", "filter": "none"},
    "perp_perp": {"mode": "perp_perp", "filter": "none"},
    "mean_reversion": {"mode": "both", "filter": "mean_reversion"},
    "momentum": {"mode": "both", "filter": "momentum"},
    "portfolio": {"mode": "both", "filter": "none"},
    "adaptive": {"mode": "both", "filter": "adaptive"},
}


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha(obj) -> str:
    return hashlib.sha256(canon(obj).encode()).hexdigest()


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Versions:
    def __init__(self, root=RESEARCH):
        self.root = root
        self.path = os.path.join(root, "strategy_versions.json")
        self.data = json.load(open(self.path)) if os.path.exists(self.path) else {"versions": [], "transitions": []}

    def save(self):
        os.makedirs(self.root, exist_ok=True)
        json.dump(self.data, open(self.path, "w"), indent=1)

    def get(self, vid):
        return next((v for v in self.data["versions"] if v["id"] == vid), None)

    def family(self, fam):
        return [v for v in self.data["versions"] if v["family"] == fam]

    def baseline(self, fam):
        v = next((v for v in self.family(fam) if v["status"] == "baseline"), None)
        if v is None:
            raise KeyError(f"no baseline for {fam}")
        self.verify_baseline(v)
        return v

    def verify_baseline(self, v):
        p = os.path.join(self.root, "baselines", f"{v['family']}.json")
        doc = json.load(open(p))
        if sha(doc) != v["sha256"] or doc["params"] != v["params"]:
            raise RuntimeError(f"IMMUTABLE BASELINE VIOLATION: {p} differs from its locked hash {v['sha256'][:12]}")
        return True

    def current(self, fam):
        """Latest validated version, else the baseline (what new experiments are compared against)."""
        val = [v for v in self.family(fam) if v["status"] == "validated"]
        return val[-1] if val else self.baseline(fam)

    def create_baseline(self, fam, params, rules, source):
        if any(v["status"] == "baseline" for v in self.family(fam)):
            raise RuntimeError(f"baseline for {fam} already exists and is immutable")
        doc = {"family": fam, "version": f"{fam}-v1.0-baseline", "params": params, "rules": rules, "source": source,
               "created": now_iso(), "immutable": True}
        os.makedirs(os.path.join(self.root, "baselines"), exist_ok=True)
        json.dump(doc, open(os.path.join(self.root, "baselines", f"{fam}.json"), "w"), indent=1, sort_keys=True)
        v = {"id": doc["version"], "family": fam, "parent": None, "status": "baseline", "params": params, "rules": rules,
             "sha256": sha(doc), "created": doc["created"], "reason": f"Original specification ({source})",
             "experiment_id": None, "backtest": None, "out_of_sample": None, "approval": "locked"}
        self.data["versions"].append(v)
        return v

    def new_version(self, fam, parent_id, params, rule_changes, reason, experiment_id):
        n = len(self.family(fam))
        v = {"id": f"{fam}-v1.{n}", "family": fam, "parent": parent_id, "status": "experimental", "params": params,
             "rule_changes": rule_changes, "sha256": sha(params), "created": now_iso(), "reason": reason,
             "experiment_id": experiment_id, "backtest": None, "out_of_sample": None, "walk_forward": None, "gates": None,
             "approval": "pending"}
        self.data["versions"].append(v)
        return v

    def transition(self, vid, to, reason, gates=None):
        v = self.get(vid)
        if v["status"] == "baseline":
            raise RuntimeError("baseline versions are immutable")
        if to not in TRANSITIONS[v["status"]]:
            raise ValueError(f"illegal transition {v['status']} -> {to}")
        if to == "validated" and not (gates and gates.get("all_pass")):
            raise ValueError("promotion to validated requires every gate to pass")
        self.data["transitions"].append({"version": vid, "from": v["status"], "to": to, "reason": reason, "at": now_iso()})
        v["status"] = to
        v["approval"] = {"validated": "gates_passed", "rejected": "rejected", "retired": "retired"}.get(to, v["approval"])
        return v
