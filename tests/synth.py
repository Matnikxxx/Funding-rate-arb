"""SYNTHETIC data for tests and engine verification only. Never real market history; every row is labelled
source='synthetic' and any backtest on it reports synthetic_data=True."""
from __future__ import annotations

import numpy as np
import pandas as pd

from fundarb.backtest.data import Dataset
from fundarb.models import HOUR_MS, SYNTHETIC, ContractSpec

T0 = 1_700_000_000_000 // HOUR_MS * HOUR_MS // (8 * HOUR_MS) * (8 * HOUR_MS)   # aligned to an 8h settlement


def bars(n, p0=100.0, vol=0.004, seed=0, drift=0.0, t0=T0, jump_at=None, jump=0.0):
    rng = np.random.default_rng(seed)
    r = rng.normal(drift, vol, n)
    if jump_at is not None:
        r[jump_at] += jump
    c = p0 * np.exp(np.cumsum(r))
    o = np.concatenate([[p0], c[:-1]])
    hi = np.maximum(o, c) * (1 + vol / 2)
    lo = np.minimum(o, c) * (1 - vol / 2)
    return pd.DataFrame({"ts": t0 + np.arange(n) * HOUR_MS, "open": o, "high": hi, "low": lo, "close": c,
                         "volume": np.full(n, 5e7), "price_kind": "mark", "source": SYNTHETIC})


def funding(n_hours, rate_fn, interval_h=8, t0=T0):
    ts = np.arange(t0 + interval_h * HOUR_MS, t0 + n_hours * HOUR_MS, interval_h * HOUR_MS)
    return pd.DataFrame({"ts": ts, "rate": [rate_fn(i) for i in range(len(ts))], "interval_h": float(interval_h), "source": SYNTHETIC})


def spec(ex, asset="BTC", interval_h=8, lot=0.001, spot=True):
    return ContractSpec(ex, f"{asset}USDT", asset, "USDT", "USDT", "linear", 1.0, interval_h, None, None, "mark", lot, 0.1, 50, None,
                        True, f"{asset}USDT" if spot else None)


def dataset(n=24 * 60, rate_a=lambda i: 0.0005, rate_b=lambda i: 0.00005, interval_b=8, seed=0, perp_jump=None, spot=True):
    """Two venues 'exa' and 'exb' for BTC: perp + spot bars that co-move (basis noise), funding per the given functions."""
    ds = Dataset()
    base = bars(n, seed=seed)
    for ex, rf, iv, s in (("exa", rate_a, 8, 1), ("exb", rate_b, interval_b, 2)):
        p = base.copy()
        noise = np.random.default_rng(seed + s).normal(0, 0.0002, n)
        p["close"] = p["close"] * (1 + noise)
        if perp_jump and ex == perp_jump[0]:
            i, j = perp_jump[1], perp_jump[2]
            p.loc[i:, ["close", "high", "low", "open"]] *= (1 + j)
            p.loc[i, "high"] = p.loc[i, "close"] * 1.01
            p.loc[i, "low"] = p.loc[i, "close"] * 0.99
        sp = base.copy()
        ds.add(ex, "BTC", spec(ex, interval_h=iv, spot=spot), p, funding(n, rf, iv), sp if spot else None)
    ds.fingerprint = "synthetic"
    ds.finalise()
    return ds
