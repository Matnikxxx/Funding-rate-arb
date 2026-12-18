"""Historical data store: one gzip CSV per series (git/Actions-cache friendly), every row with a provenance label.
Layout under data/:
  funding/<exchange>/<native>.csv.gz   ts, rate, interval_h, mark, source      (SETTLED funding only)
  perp/<exchange>/<native>.csv.gz      ts, open, high, low, close, volume, price_kind, source   (1h, ts = bar open)
  spot/<exchange>/<native>.csv.gz      ts, open, high, low, close, volume, source
  specs/<exchange>.json                contract specifications snapshot (+ fetched_at)
  coverage.json                        manifest: rows, first/last, gaps, provenance per series
Missing periods are recorded as gaps and never filled."""
from __future__ import annotations

import dataclasses as dc
import json
import os

import pandas as pd

from .models import HOUR_MS, EXCHANGE, ContractSpec

KINDS = ("funding", "perp", "spot")


class Store:
    def __init__(self, root="data"):
        self.root = root

    def path(self, kind, exchange, native):
        safe = native.replace("/", "_")
        return os.path.join(self.root, kind, exchange, f"{safe}.csv.gz")

    def read(self, kind, exchange, native) -> pd.DataFrame:
        p = self.path(kind, exchange, native)
        if not os.path.exists(p):
            return pd.DataFrame()
        return pd.read_csv(p).sort_values("ts").reset_index(drop=True)

    def upsert(self, kind, exchange, native, rows: list[dict]) -> int:
        if not rows:
            return 0
        new = pd.DataFrame(rows)
        if "source" not in new:
            new["source"] = EXCHANGE
        old = self.read(kind, exchange, native)
        df = pd.concat([old, new]).drop_duplicates("ts", keep="last").sort_values("ts")
        p = self.path(kind, exchange, native)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        df.to_csv(p, index=False, compression="gzip")
        return len(df) - len(old)

    def last_ts(self, kind, exchange, native):
        df = self.read(kind, exchange, native)
        return int(df["ts"].iloc[-1]) if len(df) else None

    def series(self) -> list[tuple[str, str, str]]:
        out = []
        for kind in KINDS:
            d = os.path.join(self.root, kind)
            if not os.path.isdir(d):
                continue
            for ex in sorted(os.listdir(d)):
                for fn in sorted(os.listdir(os.path.join(d, ex))):
                    if fn.endswith(".csv.gz"):
                        out.append((kind, ex, fn[:-7]))
        return out

    # ---- specs ----------------------------------------------------------------------------------------------
    def save_specs(self, exchange, specs: list[ContractSpec], fetched_at: int):
        p = os.path.join(self.root, "specs", f"{exchange}.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        old = json.load(open(p)) if os.path.exists(p) else {}
        changes = []
        new = {s.native: dc.asdict(s) for s in specs}
        for k, v in new.items():                          # contract-specification change log
            o = (old.get("specs") or {}).get(k)
            if o:
                diff = {f: (o.get(f), v[f]) for f in ("contract_size", "funding_interval_h", "funding_cap", "kind") if o.get(f) != v[f]}
                if diff:
                    changes.append({"native": k, "ts": fetched_at, "changes": diff})
        json.dump({"exchange": exchange, "fetched_at": fetched_at, "specs": new,
                   "change_log": (old.get("change_log") or []) + changes}, open(p, "w"), indent=1, default=str)
        return changes

    def load_specs(self, exchange) -> dict[str, ContractSpec]:
        p = os.path.join(self.root, "specs", f"{exchange}.json")
        if not os.path.exists(p):
            return {}
        names = {f.name for f in dc.fields(ContractSpec)}
        return {k: ContractSpec(**{a: b for a, b in v.items() if a in names}) for k, v in json.load(open(p))["specs"].items()}

    # ---- quality ---------------------------------------------------------------------------------------------
    @staticmethod
    def gaps(ts: pd.Series, expected_ms: float, tolerance=1.5) -> list[dict]:
        if len(ts) < 2:
            return []
        d = ts.diff()
        idx = d[d > expected_ms * tolerance].index
        return [{"from": int(ts[i - 1]), "to": int(ts[i]), "missing": int(round(d[i] / expected_ms)) - 1} for i in idx]

    def coverage(self, write=True) -> dict:
        out = {}
        for kind, ex, nat in self.series():
            df = self.read(kind, ex, nat)
            if df.empty:
                continue
            if kind == "funding":
                exp = float(df["ts"].diff().median()) if len(df) > 2 else 8 * HOUR_MS
            else:
                exp = HOUR_MS
            g = self.gaps(df["ts"], exp)
            out[f"{kind}/{ex}/{nat}"] = {
                "kind": kind, "exchange": ex, "native": nat, "rows": len(df), "first": int(df["ts"].iloc[0]),
                "last": int(df["ts"].iloc[-1]), "expected_step_h": exp / HOUR_MS, "gaps": len(g),
                "missing_points": sum(x["missing"] for x in g), "largest_gaps": sorted(g, key=lambda x: -x["missing"])[:5],
                "sources": df["source"].value_counts().to_dict() if "source" in df else {},
                "price_kind": df["price_kind"].iloc[-1] if "price_kind" in df else None}
        if write:
            os.makedirs(self.root, exist_ok=True)
            json.dump(out, open(os.path.join(self.root, "coverage.json"), "w"), indent=1)
        return out

    def fingerprint(self) -> str:
        """Identifies the dataset an experiment ran on (series, ranges, row counts)."""
        import hashlib
        cov = self.coverage(write=False)
        s = json.dumps({k: (v["rows"], v["first"], v["last"]) for k, v in sorted(cov.items())})
        return hashlib.sha256(s.encode()).hexdigest()[:16]
