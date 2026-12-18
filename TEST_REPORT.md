# Test report

Run: `python -m pytest -v tests` on 2026-12-18T23:58Z, Python 3.13.18, pytest 9.1.1, numpy 2.5.3, pandas 3.0.5.

**Result: 92 passed in 13.55s** (no skips, no warnings).

All unit tests are deterministic and offline: exchange tests use payload
fixtures shaped like the venues' responses and an injected HTTP session; backtests use
`tests/synth.py`, a dataset explicitly flagged `synthetic=True`. Mocked tests
are separate from **real connectivity checks**, which are not part of the
pytest suite and are run with `python -m fundarb connectivity` (results in
`results/connectivity.json`, `mocked: false`).

## Coverage by area

| File | Tests | Covers |
|---|---|---|
| `test_mechanics.py` | 11 | funding direction (±), zero position, 4h vs 8h normalisation, linear multiplier, inverse (coin) payment, caps/floors, settlement grid, conservative qualification, per-venue expected funding, break-even |
| `test_exchanges.py` | 10 | parsers for all 8 venues (intervals in minutes/seconds/ms, OKX linear+inverse, Hyperliquid oracle/1h, Kraken absolute rate, XBT→BTC, Gate cap field), WS parsers, HTTP retry/backoff/classification, Binance archive fallback when geo-blocked, interval inference |
| `test_backtest.py` | 14 | accounting identity for spot-perp / perp-perp / both, funding only at settlements per leg, each payment = −qty × price × rate, no look-ahead, negative funding direction, different intervals, one-leg liquidation on a gap, cross-margin collateral, partial fills and matching, outages and missed fills, short-spot borrow, no trade when costs exceed funding |
| `test_scanner_margin_forecast.py` | 12 | spot-perp economics, negative funding needs borrow, perp-perp real settlement counts, stale/illiquid/liquidation classification, ranking by score not APR, liquidation price formula, cross margin, stress with one-leg liquidation and margin increase, portfolio limits, forecast models and honest evaluation, causal forecasts, break-even in 8h-equivalent settlements (regression) |
| `test_learning_versioning.py` | 6 | repository baselines intact and hash-locked, tamper detection, legal transitions / promotion requires gates, failure classification, research cycle reads records and avoids repeats, hypothesis exhaustion recorded |
| `test_paper.py` | 9 | hedged open + settlement with the venue's settled rate, persistence and reload, labelled fallback when a settlement is unpublished, liquidation warning and close, bounded run loop with session record, no order code, paper-vs-backtest comparison, maker entry waits for a trade-through then hedges (capped to hedge depth), unfilled maker entry expires at no cost |
| `test_execution_shrink.py` | 10 | maker fill rules need a trade-through, maker-leg choice and lower ex-ante cost, maker-taker backtests (spot-perp, perp-perp) fill causally with accounting residual 0, lower fees than taker, unfilled entries expire free and release capital, pending entries count against portfolio limits, allocation terminates when cash binds (regression), `shrink` / `shrunk` forecaster, strategy shrinkage toward the long-run mean |
| `test_safety_platform.py` | 20 | 13 forbidden live-trading / credential patterns, no credentials from the environment, workflows manual + bounded + secret-free, dashboard build (strict JSON, SYNTHETIC labels), JS syntax (node), CLI help, rule traceability to real code |

## Execution checks outside pytest (real data, 2026-12-18)

| Check | Command | Result |
|---|---|---|
| Connectivity | `python -m fundarb connectivity` | 6 ok, Binance partial (geo-blocked, archive used), Bybit failed (geo-blocked) |
| Collection | `python -m fundarb collect --days 365` | 7 venues × 5 assets; coverage in `data/coverage.json` |
| Backtests | `python -m fundarb backtest --families all` | 6 families ran; 0 trades (see research) ; accounting residual 0 |
| Exploratory backtests | `--params` overrides | trades on real data, accounting residual 0 |
| Research | `python -m fundarb research --families all --cycles 2` | 18 experiments on corrected data, all hypotheses rejected with reasons |
| Forecast | `python -m fundarb forecast` | 35 series evaluated walk-forward (incl. `shrunk`) |
| Maker / shrink backtests | `backtest --params '{...,"execution":"maker_taker","forecast_shrink":0.5}'` | 8 real-data runs, accounting residual 0, maker fill rate 87–100% |
| Research (maker/shrink) | `python -m fundarb research --families all --cycles 1/4/6` | EXP-0030 … EXP-0101, all rejected with reasons |
| Stress | `python -m fundarb stress` | `results/liquidation_stress.json` |
| Scanner | `python -m fundarb scan --minutes 0` | 30 live snapshots, 95 candidates, all `insufficient_profit` |
| Paper | `python -m fundarb paper --minutes 40` | 2 hedged positions, 3 real settlements booked from settled rates |
| Dashboard | `python -m fundarb report` + headless Chromium | all 8 pages render, 0 console errors |

## Defects found by execution and fixed

1. Break-even limit counted 1h settlements as 8h ones (strategy).
2. KuCoin futures klines: page larger than the 200-candle limit dropped 280 of every 480 hours.
3. Gate funding cap parsed from the wrong field.
4. Hyperliquid candle pagination hit HTTP 500 on an empty window; candles limited to the last 5000.
5. Gate funding history limited to 180 days.
6. `--params` replaced instead of merged family params.
7. `data.json` contained `Infinity`, which browsers reject (dashboard blank).
8. OKX WebSocket port 8443 reset by the network; port 443 works.

Each is recorded in `research/failure_database.json` / `research/research_journal.md`
and covered by a test where it is code logic.

## Not verified

* GitHub Actions workflows were not executed on GitHub (validated statically
  and their commands run locally).
* Bybit adapter against live data (geo-blocked); Binance live REST (geo-blocked).
