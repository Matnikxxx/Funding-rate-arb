# fundarb — funding-rate arbitrage research & paper-trading platform

> **PAPER TRADING ONLY.** No real orders, no real trading, no withdrawals.
> The code contains no API-key handling, no request signing and no private or
> order endpoints; a test fails the build if any appear.

A research platform for crypto funding-rate arbitrage: public market data
from eight venues, a funding mechanics engine, a live opportunity scanner,
forecasting, an event-driven backtester with margin/liquidation modelling,
a deterministic self-learning research loop with immutable baselines and
versioning, walk-forward validation, a live paper-trading engine, portfolio
allocation, a static dashboard, and manual GitHub Actions controls.

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q tests                      # 80 deterministic tests, no network
python -m fundarb connectivity                 # real venue checks -> results/connectivity.json
python -m fundarb collect --days 365           # real history -> data/
python -m fundarb scan --minutes 0             # one live scan -> results/scanner/latest.json
python -m fundarb backtest --families all      # -> results/backtests/, reports/trades_*.csv
python -m fundarb validate --families perp_perp
python -m fundarb research --families all --cycles 1
python -m fundarb forecast                     # -> results/forecast.json
python -m fundarb stress                       # -> results/liquidation_stress.json
python -m fundarb paper --minutes 30 --interval 60 --family portfolio
python -m fundarb report --out site            # reports/ + site/ (open site/index.html)
```

Global config overrides: `python -m fundarb --set costs.latency_ms=1000 backtest ...`
(`config/fundarb.json`).

## Documentation

| Topic | File |
|---|---|
| Specification (immutable) | [docs/strategies/ORIGINAL_SPECIFICATION.md](docs/strategies/ORIGINAL_SPECIFICATION.md) |
| Rule knowledge base (42 rules, 3 conflicts) | [docs/strategies/funding_rules.md](docs/strategies/funding_rules.md) |
| Strategies | [funding_rate_arbitrage](docs/strategies/funding_rate_arbitrage.md), [spot-perp](docs/strategies/spot_perpetual_arbitrage.md), [perp-perp](docs/strategies/perpetual_perpetual_arbitrage.md) |
| Research findings | [FUNDING_RATE_RESEARCH.md](FUNDING_RATE_RESEARCH.md), [docs/research/funding_research.md](docs/research/funding_research.md) |
| Venue mechanics | [docs/research/funding_market_mechanics.md](docs/research/funding_market_mechanics.md), [FUNDING_MECHANICS.md](FUNDING_MECHANICS.md) |
| Architecture | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Exchanges | [EXCHANGE_INTEGRATIONS.md](EXCHANGE_INTEGRATIONS.md) |
| Backtesting | [BACKTESTING_GUIDE.md](BACKTESTING_GUIDE.md) |
| Learning loop | [AI_LEARNING_SYSTEM.md](AI_LEARNING_SYSTEM.md) |
| Versioning & gates | [STRATEGY_VERSIONING.md](STRATEGY_VERSIONING.md) |
| Risk | [RISK_MANAGEMENT.md](RISK_MANAGEMENT.md) |
| Paper trading | [PAPER_TRADING_GUIDE.md](PAPER_TRADING_GUIDE.md) |
| GitHub Actions | [GITHUB_ACTIONS_GUIDE.md](GITHUB_ACTIONS_GUIDE.md) |
| Tests | [TEST_REPORT.md](TEST_REPORT.md) |
| Limitations | [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) |

## Repository layout

```
fundarb/            platform package (see ARCHITECTURE.md)
config/fundarb.json universe, costs, margin, scanner, paper, data settings
dashboard/          static dashboard (index.html, app.js, style.css)
research/           permanent research records, rules, baselines, versions
docs/               specification, strategy and research documents
results/            connectivity, scanner, backtests, validation, forecast, stress
reports/            markdown and CSV reports
data/               collected public market data (gzip CSV, specs, coverage)
state/paper/        paper-trading state
scripts/            state-branch persistence, rule extraction
.github/workflows/  manual controls (see GITHUB_ACTIONS_GUIDE.md)
tests/              deterministic tests and synthetic fixtures
```

## Relationship to the cross-exchange arbitrage project

`matnikxxx/crypto-arb` is a separate system and is not modified. This module
vendors its order-book walker (`fundarb/fill.py`) and follows its safety
rules; the two engines run independently.
