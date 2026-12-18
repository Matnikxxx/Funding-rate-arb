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

### Maker-taker execution (`"execution": "maker_taker"`, FR-COST-03)

Default is `taker` (all baselines). With `maker_taker` the leg with the larger
saving (taker − maker fee + half-spread) rests at the touch
(`limit = mid × (1 ∓ half_spread)`); the other leg is a taker hedge.

* A resting order is placed at `t` and can only fill on a **later** bar: a buy
  fills if that bar's low ≤ `limit × (1 − through_bps)`, a sell if its high ≥
  `limit × (1 + through_bps)`, then with probability `fill_prob` (queue
  position is unknown). Fill price = limit, fee = maker fee, no spread/impact.
* The hedge leg is a normal broker taker fill at the fill bar's close. If it
  fails the maker leg is unwound at cost (`maker_hedge_failed`).
* Unfilled entries expire after `timeout_h` at no cost (`maker_expired`);
  their capital is reserved and they count against portfolio limits while
  resting.
* Discretionary exits go maker-first and fall back to taker after
  `timeout_h`; risk exits (`leg_liquidated`, `basis_stop`, `end_of_test`) are
  always taker.
* Ex-ante candidate costs use maker fee + `adverse_bps` for the maker leg (no
  spread credit), taker for the hedge.

Parameters live in `config/fundarb.json → costs.maker` (`through_bps 1`,
`fill_prob 0.8`, `timeout_h 3`, `adverse_bps 1`). Metrics add a `maker` block
(posted / filled / expired counts per side, `fill_rate`, `avg_wait_h`).

### Forecast shrinkage (`"forecast_shrink": w`, FR-FC-02)

The strategy forecast is blended toward the series' mean over the previous
`shrink_prior_h` hours of settled funding (default 2160 h = 90 days):
`(1 − w) × forecast + w × prior`. Default `w = 0` (baselines unchanged). The
forecaster `shrunk` (50/50 of the window mean and the 10×-window mean) is also
evaluated by `python -m fundarb forecast`.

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
