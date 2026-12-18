"""Create the immutable baselines (one per strategy family) from the original specification's rules.
Run once: `python -m fundarb init-baselines`. Refuses to overwrite an existing baseline."""
from __future__ import annotations

from .strategies import DEFAULTS
from .versioning import FAMILIES, Versions

SOURCE = "docs/strategies/funding_rules.md (extracted from the original master specification, see docs/strategies/ORIGINAL_SPECIFICATION.md)"
COMMON_RULES = ["FR-MECH-01", "FR-MECH-02", "FR-MECH-03", "FR-MECH-04", "FR-MECH-05", "FR-EN-01", "FR-EN-02", "FR-EN-03", "FR-EN-04",
                "FR-EX-01", "FR-EX-02", "FR-EX-03", "FR-RK-01", "FR-RK-02", "FR-RK-03", "FR-RK-04", "FR-BT-01", "FR-BT-02", "FR-BT-03",
                "FR-COST-01", "FR-COST-02", "FR-SAFE-01"]
FAMILY_RULES = {"spot_perp": ["FR-SP-01", "FR-SP-02", "FR-SP-03"], "perp_perp": ["FR-PP-01", "FR-PP-02", "FR-PP-03"],
                "mean_reversion": ["FR-MR-01", "FR-MR-02"], "momentum": ["FR-MO-01", "FR-MO-02"],
                "portfolio": ["FR-PF-01", "FR-PF-02"], "adaptive": ["FR-AD-01", "FR-AD-02"]}


def init(versions: Versions | None = None):
    v = versions or Versions()
    made = []
    for fam, over in FAMILIES.items():
        if any(x["status"] == "baseline" for x in v.family(fam)):
            continue
        made.append(v.create_baseline(fam, {**DEFAULTS, **over}, COMMON_RULES + FAMILY_RULES[fam], SOURCE)["id"])
    v.save()
    return made
