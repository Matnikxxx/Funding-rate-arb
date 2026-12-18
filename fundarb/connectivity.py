"""Real connectivity test against public endpoints. Reports exactly what happened (latency, freshness, failures by
category, geo-blocks); nothing is assumed or fabricated. Output: results/connectivity.json."""
from __future__ import annotations

import dataclasses as dc
import json
import os
import time

from . import exchanges
from .collect import resolve
from .exchanges import ws
from .exchanges.base import ExchangeError
from .models import DAY_MS, now_ms


def _step(out, name, fn):
    t0 = time.perf_counter()
    try:
        v = fn()
        out[name] = {"ok": True, "ms": round((time.perf_counter() - t0) * 1000, 1), **(v or {})}
        return True
    except ExchangeError as e:
        out[name] = {"ok": False, "category": e.category, "error": str(e)[:300]}
    except Exception as e:
        out[name] = {"ok": False, "category": "parse", "error": f"{type(e).__name__}: {str(e)[:300]}"}
    return False


def test_exchange(name, asset="BTC", ws_seconds=0) -> dict:
    ex = exchanges.get(name)
    r = {"exchange": name, "tested_at": now_ms()}
    state = {}

    def contracts():
        specs = ex.contracts()
        sp = resolve(specs, asset)
        state["spec"] = sp
        return {"contracts": len(specs), "source": getattr(ex, "spec_source", "exchange_api"), "sample": dc.asdict(sp) if sp else None}

    if not _step(r, "contracts", contracts) or not state.get("spec"):
        r["ok"] = False
        return r
    sp = state["spec"]

    def snaps():
        s = ex.snapshots([sp.native])
        mine = [x for x in s if x.native == sp.native]
        x = mine[0] if mine else None
        return {"count": len(s), "sample": dc.asdict(x) if x else None,
                "data_age_ms": (now_ms() - x.ts) if x and x.ts else None}
    _step(r, "snapshots", snaps)
    _step(r, "funding_history_3d", lambda: {"events": len(ex.funding_history(sp.native, now_ms() - 3 * DAY_MS, now_ms()))})
    _step(r, "perp_bars_1d", lambda: (lambda b: {"bars": len(b[0]), "price_kind": b[1]})(ex.perp_bars(sp.native, now_ms() - DAY_MS, now_ms())))
    _step(r, "perp_book", lambda: (lambda b: {"levels": len(b.bids), "best_bid": b.bids[0][0] if b.bids else None})(ex.perp_book(sp.native, 20, sp)))
    if sp.spot_native and ex.has_spot:
        _step(r, "spot_book", lambda: (lambda b: {"levels": len(b.bids)})(ex.spot_book(sp.spot_native, 20)))
    if ws_seconds and name in ws.PROTOCOLS:
        r["websocket"] = ws.monitor(name, {sp.native: sp}, ws_seconds)
    r["http"] = ex.http.stats()
    r["ok"] = all(v.get("ok") for k, v in r.items() if isinstance(v, dict) and "ok" in v)
    return r


def run(names, ws_seconds=10, out="results/connectivity.json") -> dict:
    res = {"mocked": False, "tested_at": now_ms(), "exchanges": {n: test_exchange(n, ws_seconds=ws_seconds) for n in names}}
    res["summary"] = {n: ("ok" if v.get("ok") else "partial" if v.get("contracts", {}).get("ok") else "failed")
                      for n, v in res["exchanges"].items()}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out, "w"), indent=1, default=str)
    return res
