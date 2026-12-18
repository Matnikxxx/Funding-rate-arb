"""Funding-rate forecasting and its honest out-of-sample evaluation.
All models are causal: the forecast made after settlement t only uses settlements <= t. Forecasts are estimates of
future funding, never confirmed payments. Inputs are HOURLY-normalised settled rates so venues with different
intervals are comparable.

Models: last value, rolling mean, EMA, rolling AR(1) (OLS on a trailing window), ridge regression on lags + rolling
stats (+ optional basis feature). Targets: next settlement and the mean of the next k settlements (what a carry trade
actually earns). Reversal model: empirical P(sign flip within k | |z| bucket), fitted on the first half, scored
(Brier) on the second half against the base rate."""
from __future__ import annotations

import numpy as np

METHODS = ("last", "mean", "ema", "ar1", "ridge", "shrunk")


def shrink(pred: float, prior: float, w: float) -> float:
    """Pull a forecast toward a prior (the series' long-run mean): (1 - w) * pred + w * prior, w in [0, 1]."""
    w = min(1.0, max(0.0, w))
    return (1 - w) * pred + w * prior


def predict(x: np.ndarray, method="mean", window=21, alpha=0.2, lam=1e-6, extra=None) -> float:
    """Forecast of the (hourly) rate for the coming settlements from history x (oldest first)."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return 0.0
    if method == "last" or len(x) < 3:
        return float(x[-1])
    if method == "mean":
        return float(x[-window:].mean())
    if method == "ema":
        w = (1 - alpha) ** np.arange(min(len(x), 5 * window))[::-1]
        y = x[-len(w):]
        return float((w * y).sum() / w.sum())
    if method == "ar1":
        y = x[-window - 1:]
        if len(y) < 5 or np.ptp(y[:-1]) <= 1e-12 * max(1e-12, np.abs(y).max()):
            return float(y.mean())
        b, a = np.polyfit(y[:-1], y[1:], 1)
        b = float(np.clip(b, -1, 1))
        return float(a + b * x[-1])
    if method == "ridge":
        return _ridge(x, window, lam, extra)
    if method == "shrunk":                      # trailing mean shrunk halfway toward a 10x longer mean
        return shrink(float(x[-window:].mean()), float(x[-10 * window:].mean()), 0.5)
    raise ValueError(method)


def _features(x, i, window):
    w = x[max(0, i - window + 1): i + 1]
    return [1.0, x[i], x[i - 1] if i >= 1 else x[i], x[i - 2] if i >= 2 else x[i], w.mean(), w.std()]


def _ridge(x, window, lam, extra=None):
    n = len(x)
    train = range(max(3, n - 10 * window), n - 1)
    if len(train) < 10:
        return float(x[-window:].mean())
    X = np.array([_features(x, i, window) + ([extra[i]] if extra is not None else []) for i in train])
    y = np.array([x[i + 1] for i in train])
    sd = X.std(axis=0)
    sd[sd == 0] = 1
    mu = X.mean(axis=0)
    mu[0], sd[0] = 0, 1
    Z = (X - mu) / sd
    beta = np.linalg.solve(Z.T @ Z + lam * len(y) * np.eye(Z.shape[1]), Z.T @ y)
    f = np.array(_features(x, n - 1, window) + ([extra[n - 1]] if extra is not None else []))
    return float(((f - mu) / sd) @ beta)


def evaluate(x: np.ndarray, methods=METHODS, horizon=1, warmup=42, window=21, extra=None) -> dict:
    """Walk-forward one-step evaluation. horizon k: target = mean of the next k values."""
    x = np.asarray(x, float)
    n = len(x)
    if n < warmup + horizon + 10:
        return {"n": n, "note": "series too short to evaluate"}
    targets = np.array([x[i + 1:i + 1 + horizon].mean() for i in range(warmup, n - horizon)])
    res = {"n_forecasts": len(targets), "horizon": horizon}
    preds = {}
    for m in methods:
        p = np.array([predict(x[:i + 1], m, window, extra=extra[:i + 1] if extra is not None else None) for i in range(warmup, n - horizon)])
        preds[m] = p
        err = p - targets
        res[m] = {"mae": float(np.abs(err).mean()), "rmse": float(np.sqrt((err ** 2).mean())),
                  "direction_acc": float((np.sign(p) == np.sign(targets)).mean()), "bias": float(err.mean())}
    base = res["last"]["mae"]
    for m in methods:
        res[m]["skill_vs_last"] = 1 - res[m]["mae"] / base if base > 0 else 0.0
    res["best"] = min(methods, key=lambda m: res[m]["mae"])
    res["zero_mae"] = float(np.abs(targets).mean())
    return res


def reversal_model(x: np.ndarray, k=3, window=90, buckets=(0, 1, 2, 3, np.inf)) -> dict:
    """P(sign of x flips at least once in the next k settlements | |z| bucket); fitted on first half, Brier-scored on
    the second half. Tests whether extreme funding predicts reversal or just risk."""
    x = np.asarray(x, float)
    n = len(x)
    rows = []
    for i in range(window, n - k):
        w = x[i - window:i + 1]
        sd = w.std()
        z = (x[i] - w.mean()) / sd if sd > 0 else 0.0
        flip = bool(np.any(np.sign(x[i + 1:i + 1 + k]) != np.sign(x[i])))
        rows.append((abs(z), flip))
    if len(rows) < 40:
        return {"note": "series too short", "n": len(rows)}
    half = len(rows) // 2
    tr, te = rows[:half], rows[half:]
    probs, out = [], {"buckets": []}
    base = np.mean([f for _, f in tr])
    for lo, hi in zip(buckets, buckets[1:]):
        sel = [f for z, f in tr if lo <= z < hi]
        p = float(np.mean(sel)) if len(sel) >= 5 else float(base)
        probs.append((lo, hi, p))
        out["buckets"].append({"z_from": lo, "z_to": None if hi == np.inf else hi, "n_train": len(sel), "p_flip": p,
                               "n_test": sum(1 for z, _ in te if lo <= z < hi),
                               "test_flip_rate": float(np.mean([f for z, f in te if lo <= z < hi])) if any(lo <= z < hi for z, _ in te) else None})
    pred = [next(p for lo, hi, p in probs if lo <= z < hi) for z, _ in te]
    act = [float(f) for _, f in te]
    out["brier_model"] = float(np.mean((np.array(pred) - act) ** 2))
    out["brier_base_rate"] = float(np.mean((base - np.array(act)) ** 2))
    out["base_rate"] = float(base)
    out["improves_on_base"] = out["brier_model"] < out["brier_base_rate"]
    return out


def persistence(x: np.ndarray, max_lag=10) -> dict:
    """Autocorrelation of funding (persistence) and the distribution of same-sign run lengths."""
    x = np.asarray(x, float)
    if len(x) < max_lag + 5:
        return {}
    xc = x - x.mean()
    den = (xc ** 2).sum()
    acf = [float((xc[:-l] * xc[l:]).sum() / den) for l in range(1, max_lag + 1)] if den > 0 else []
    runs, cur = [], 1
    for a, b in zip(x, x[1:]):
        if np.sign(a) == np.sign(b):
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    runs.append(cur)
    return {"acf": acf, "mean_run": float(np.mean(runs)), "max_run": int(max(runs)), "positive_frac": float((x > 0).mean()),
            "mean": float(x.mean()), "std": float(x.std()), "p01": float(np.quantile(x, 0.01)), "p99": float(np.quantile(x, 0.99))}
