# GitHub Actions guide

All workflows are manual (`workflow_dispatch`); only `tests.yml` also runs on
push / pull request. No schedules, no paid runners, no secrets (only the
built-in `GITHUB_TOKEN` to push state).

| Control | Workflow | Inputs (defaults) |
|---|---|---|
| Exchange connectivity tests | `connectivity.yml` | `exchanges` (all), `ws_seconds` 10 |
| Collect history | `collect.yml` | `exchanges` okx,hyperliquid,gate,bitget,kucoin,binance,kraken; `assets`; `days` 365 |
| **Start funding scanner** | `scanner.yml` | `minutes` 30, `interval` 120 s, `exchanges`, `assets`, `refresh_history_days` 30 |
| **Stop scanner / paper** | `stop.yml` | `target` scanner \| paper \| both — cancels in-progress runs |
| Run historical backtest | `backtest.yml` | `families` all, `collect_days` 0, `exchanges`, `assets`, `start`, `end`, `validate` false |
| Run research cycle | `research.yml` | `families` all, `cycles` 1, `collect_days` 0, `folds` 4 |
| Run funding forecast analysis | `forecast.yml` | `collect_days` 0 |
| **Start paper trading** | `paper.yml` | `minutes` 60, `interval` 60, `family` portfolio, `exchanges`, `assets`, `reset` false |
| Generate reports | `reports.yml` | – (publishes dashboard to `gh-pages`) |
| Tests | `tests.yml` | – |

## State persistence

`scripts/state_branch.sh pull` restores `research/ state/ results/ data/
reports/` from the `fundarb-state` branch at job start;
`scripts/state_branch.sh push "<msg>" "<dirs>"` commits back only the
directories that workflow owns on top of the latest state branch, retrying up to 5 times if a concurrent push wins. The push
step runs with `if: always()`, so cancelled or failed runs still persist
partial state.

## Concurrency and cancellation

* `research`, `backtest`, `forecast` share group `fundarb-research-writer`
  (queued, never cancelled mid-write).
* Scanner and paper have their own groups; `stop.yml` cancels them through
  the Actions API. The Python processes trap SIGTERM, finish the current
  tick and save atomically.
* Every job has `timeout-minutes`; scanner/paper `minutes` inputs are capped
  below it.

## Minutes budget

Typical: connectivity ~2 min, collect 365 days ~10–15 min, backtest all
families ~4 min, research one cycle all families ~30–60 min, paper/scanner
as requested. Use `families`, `exchanges` and `assets` inputs to narrow runs.

## Enabling

1. Settings → Actions → General → Workflow permissions: *Read and write*.
2. Settings → Pages → deploy from branch `gh-pages` (for the dashboard).
3. Run *collect*, then *backtest*/*research*, then *reports*.

Geo note: GitHub-hosted runners are in the US; Binance (fapi) and Bybit
block US IPs. Binance history still comes from `data.binance.vision`.
