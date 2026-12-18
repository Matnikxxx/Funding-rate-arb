# Original specification (immutable)

This file preserves the owner's master specification for the funding-rate
arbitrage platform, verbatim in substance and section numbering. At audit time
no other funding-rate strategy notes existed in this repository or in the
owner's other repositories (`arbbot`, `crypto-arb`), so this document is the
primary specification. Every rule in `research/rules.json` cites a section
(§) of this file. Do not edit it; record changes as new strategy versions.

---

## 1. Mission

Build a complete, professional-grade, AI-powered cryptocurrency Funding Rate
Arbitrage platform capable of researching, discovering, backtesting,
evaluating, improving and paper trading funding-rate arbitrage strategies.
The integrated system includes: deep funding-rate strategy research, exchange
integrations, live funding-rate monitoring, historical funding-rate
collection, opportunity detection, spot-perpetual arbitrage,
perpetual-perpetual arbitrage, funding-rate forecasting and analysis,
professional historical backtesting, AI research and self-improvement,
permanent mistake tracking, immutable strategy baselines, strategy version
management, walk-forward validation, paper trading, portfolio and risk
management, an interactive dashboard, GitHub Actions automation, automated
testing and complete documentation.

**ABSOLUTE RESTRICTION: PAPER TRADING ONLY. NO REAL ORDERS, NO REAL TRADING
AND NO WITHDRAWALS.**

## 2. Repository audit

Inspect the repository; identify existing exchange integrations, REST and
WebSocket connectors, market-data infrastructure, perpetual support, funding
functionality, backtesting, dashboard, paper trading, workflows, strategy
documentation and research records. Reuse compatible infrastructure from the
cross-exchange arbitrage project, but keep funding-rate arbitrage an
independent module; do not overwrite the existing system, break its
workflows, duplicate connectors unnecessarily, or merge the two engines.

## 3. Strategy documentation

Read every relevant Markdown file; treat it as the primary specification;
extract rules into a knowledge base with unique IDs; keep traceability
Original Markdown → Rule ID → Implementation → Experiment → Backtest →
Lesson; document conflicts instead of silently choosing. Maintain
`docs/strategies/funding_rate_arbitrage.md`, `spot_perpetual_arbitrage.md`,
`perpetual_perpetual_arbitrage.md`, `funding_rules.md`,
`docs/research/funding_research.md`, `funding_market_mechanics.md`.

## 4. Deep funding-rate arbitrage research

**A. Spot–perpetual.** Buy spot, short an equal amount of the perpetual and
receive funding when it is positive. Investigate the reverse when funding is
negative (short spot where borrowing is permitted and economic, long the
perp). Research sizing, delta neutrality, funding income, trading costs,
borrow cost and availability, margin, basis convergence/divergence,
collateral, liquidation risk and capital efficiency. Do not assume the legs
offset all risks.

**B. Perpetual–perpetual (major priority).** Compare funding for the same
asset across venues; short the high-funding venue and long the low one.
Net funding income = funding received − funding paid − other costs. Research
differentials, different settlement intervals, contract specs, mark prices,
basis, multipliers, position matching, execution timing, margin allocation,
counterparty risk, convergence and direction changes. Calculate actual
expected cash flows, not the difference of two displayed percentages.

**C. Mean reversion.** Test whether extreme funding reverts, using
distributions, rolling means, standard deviations, z-scores, persistence,
reversals, volatility regimes, OI, volume, sentiment, momentum and
liquidations; test whether extremes predict opportunity or just risk.

**D. Momentum.** Test whether funding trends persist long enough to hold a
hedge: streaks, acceleration, projected changes, positioning, OI,
volatility, cross-venue persistence. Do not assume rising funding keeps
rising.

**E. Multi-exchange portfolio.** Multiple assets, venues and opportunities;
capital allocation, correlation, concentration and exchange exposure,
hedging, diversification, dynamic allocation; rank by risk-adjusted expected
return.

**F. Adaptive.** Thresholds that adapt to volatility, liquidity, regime,
persistence, fees, holding period, venue reliability and size, tested
against fixed-threshold baselines.

## 5. Funding mechanics engine

Do not assume all venues share mechanics. Per contract collect: current,
previous, projected and historical rates; interval; next settlement;
settlement history; caps/floors; methodology; mark, index and oracle prices;
contract specs, multiplier, settlement currency, valuation method.

*Funding direction:* positive → longs pay shorts; negative → shorts pay
longs; verify per product. *Normalisation:* venues settle every 1, 2, 4, 8 h
or other schedules; compute comparable hourly, 8 h and daily rates.
Distinguish actual, historical settled, projected, normalised and estimated
funding; never treat projected funding as guaranteed. *Payment:* linear
payment = position notional × rate at the venue's reference price, signed by
direction; inverse contracts use their own calculation; record every
simulated payment. *Settlement timing:* pay only qualifying positions;
account for timestamps, precision, windows, open/close boundaries, delays and
schedule changes; a position opened just before settlement does not
necessarily receive the payment.

## 6. Exchange integrations

Reuse connectors where possible. Investigate Binance, Bybit, OKX, KuCoin,
Gate.io, Bitget, Kraken, Hyperliquid and others with usable public APIs. For
each: REST, WebSocket, contract discovery, funding (current, history,
projected), schedules, mark/index, order books, best bid/ask, fees, specs,
margin info, OI and volume. Monitor latency, stability, freshness, missing
updates, rate limits, downtime and spec changes. Never fabricate
connectivity results.

## 7. Funding opportunity detection

For each asset compute exchange, contract, rate, direction, interval, next
settlement, historical average, projected and normalised rate, spread, fees,
liquidity, OI, basis, estimated income, expected holding, total costs, net
expected return. Classify as: 1 spot-perp, 2 perp-perp differential,
3 negative funding, 4 mean-reversion candidate, 5 momentum candidate,
6 insufficiently profitable, 7 insufficient liquidity, 8 excessive basis
risk, 9 excessive liquidation risk, 10 stale/unreliable data. Full
round-trip economics (fees both ways, maker/taker, slippage, spread, funding
in and out, borrow, margin, rebalancing); break-even holding period and
number of settlements; rank by net return, risk, capital and feasibility,
never by advertised APR.

## 8. Forecasting

Inputs: past rates, averages, volatility, momentum, premium, basis, OI,
volume, price volatility, liquidations, momentum, venue data. Compare simple
averages, EMA, rolling regressions, statistical and (if justified) ML models.
Forecast next rate, direction, amount, uncertainty and reversal probability,
out of sample, against simple baselines. A forecast is never a confirmed
payment. If forecasting does not help, document it.

## 9. Historical data

Collect funding history, settled payments, mark, index, perp and spot
prices, books where available, fees, specs, interval changes, OI, volume and
volatility. UTC timestamps; source and quality metadata; distinguish actual,
reconstructed, simulated and synthetic data; never present synthetic data as
genuine; identify gaps; never fill missing values with fabricated data.

## 10. Backtesting

Event-driven; simulate actual historical funding events; multiple venues
and assets; all strategy families; schedules and changes; reversals;
contract-specific maths; fees, slippage, spreads, partial and missed fills,
latency, sizing, capital, margin, borrow, basis, liquidations, outages.
*Critical rules:* no future funding in decisions; projected funding not
known with certainty; use historical projected rates only if reliable
records exist, otherwise only information available at the time; pay
funding only at qualifying settlements; model legs separately; respect
contract units and settlement currencies; equal dollar notional is not
matched exposure. *Metrics:* funding received/paid/net, fees, slippage,
borrow, net profit, ROI, annualised return, win rate, profit factor, max
drawdown, Sharpe, Sortino, average hold, capital utilisation, average
funding per settlement, forecast accuracy, basis P&L, residual exposure,
liquidations, margin utilisation, exchange exposure, return on allocated
capital. Separate funding from price P&L; trade-by-trade reports.

## 11. Liquidation and margin risk

Model each venue's margin account independently: initial and maintenance
margin, liquidation thresholds, leverage, isolated/cross, haircuts, funding
deductions, mark moves, liquidation fees, risk tiers. Simulate one leg
approaching liquidation while the other stays open; gaps, basis divergence,
funding reversals, collateral depreciation, outages, inability to close a
leg, partial liquidation and margin increases. A profitable differential
does not make a position safe.

## 12. AI self-learning

After every backtest and paper session analyse winners, losers, reversals,
forecast errors, excess fees, basis divergence, sizing, liquidation risk,
settlement assumptions, venue failures, data quality, rule violations and
backtest bugs. Record each failure with ID, date, strategy version,
experiment ID, description, root cause, evidence, severity, corrective
action and validation status. Cycle: read research, read mistakes, find
weaknesses, hypothesise, design a controlled experiment, backtest, compare
with baseline, test out of sample, record, keep or reject. Do not repeat
mistakes without a documented reason. Permanent files:
`research/experiment_registry.json`, `failure_database.json`,
`lessons_learned.md`, `strategy_versions.json`, `backtest_history.json`,
`research_journal.md`, read before proposing experiments.

## 13. Immutable baseline and versioning

Baseline from the original documentation; never overwrite original rules.
States: baseline, experimental, candidate, validated, retired. Each change
records previous and new version, rule changes, reason, experiment ID,
backtest and OOS results and approval status. Promotion needs: correctness
tests, cost validation, data-quality validation, OOS, walk-forward, risk
evaluation, parameter sensitivity, comparison against the baseline. Never
promote on higher historical return alone; keep failed experiments.

## 14. Walk-forward and OOS validation

Training, validation and OOS data; rolling walk-forward; test across
positive, negative, low and extreme funding regimes, high and low
volatility, reversals, basis divergence, outages, settlement intervals and
assets; check for overfitting.

## 15. Paper trading

Simulate spot balances, perp positions, long/short exposure, matched hedges,
margin, collateral, funding payments and deductions, fees, slippage,
adjustments, rebalancing, basis P&L, liquidation risk, venue failures and
closing costs; simulate actual settlement events; compare expected and
realised funding and backtest vs paper. No live order placement.

## 16. Portfolio management

Compare and rank opportunities across assets and venues; allocate simulated
capital; monitor correlation, exchange concentration, collateral, funding
changes and margin; rebalance; optimise risk-adjusted net return; configurable
limits.

## 17. Dashboard

Pages: Overview, Funding Scanner, Strategy Research, Backtesting, AI
Learning Centre, Paper Trading, Portfolio, Reports, with the fields listed
for each in the master prompt.

## 18. GitHub Actions

Run on Actions, no paid VPS. Manual `workflow_dispatch` controls: start/stop
scanner, backtest, research cycle, forecast analysis, connectivity tests,
start/stop paper trading, reports. Configurable scan duration and frequency;
minimise minutes; persist records and paper state between runs; handle
concurrency, cancellation and interruption; no exposed keys; no paid services
without asking.

## 19. Testing

Tests for direction, payments, schedules, normalisation, linear and inverse,
multipliers, matching, net funding, fees, borrow, basis, margin,
liquidation, backtests, forecasts, learning, versioning, paper trading,
dashboard and Actions; deterministic mocks; separate mocked from real
connectivity tests; run the suite and fix failures.

## 20–23. Documentation, order, acceptance, directive

Root documentation set (README, ARCHITECTURE, FUNDING_RATE_RESEARCH,
FUNDING_MECHANICS, EXCHANGE_INTEGRATIONS, BACKTESTING_GUIDE,
AI_LEARNING_SYSTEM, STRATEGY_VERSIONING, RISK_MANAGEMENT,
PAPER_TRADING_GUIDE, GITHUB_ACTIONS_GUIDE, TEST_REPORT, KNOWN_LIMITATIONS);
implement every stage without stopping; acceptance requires verified
execution, not existing files; a 16-section completion report; no real
trading functionality anywhere.
