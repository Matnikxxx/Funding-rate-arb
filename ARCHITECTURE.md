# Architecture

```
                 public REST / WS (read-only)                      GitHub Actions (workflow_dispatch)
 ┌──────────┐   ┌─────────────────────────────┐                   ┌──────────────────────────────┐
 │ venues   │──▶│ fundarb/exchanges/* adapters │──▶ connectivity  │ connectivity / collect / scan │
 └──────────┘   │  Http (retry, rate limit)    │──▶ collect ──▶ data/ (gzip CSV + specs + coverage)
                │  ws.py monitors              │──▶ scanner ──▶ results/scanner/                     │
                └─────────────────────────────┘                   │ backtest / research / forecast│
                             │ snapshots, books                    │ paper / reports / stop        │
                             ▼                                     └──────────────┬───────────────┘
 mechanics.py ── costs.py ── margin.py ── portfolio.py ── strategies.py           │ state branch
      │              │           │              │             │                   ▼  fundarb-state
      └──────────────┴───────────┴──────┬───────┴─────────────┘          research/ state/ results/ data/ reports/
                                        ▼
            backtest/ (data, engine, metrics) ── validation.py ── versioning.py ── learning.py ── research.py
                                        │                                                  │
                                        ▼                                                  ▼
                                    paper.py (live, paper only)                   research/*.json|md
                                        │
                                        ▼
                         reports.py ──▶ reports/*.md|csv, site/ (dashboard + data.json) ──▶ gh-pages
```

## Modules

| Module | Responsibility |
|---|---|
| `models.py` | `ContractSpec`, `FundingSnapshot`, `FundingEvent`, `Bar`, `Book`; provenance labels `exchange_api / reconstructed / simulated / synthetic`. |
| `mechanics.py` | Sign convention, normalisation, linear/inverse payments, settlement grid, qualification, expected leg funding, break-even. |
| `exchanges/` | One adapter per venue with pure `parse_*` functions (unit tested on fixtures) and thin fetchers; `ws.py` public stream monitors. No private endpoints exist. |
| `store.py`, `collect.py` | Incremental gzip-CSV store per series, contract change log, gap detection, coverage report. |
| `connectivity.py` | Real per-step venue checks, latency, freshness, WS stability → `results/connectivity.json` (`mocked: false`). |
| `costs.py` | Fees, half-spread, impact, latency drift, borrow, maintenance-margin tiers. |
| `scanner.py` | Live opportunity evaluation, 10 categories, break-even, ranking. |
| `forecast.py` | last / mean / EMA / AR(1) / ridge forecasters, walk-forward evaluation, reversal model, persistence. |
| `strategies.py` | One parametrised `FundingStrategy` for all six families. |
| `positions.py` | Per-leg accounting: fees, slippage, funding log, borrow, margin, basis P&L. |
| `margin.py`, `liquidation.py` | Isolated/cross margin, liquidation price, top-ups, stress scenarios. |
| `portfolio.py` | Capital need, greedy allocation under limits, exposure. |
| `backtest/` | Causal hourly event engine, broker (fills, outages), metrics. |
| `validation.py` | Splits, walk-forward, sensitivity, regimes, the 8 promotion gates. |
| `versioning.py` | Hash-locked baselines, versions, legal transitions. |
| `learning.py`, `research.py` | Failure analysis, permanent records, hypothesis library, research cycle. |
| `paper.py` | Live paper engine with persistent state and real settlement events. |
| `reports.py` | Markdown/CSV reports and dashboard bundle. |

## Separation from the cross-exchange project

The cross-exchange arbitrage system lives in `matnikxxx/crypto-arb` and is
untouched. This repository is an independent module; it vendors only
`xarb/fill.py` (order-book walking → `fundarb/fill.py`) and adapts ideas from
its metrics and results-branch script. Shared rules carried over: no order
endpoints, no 24/7 schedules, no paid dependencies, no fabricated data.

## Data flow guarantees

* Every stored row has a UTC millisecond timestamp and a `source` label.
* Backtest bars are indexed by close time; decisions at `t` see only bars
  closed and settlements printed by `t`.
* Synthetic datasets (tests only) set `synthetic=True`, fail the data-quality
  gate, and are badged `SYNTHETIC` in reports and the dashboard.
* Each GitHub workflow pushes only the directories it owns to the
  `fundarb-state` branch, so concurrent workflows do not overwrite each other.
