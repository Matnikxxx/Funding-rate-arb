"""Backtest metrics (adapted from Crypto-arb backtest/metrics.py). Everything is NET of fees, slippage, borrow and
liquidation losses unless the key says gross. Funding income is reported separately from price (basis) P&L.
Annualised figures are only reported for periods of at least 30 days."""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_DAYS_FOR_ANNUAL = 30


def summarize(engine, trades: list[dict]) -> dict:
    cap = engine.capital
    m = {"capital": cap}
    if not engine.curve:
        return {**m, "note": "no decision steps (empty grid)"}
    df = pd.DataFrame(engine.curve, columns=["ts", "equity", "gross", "delta"]).drop_duplicates("ts", keep="last")
    df.index = pd.to_datetime(df.pop("ts"), unit="ms", utc=True)
    final = float(df["equity"].iloc[-1])
    days = (df.index[-1] - df.index[0]).total_seconds() / 86400
    dd = df["equity"] / df["equity"].cummax() - 1
    daily = df["equity"].resample("1D").last().dropna().pct_change().dropna()
    tot = lambda k: float(sum(t[k] for t in trades))
    m.update(start=str(df.index[0]), end=str(df.index[-1]), days=round(days, 2), final_equity=final, net_profit=final - cap,
             net_roi=final / cap - 1, max_drawdown=float(dd.min()),
             total_funding_received=tot("funding_received") if trades else 0.0, total_funding_paid=tot("funding_paid") if trades else 0.0,
             total_fees=tot("fees") if trades else 0.0, total_slippage=tot("slippage") if trades else 0.0,
             total_borrow=tot("borrow") if trades else 0.0, basis_pnl=tot("basis_pnl") if trades else 0.0,
             liquidation_losses=tot("liquidation_loss") if trades else 0.0, transfer_fees=engine.transfer_fees)
    m["net_funding_income"] = m["total_funding_received"] - m["total_funding_paid"]
    m["accounting_residual"] = m["net_profit"] - (sum(t["net_pnl"] for t in trades) - engine.transfer_fees)
    if days >= 2 and len(daily) >= 2 and daily.std() > 0:
        m["sharpe"] = float(daily.mean() / daily.std(ddof=1) * np.sqrt(365))
        dn = daily[daily < 0]
        m["sortino"] = float(daily.mean() / dn.std(ddof=1) * np.sqrt(365)) if len(dn) > 1 and dn.std() > 0 else None
    else:
        m["sharpe"] = m["sortino"] = None
    m["annualised_return"] = float((final / cap) ** (365 / days) - 1) if days >= MIN_DAYS_FOR_ANNUAL and final > 0 else None
    m["capital_utilisation"] = float((df["gross"] / 2 / df["equity"]).mean())
    m["time_in_market"] = float((df["gross"] > 0).mean())
    m["residual_directional_exposure_avg_usd"] = float(df["delta"].abs().mean())
    m["residual_directional_exposure_max_usd"] = float(df["delta"].abs().max())
    n = len(trades)
    m["trades"] = n
    if n:
        p = np.array([t["net_pnl"] for t in trades])
        w, l = p[p > 0], p[p < 0]
        m.update(win_rate=float((p > 0).mean()), profit_factor=float(w.sum() / abs(l.sum())) if len(l) else None,
                 avg_trade_net=float(p.mean()), best_trade=float(p.max()), worst_trade=float(p.min()),
                 avg_hold_h=float(np.mean([t["hold_h"] for t in trades])),
                 settlements=int(sum(t["settlements"] for t in trades)),
                 liquidation_events=int(sum(t["liquidated_legs"] for t in trades)),
                 by_type={k: _grp([t for t in trades if t["type"] == k]) for k in sorted({t["type"] for t in trades})},
                 by_exit={k: _grp([t for t in trades if t["exit_reason"] == k]) for k in sorted({str(t["exit_reason"]) for t in trades})})
        m["avg_funding_per_settlement"] = m["net_funding_income"] / m["settlements"] if m["settlements"] else None
        fe = [t for t in trades if t["hold_h"] > 0]
        if fe:
            exp = np.array([t["expected_funding"] for t in fe])
            act = np.array([t["net_funding"] for t in fe])
            m["funding_forecast"] = {"expected_total": float(exp.sum()), "realised_total": float(act.sum()),
                                     "mae": float(np.abs(exp - act).mean()),
                                     "realised_over_expected": float(act.sum() / exp.sum()) if exp.sum() else None}
    else:
        m.update(win_rate=None, profit_factor=None, liquidation_events=0)
    mu = engine.margin_util
    m["margin_ratio_min"] = float(min(mu)) if mu else None
    m["margin_ratio_p05"] = float(np.quantile(mu, 0.05)) if mu else None
    ex = {}
    for t in trades:
        for e in t["exchanges"]:
            ex[e] = ex.get(e, 0) + t["notional"]
    m["exchange_exposure_notional"] = ex
    m["return_on_allocated_capital"] = m["net_profit"] / cap
    ev = {}
    for e in engine.events:
        if e["event"].startswith("maker_"):
            k = f'{e["event"]}_{e.get("kind", "open")}' if e["event"] in ("maker_posted", "maker_filled", "maker_expired") else e["event"]
            ev[k] = ev.get(k, 0) + 1
    if ev:
        posted = ev.get("maker_posted_open", 0) + ev.get("maker_posted_close", 0)
        filled = ev.get("maker_filled_open", 0) + ev.get("maker_filled_close", 0)
        m["maker"] = {**ev, "fill_rate": filled / posted if posted else None,
                      "avg_wait_h": float(np.mean(w)) if (w := [e["age_h"] for e in engine.events if e["event"] == "maker_filled"]) else None}
    return m


def _grp(ts):
    if not ts:
        return {}
    p = [t["net_pnl"] for t in ts]
    return {"trades": len(ts), "net_pnl": float(sum(p)), "win_rate": float(np.mean([x > 0 for x in p])),
            "net_funding": float(sum(t["net_funding"] for t in ts)), "costs": float(sum(t["fees"] + t["slippage"] + t["borrow"] for t in ts)),
            "basis_pnl": float(sum(t["basis_pnl"] for t in ts))}


def downsample(curve, n=1000):
    if len(curve) <= n:
        return [list(c) for c in curve]
    idx = np.linspace(0, len(curve) - 1, n).astype(int)
    return [list(curve[i]) for i in idx]
