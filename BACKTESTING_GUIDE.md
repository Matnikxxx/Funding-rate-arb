# Backtesting guide

## Run

```bash
python -m fundarb collect --days 365                       # real history into data/
python -m fundarb backtest --families all                  # one run per family
python -m fundarb backtest --families perp_perp --exchanges okx,gate --assets BTC,ETH \
        --start 2026-06-01 --end 2026-12-01 --params '{"horizon_h":720}'
python -m fundarb validate --families perp_perp            # splits, walk-forward, sensitivity, gates
python -m fundarb --set costs.latency_ms=1000 backtest --families spot_perp   # config override
```

Outputs: `results/backtests/<id>.json` (metrics, params, coverage, data
fingerprint, curve, trades), `reports/trades_<id>.csv`, an entry in
`research/backtest_history.json`, and failures in
`research/failure_database.json`.

## Engine (fundarb/backtest/engine.py)

Hourly event loop over the union of all perp bar close times:

1. **Settlements**: for every open leg, each settlement printed in
   `(last, t]` is applied if the position qualifies, with the **settled** rate
   and the venue price at that hour (`funding_log` keeps every payment).
2. **Margin**: per leg, liquidation checked at the bar's adverse extreme;
   isolated or cross; top-ups delayed and charged.
3. **Borrow**: hourly on short-spot legs.
4. **Exits**: strategy exits, basis stop, max hold; closes deferred while a
   venue is in an outage.
5. **Entries**: candidates → portfolio allocation → broker fills.

Broker: taker fee + half-spread + impact (bps per % of hourly volume) +
latency drift (σ_h × √(latency / 1h)); fills capped at `max_participation` of
hourly volume (partial); `missed_fill_prob` per order; `outage_prob_h` per
venue hour. If the second leg fails, the first is unwound at cost.

## Causality rules (FR-BT-01..03)

* Bars are indexed by close time (`open_ts + 1h`).
* Forecasts use settled history `≤ t`; no historical projected rates exist
  (conflict C-01), so decisions never use them.
* Legs are matched in base units after lot rounding.

## Metrics (fundarb/backtest/metrics.py)

funding received / paid / net, fees, slippage, borrow, transfer fees, net
profit, ROI, annualised return, win rate, profit factor, max drawdown,
Sharpe, Sortino (hourly → annualised), average hold, capital and margin
utilisation, average funding per settlement, forecast error and direction
accuracy, basis P&L, residual directional exposure, liquidation events,
exchange exposure, return on allocated capital, breakdown by type and exit
reason, and `accounting_residual` (= equity change − Σ trade P&L; must be 0).

## Validation (fundarb/validation.py)

* Splits 50% train / 25% validation / 25% test (test reserved for decisions).
* Walk-forward: `folds` rolling windows; the entry-hurdle multiplier is
  re-selected on each prior window.
* Sensitivity: ±25% on key parameters.
* Regimes: positive / negative / low / extreme funding, high / low volatility.
* Stress: costs × 1.5, outages 2%/h.
