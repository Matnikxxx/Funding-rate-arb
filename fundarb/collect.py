"""Historical collection: settled funding, perp reference-price bars and spot bars for universe x exchanges.
Incremental (resumes from the last stored timestamp). Failures are recorded per series, never papered over.
    python -m fundarb collect --exchanges okx,hyperliquid --assets BTC,ETH --days 365"""
from __future__ import annotations

import dataclasses as dc
import json
import logging
import os

from . import exchanges
from .exchanges.base import ExchangeError
from .models import DAY_MS, HOUR_MS, EXCHANGE, ContractSpec, now_ms
from .store import Store

log = logging.getLogger("fundarb.collect")


def resolve(specs: list[ContractSpec], asset: str, quotes=("USDT", "USDC", "USD")) -> ContractSpec | None:
    """The linear perpetual for `asset`, preferring quote currencies in order."""
    c = [s for s in specs if s.asset == asset and s.kind == "linear" and s.active]
    for q in quotes:
        for s in c:
            if s.quote == q:
                return s
    return None


def collect(cfg, store: Store, exchange_names, assets, days, end_ms=None, spot=True) -> dict:
    end_ms = end_ms or now_ms()
    report = {"end": end_ms, "days": days, "exchanges": {}}
    for name in exchange_names:
        ex = exchanges.get(name)
        er = report["exchanges"][name] = {"series": {}, "error": None}
        try:
            specs = ex.contracts()
            store.save_specs(name, specs, end_ms)
            er["spec_source"] = getattr(ex, "spec_source", "exchange_api")
        except ExchangeError as e:
            er["error"] = str(e)
            log.warning("%s contracts failed: %s", name, e)
            continue
        for a in assets:
            sp = resolve(specs, a, tuple(cfg["universe"]["quote_preference"]))
            if sp is None:
                er["series"][a] = {"error": "no linear perpetual listed"}
                continue
            r = er["series"][a] = {"native": sp.native, "spot_native": sp.spot_native}
            start_default = end_ms - days * DAY_MS
            jobs = [("funding", sp.native, lambda s, e: [dict(ts=x.ts, rate=x.rate, interval_h=x.interval_h, mark=x.mark, source=x.source)
                                                          for x in ex.funding_history(sp.native, s, e)])]

            def perp(s, e, sp=sp):
                bars, kind = ex.perp_bars(sp.native, s, e)
                return [dict(**dc.asdict(b), price_kind=kind, source=EXCHANGE) for b in bars]
            jobs.append(("perp", sp.native, perp))
            if spot and sp.spot_native and ex.has_spot:
                jobs.append(("spot", sp.spot_native, lambda s, e, sp=sp: [dict(**dc.asdict(b), source=EXCHANGE)
                                                                          for b in ex.spot_bars(sp.spot_native, s, e)]))
            for kind, native, fn in jobs:
                last = store.last_ts(kind, name, native)
                start = max(start_default, (last + 1) if last else start_default)
                try:
                    rows = fn(start, end_ms) if start < end_ms - HOUR_MS else []
                    if kind == "perp":                # drop the still-forming bar: only closed bars are history
                        rows = [x for x in rows if x["ts"] + HOUR_MS <= end_ms]
                    r[kind] = {"new_rows": store.upsert(kind, name, native, rows), "fetched": len(rows)}
                except ExchangeError as e:
                    r[kind] = {"error": str(e)}
                    log.warning("%s %s %s: %s", name, native, kind, e)
                except Exception as e:      # parsing surprises are reported per series
                    r[kind] = {"error": f"{type(e).__name__}: {e}"}
                    log.exception("%s %s %s", name, native, kind)
        er["http"] = ex.http.stats()
    report["coverage"] = store.coverage()
    os.makedirs("results", exist_ok=True)
    json.dump(report, open("results/collect_report.json", "w"), indent=1, default=str)
    return report
