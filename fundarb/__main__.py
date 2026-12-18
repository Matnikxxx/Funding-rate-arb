"""Command line: python -m fundarb <command> [options]. PAPER/RESEARCH ONLY - no command can place an order."""
from __future__ import annotations

import argparse
import csv
import dataclasses as dc
import datetime as dt
import json
import logging
import os
import sys
import time

from . import config


def _csv(s):
    return [x.strip() for x in s.split(",") if x.strip()] if s else None


def _ts(s):
    if not s:
        return None
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def _dataset(cfg, a):
    from .backtest.data import Dataset
    from .store import Store
    ds = Dataset.from_store(Store(cfg["data"]["dir"]), a.exchanges or cfg["universe"]["exchanges"], a.assets or cfg["universe"]["assets"],
                            _ts(a.start), _ts(a.end))
    if not ds.keys():
        sys.exit("no stored history for that selection: run `python -m fundarb collect` first")
    return ds


def _stamp():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def save_backtest(fam, version, r, out_dir="results/backtests"):
    from .backtest.metrics import downsample
    os.makedirs(out_dir, exist_ok=True)
    bid = f"{_stamp()}-{fam}"
    doc = {"id": bid, "family": fam, "version": version, "synthetic_data": r["synthetic_data"], "metrics": r["metrics"],
           "params": r["params"], "coverage": r["coverage"], "event_counts": r["event_counts"], "data_fingerprint": r["data_fingerprint"],
           "curve": downsample(r["curve"]), "trades": r["trades"]}
    json.dump(doc, open(os.path.join(out_dir, bid + ".json"), "w"), indent=1, default=str)
    if r["trades"]:
        os.makedirs("reports", exist_ok=True)
        with open(os.path.join("reports", f"trades_{bid}.csv"), "w", newline="") as f:
            cols = [k for k in r["trades"][0] if k not in ("entry", "legs", "exchanges")] + ["legs"]
            w = csv.DictWriter(f, cols, extrasaction="ignore")
            w.writeheader()
            for t in r["trades"]:
                w.writerow({**t, "legs": " | ".join(t["legs"])})
    return bid


def cmd_connectivity(cfg, a):
    from . import connectivity
    r = connectivity.run(a.exchanges or cfg["universe"]["exchanges"], ws_seconds=a.ws_seconds)
    print(json.dumps(r["summary"], indent=1))


def cmd_collect(cfg, a):
    from .collect import collect
    from .store import Store
    r = collect(cfg, Store(cfg["data"]["dir"]), a.exchanges or cfg["universe"]["exchanges"], a.assets or cfg["universe"]["assets"],
                a.days or cfg["data"]["history_days"], spot=not a.no_spot)
    for ex, v in r["exchanges"].items():
        print(ex, v.get("error") or {s: {k: (x.get("new_rows") if isinstance(x, dict) and "new_rows" in x else x.get("error") if isinstance(x, dict) else x)
                                          for k, x in d.items() if k in ("funding", "perp", "spot")} for s, d in v["series"].items()})


def cmd_scan(cfg, a):
    from . import exchanges, scanner
    from .collect import resolve
    from .exchanges.base import ExchangeError
    from .models import now_ms
    from .store import Store
    store = Store(cfg["data"]["dir"])
    names = a.exchanges or cfg["universe"]["exchanges"]
    assets = a.assets or cfg["universe"]["assets"]
    os.makedirs("results/scanner", exist_ok=True)
    end = time.monotonic() + a.minutes * 60
    n = 0
    while True:
        snaps, specs, status = [], {}, {}
        for name in names:
            ex = exchanges.get(name)
            try:
                sp = [resolve(ex.contracts(), x, tuple(cfg["universe"]["quote_preference"])) for x in assets]
                sp = [s for s in sp if s]
                specs.update({s.key: s for s in sp})
                t0 = time.perf_counter()
                snaps += ex.snapshots([s.native for s in sp])
                status[name] = {"ok": True, "ms": round((time.perf_counter() - t0) * 1000)}
            except ExchangeError as e:
                status[name] = {"ok": False, "error": str(e)[:200]}
        now = now_ms()
        opps = scanner.scan(cfg, snaps, specs, lambda ex, nat: store.read("funding", ex, nat), now, assets)
        doc = {"ts": now, "exchanges": status, "snapshots": [dc.asdict(s) for s in snaps], "opportunities": opps}
        json.dump(doc, open("results/scanner/latest.json", "w"), indent=1, default=str)
        with open("results/scanner/history.jsonl", "a") as f:
            f.write(json.dumps({"ts": now, "top": [{k: o.get(k) for k in ("type", "asset", "exchange", "side", "category", "net_expected", "net_apr_on_capital", "score")}
                                                   for o in opps[:10]]}, default=str) + "\n")
        n += 1
        act = [o for o in opps if o["actionable"]]
        print(f"scan {n}: {len(snaps)} snapshots, {len(opps)} candidates, {len(act)} actionable; exchanges {status}")
        for o in act[:5]:
            print(f"  {o['type']:9} {o['asset']:5} {o['exchange']:22} {o['side']:30} net {o['net_expected']:8.2f} USD / {o['horizon_h']}h  score {o['score']:.3f}")
        if a.minutes <= 0 or time.monotonic() + a.interval > end:
            break
        time.sleep(a.interval)


def _params(fam, a):
    from .versioning import FAMILIES, Versions
    v = Versions().current(fam)
    if a.params:        # overrides on top of the family's current version, recorded as a custom (unversioned) run
        return f"{v['id']}+custom", {**v["params"], **json.loads(a.params)}
    return v["id"], v["params"]


def cmd_backtest(cfg, a):
    from .learning import Records, analyse, record_failures
    from .validation import bt, core
    ds = _dataset(cfg, a)
    rec = Records()
    for fam in a.families:
        vid, p = _params(fam, a)
        r = bt(cfg, ds, p)
        bid = save_backtest(fam, vid, r)
        rec.add_backtest({"experiment_id": None, "version": vid, "window": "full", "result_file": bid, "metrics": core(r["metrics"]),
                          "data_fingerprint": ds.fingerprint})
        record_failures(rec, analyse(r, strategy_version=vid, experiment_id=f"BT:{bid}", window="full", capital=r["metrics"]["capital"]))
        m = r["metrics"]
        print(f"{fam} [{vid}] {'SYNTHETIC ' if r['synthetic_data'] else ''}net {m.get('net_profit'):.2f} ROI {m.get('net_roi'):.4%} trades {m.get('trades')} "
              f"funding {m.get('net_funding_income'):.2f} fees {m.get('total_fees'):.2f} slip {m.get('total_slippage'):.2f} basis {m.get('basis_pnl'):.2f} "
              f"maxDD {m.get('max_drawdown'):.4f} sharpe {m.get('sharpe')} -> results/backtests/{bid}.json")
    rec.save()


def cmd_validate(cfg, a):
    from .validation import full_validation
    ds = _dataset(cfg, a)
    os.makedirs("results/validation", exist_ok=True)
    for fam in a.families:
        vid, p = _params(fam, a)
        res = full_validation(cfg, ds, p, is_baseline=True, wf_folds=a.folds)
        res.pop("_results")
        res.update(family=fam, version=vid, data_fingerprint=ds.fingerprint, synthetic_data=ds.synthetic)
        json.dump(res, open(f"results/validation/{fam}.json", "w"), indent=1, default=str)
        print(fam, vid, {k: g["pass"] for k, g in res["gates"].items() if isinstance(g, dict)})


def cmd_research(cfg, a):
    from .research import run_cycle
    ds = _dataset(cfg, a)
    for fam in a.families:
        for _ in range(a.cycles):
            r = run_cycle(cfg, ds, fam, wf_folds=a.folds)
            print(fam, r.get("id"), r.get("hypothesis"), r.get("decision", r.get("status")), r.get("reason", ""))
            if r.get("status") == "exhausted":
                break


def cmd_forecast(cfg, a):
    from . import forecast
    ds = _dataset(cfg, a)
    out = {"generated": _stamp(), "synthetic_data": ds.synthetic, "series": {}}
    for k in ds.keys():
        f = ds.funding[k]
        x = f.hourly
        iv = float(sorted(f.interval)[len(f.interval) // 2]) if len(f.interval) else 8
        k_settle = max(1, int(24 / iv))
        out["series"][f"{k[0]}:{k[1]}"] = {
            "interval_h": iv, "n": len(x),
            "next_settlement": forecast.evaluate(x, horizon=1),
            "next_day": forecast.evaluate(x, horizon=k_settle),
            "reversal": forecast.reversal_model(x, k=k_settle),
            "persistence": forecast.persistence(x)}
    os.makedirs("results", exist_ok=True)
    json.dump(out, open("results/forecast.json", "w"), indent=1, default=str)
    for s, v in out["series"].items():
        n = v["next_settlement"]
        if "best" in n:
            print(f"{s:18} best={n['best']:5} mae(last)={n['last']['mae']:.2e} mae(best)={n[n['best']]['mae']:.2e} "
                  f"dir_acc(best)={n[n['best']]['direction_acc']:.2f} reversal_model_improves={v['reversal'].get('improves_on_base')}")


def cmd_paper(cfg, a):
    from .paper import run_session
    vid, p = _params(a.family, a)
    r = run_session(cfg, a.minutes, a.interval, a.exchanges or cfg["universe"]["exchanges"], a.assets or cfg["universe"]["assets"], p,
                    reset=a.reset, version=vid)
    print(json.dumps(r, indent=1, default=str))


def cmd_stress(cfg, a):
    from .liquidation import run as stress_run
    r = stress_run(cfg)
    print(json.dumps(r["summary"], indent=1))


def cmd_report(cfg, a):
    from .reports import build
    print(build(cfg, a.out))


def cmd_init_baselines(cfg, a):
    from .baselines import init
    print(init())


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fundarb", description=__doc__)
    ap.add_argument("--set", action="append", default=[], help="config override key.sub=value")
    ap.add_argument("-v", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, dates=False):
        p.add_argument("--exchanges", type=_csv)
        p.add_argument("--assets", type=_csv)
        if dates:
            p.add_argument("--start")
            p.add_argument("--end")
        return p
    from .versioning import FAMILIES
    fams = lambda s: _csv(s) if s != "all" else list(FAMILIES)
    p = common(sub.add_parser("connectivity"))
    p.add_argument("--ws-seconds", type=int, default=10)
    p = common(sub.add_parser("collect"))
    p.add_argument("--days", type=int)
    p.add_argument("--no-spot", action="store_true")
    p = common(sub.add_parser("scan"))
    p.add_argument("--minutes", type=float, default=0)
    p.add_argument("--interval", type=int, default=60)
    for name in ("backtest", "validate", "research"):
        p = common(sub.add_parser(name), dates=True)
        p.add_argument("--families", type=fams, default=list(FAMILIES))
        p.add_argument("--params")
        p.add_argument("--folds", type=int, default=4)
        p.add_argument("--cycles", type=int, default=1)
    common(sub.add_parser("forecast"), dates=True)
    p = common(sub.add_parser("paper"))
    p.add_argument("--minutes", type=float, default=30)
    p.add_argument("--interval", type=int, default=60)
    p.add_argument("--family", default="portfolio")
    p.add_argument("--params")
    p.add_argument("--reset", action="store_true")
    sub.add_parser("stress")
    p = sub.add_parser("report")
    p.add_argument("--out", default="site")
    sub.add_parser("init-baselines")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO if a.v else logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    cfg = config.load(overrides=a.set)
    globals()["cmd_" + a.cmd.replace("-", "_")](cfg, a)


if __name__ == "__main__":
    main()
