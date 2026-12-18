"""Platform-level checks: no live-trading code paths, workflows well-formed, dashboard builds, CLI runs."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _code():
    for p in glob.glob(os.path.join(ROOT, "fundarb", "**", "*.py"), recursive=True):
        yield p, open(p).read()


@pytest.mark.parametrize("pattern", [r"create_order", r"place_order", r"cancel_order", r"/api/v3/order\b", r"/fapi/v1/order\b",
                                     r"/v5/order/", r"/api/v5/trade/", r"\bwithdraw", r"X-MBX-APIKEY", r"OK-ACCESS-KEY", r"api[_-]?secret",
                                     r"hmac\.", r"\"type\":\s*\"order\"", r"live_trading\s*=\s*True"])
def test_no_live_trading_code_paths(pattern):
    hits = [p for p, s in _code() if re.search(pattern, s, re.I)]
    assert not hits, f"forbidden pattern {pattern!r} in {hits}"


def test_no_credentials_read_from_environment():
    for p, s in _code():
        assert "os.environ" not in s and "getenv" not in s, p


def test_workflows_manual_bounded_and_secret_free():
    wf = glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))
    assert len(wf) >= 10
    for p in wf:
        d = yaml.safe_load(open(p))
        on = d[True]
        assert "schedule" not in on, p                      # no scheduled / 24-7 jobs
        assert "workflow_dispatch" in on, p
        txt = open(p).read()
        assert "${{ secrets." not in txt, p
        for job in d["jobs"].values():
            assert job.get("timeout-minutes"), p            # every job is time-bounded
    names = {os.path.basename(p) for p in wf}
    assert {"scanner.yml", "stop.yml", "backtest.yml", "research.yml", "forecast.yml", "connectivity.yml", "paper.yml", "reports.yml", "collect.yml", "tests.yml"} <= names
    stop = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "stop.yml")))
    assert stop["permissions"] == {"actions": "write"}
    for f in ("scanner.yml", "paper.yml"):
        d = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", f)))
        steps = d["jobs"][next(iter(d["jobs"]))]["steps"]
        assert any(s.get("if") == "always()" and "state_branch.sh push" in s.get("run", "") for s in steps), f   # state saved on cancel


def test_dashboard_builds_from_records(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    os.makedirs("results/backtests")
    from fundarb import config
    from fundarb.__main__ import save_backtest
    from fundarb.backtest.engine import Engine
    from fundarb.reports import build
    from fundarb.strategies import FundingStrategy
    from tests import synth
    cfg = config.load()
    r = Engine(cfg, synth.dataset(), FundingStrategy({}, cfg)).run()
    r["metrics"]["breakeven_probe"] = float("inf")        # non-finite values must not break the browser's JSON parser
    save_backtest("portfolio", "test", r)
    out = build(cfg, "site")
    d = json.loads(open("site/data.json").read(), parse_constant=lambda c: pytest.fail(f"non-standard JSON constant {c}"))
    assert d["paper_only"] and d["backtests_latest"]["portfolio"]["synthetic_data"] is True
    assert d["versions"]["versions"] and d["docs"]
    assert os.path.exists("site/index.html") and os.path.exists("reports/backtest_report.md")
    assert "SYNTHETIC" in open("reports/backtest_report.md").read()
    assert any(x.startswith("trades_") for x in out["reports"])


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_dashboard_js_syntax():
    subprocess.run(["node", "--check", os.path.join(ROOT, "dashboard", "app.js")], check=True)


def test_cli_help_lists_all_commands():
    out = subprocess.run([sys.executable, "-m", "fundarb", "--help"], cwd=ROOT, capture_output=True, text=True).stdout
    for c in ("connectivity", "collect", "scan", "backtest", "validate", "research", "forecast", "paper", "stress", "report"):
        assert c in out


def test_rule_traceability_points_at_real_code():
    rules = json.load(open(os.path.join(ROOT, "research", "rules.json")))["rules"]
    assert len(rules) >= 30
    ids = [r["id"] for r in rules]
    assert len(ids) == len(set(ids))
    for r in rules:
        for impl in r.get("implementation", []):
            path = impl.split("::")[0]
            assert os.path.exists(os.path.join(ROOT, path)), (r["id"], impl)
    md = open(os.path.join(ROOT, "docs", "strategies", "funding_rules.md")).read()
    for i in ids:
        assert i in md, i
