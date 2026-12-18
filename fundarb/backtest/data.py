"""Backtest dataset: hourly reference-price bars (indexed by bar CLOSE time, so price_at(t) is only known at t) and
settled funding events per instrument. All lookups are causal: nothing after `t` is ever returned."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..collect import resolve
from ..models import HOUR_MS, ContractSpec, SYNTHETIC
from ..store import Store


class Series:
    """Bars indexed by close time (ts_open + 1h). Arrays for fast searchsorted."""

    def __init__(self, df: pd.DataFrame, source="exchange_api", price_kind="mark"):
        df = df.sort_values("ts")
        self.t = (df["ts"].to_numpy(np.int64) + HOUR_MS)
        self.close = df["close"].to_numpy(float)
        self.high = df["high"].to_numpy(float) if "high" in df else self.close
        self.low = df["low"].to_numpy(float) if "low" in df else self.close
        self.vol = df["volume"].to_numpy(float) if "volume" in df and df["volume"].notna().any() else None
        self.source, self.price_kind = source, price_kind
        lr = np.diff(np.log(self.close), prepend=np.nan)
        self.ret = lr

    def idx(self, t):
        """Index of the bar that closed exactly at t, or -1 (data missing = venue treated as unavailable)."""
        i = np.searchsorted(self.t, t)
        return i if i < len(self.t) and self.t[i] == t else -1

    def last_idx(self, t):
        return np.searchsorted(self.t, t, side="right") - 1

    def price(self, t):
        i = self.idx(t)
        return float(self.close[i]) if i >= 0 else None

    def vol_h(self, t, n=72):
        i = self.last_idx(t)
        if i < 5:
            return None
        r = self.ret[max(1, i - n + 1): i + 1]
        r = r[np.isfinite(r)]
        return float(np.std(r, ddof=1)) if len(r) > 3 else None

    def volume_usd(self, t, n=24):
        if self.vol is None:
            return None
        i = self.last_idx(t)
        if i < 0:
            return None
        v = self.vol[max(0, i - n + 1): i + 1]
        v = v[np.isfinite(v)]
        return float(v.mean()) if len(v) else None


class Funding:
    def __init__(self, df: pd.DataFrame, default_interval_h: float):
        df = df.sort_values("ts")
        self.t = df["ts"].to_numpy(np.int64)
        self.rate = df["rate"].to_numpy(float)
        iv = df["interval_h"].to_numpy(float) if "interval_h" in df else np.full(len(df), np.nan)
        # where the venue did not record the interval, use the observed gap to the previous settlement (causal)
        gaps = np.diff(self.t, prepend=self.t[0] - int(default_interval_h * HOUR_MS)) / HOUR_MS if len(self.t) else iv
        iv = np.where(np.isfinite(iv) & (iv > 0), iv, np.clip(np.round(gaps * 4) / 4, 0.25, 24))
        self.interval = iv
        self.hourly = self.rate / self.interval
        self.mark = df["mark"].to_numpy(float) if "mark" in df else np.full(len(df), np.nan)

    def upto(self, t):
        """Number of settlements with ts <= t."""
        return int(np.searchsorted(self.t, t, side="right"))

    def between(self, t0, t1):
        a, b = np.searchsorted(self.t, t0, side="right"), np.searchsorted(self.t, t1, side="right")
        return range(a, b)


class Dataset:
    def __init__(self):
        self.specs: dict[tuple, ContractSpec] = {}
        self.perp: dict[tuple, Series] = {}
        self.spot: dict[tuple, Series] = {}
        self.funding: dict[tuple, Funding] = {}
        self.synthetic = False
        self.fingerprint = None
        self.grid = np.array([], dtype=np.int64)

    # ---- construction -----------------------------------------------------------------------------------------
    @classmethod
    def from_store(cls, store: Store, exchanges, assets, start=None, end=None, quotes=("USDT", "USDC", "USD")):
        ds = cls()
        for ex in exchanges:
            specs = list(store.load_specs(ex).values())
            for a in assets:
                sp = resolve(specs, a, quotes)
                if sp is None:
                    continue
                f = store.read("funding", ex, sp.native)
                p = store.read("perp", ex, sp.native)
                if f.empty or p.empty:
                    continue
                if start:
                    f, p = f[f.ts >= start - 60 * 24 * HOUR_MS], p[p.ts >= start - 60 * 24 * HOUR_MS]   # warm-up history
                if end:
                    f, p = f[f.ts <= end], p[p.ts < end]
                ds.add(ex, a, sp, p, f, store.read("spot", ex, sp.spot_native) if sp.spot_native else None)
        ds.fingerprint = store.fingerprint()
        ds.finalise(start, end)
        return ds

    def add(self, ex, asset, spec, perp_df, funding_df, spot_df=None):
        k = (ex, asset)
        self.specs[k] = spec
        src = perp_df["source"].iloc[0] if "source" in perp_df and len(perp_df) else "exchange_api"
        self.synthetic |= src == SYNTHETIC
        self.perp[k] = Series(perp_df, src, perp_df["price_kind"].iloc[0] if "price_kind" in perp_df and len(perp_df) else "mark")
        self.funding[k] = Funding(funding_df, spec.funding_interval_h)
        if spot_df is not None and len(spot_df):
            self.spot[k] = Series(spot_df, src)

    def finalise(self, start=None, end=None):
        ts = np.unique(np.concatenate([s.t for s in self.perp.values()])) if self.perp else np.array([], np.int64)
        if len(ts):
            lo, hi = ts[0], ts[-1]
            grid = np.arange(lo, hi + 1, HOUR_MS, dtype=np.int64)
            if start:
                grid = grid[grid >= start]
            if end:
                grid = grid[grid <= end]
            self.grid = grid

    def window(self, start, end):
        """Same data, restricted decision grid (history before `start` stays visible for warm-up: causal)."""
        d = Dataset()
        d.specs, d.perp, d.spot, d.funding, d.synthetic, d.fingerprint = self.specs, self.perp, self.spot, self.funding, self.synthetic, self.fingerprint
        d.grid = self.grid[(self.grid >= start) & (self.grid <= end)]
        return d

    # ---- causal accessors -------------------------------------------------------------------------------------
    def keys(self):
        return sorted(self.perp)

    def series(self, market, k):
        return (self.perp if market == "perp" else self.spot).get(k)

    def price(self, market, k, t):
        s = self.series(market, k)
        return s.price(t) if s else None

    def settled_hourly(self, k, t, n=None):
        f = self.funding[k]
        j = f.upto(t)
        a = 0 if n is None else max(0, j - n)
        return f.hourly[a:j]

    def coverage(self):
        out = {}
        for k in self.keys():
            f, p = self.funding[k], self.perp[k]
            out[f"{k[0]}:{k[1]}"] = {"funding_events": len(f.t), "perp_bars": len(p.t), "spot_bars": len(self.spot[k].t) if k in self.spot else 0,
                                     "first": int(p.t[0]) if len(p.t) else None, "last": int(p.t[-1]) if len(p.t) else None,
                                     "price_kind": p.price_kind, "source": p.source}
        return out
