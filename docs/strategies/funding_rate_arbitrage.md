# Funding-rate arbitrage — strategy overview

Source specification: [ORIGINAL_SPECIFICATION.md](ORIGINAL_SPECIFICATION.md).
Extracted rules: [funding_rules.md](funding_rules.md) (`research/rules.json`).
Detailed legs: [spot_perpetual_arbitrage.md](spot_perpetual_arbitrage.md),
[perpetual_perpetual_arbitrage.md](perpetual_perpetual_arbitrage.md).

## Idea

Perpetual futures pay periodic funding between longs and shorts to tie the
perpetual price to the index. A hedged position that sits on the receiving
side collects that cash flow while (mostly) neutralising price exposure. The
edge is the *expected net cash flow*: settled funding received minus funding
paid, fees, spread, impact, latency, borrow, transfers and liquidation risk.

## One engine, six families

All families are one parametrised strategy (`fundarb/strategies.py::FundingStrategy`)
so that every comparison isolates a single change. Each family has an
immutable, hash-locked baseline in `research/baselines/<family>.json`.

| Family | mode | filter | Extra rules |
|---|---|---|---|
| `spot_perp` | spot_perp | none | FR-SP-01..03, FR-RK-03 |
| `perp_perp` | perp_perp | none | FR-PP-01..03 |
| `mean_reversion` | both | mean_reversion (z ≥ 2 to enter, exit at z < 0.5) | FR-MR-01/02 |
| `momentum` | both | momentum (≥ 6 same-sign settlements, non-adverse trend) | FR-MO-01/02 |
| `portfolio` | both | none, ranking + limits across all assets/venues | FR-PF-01/02 |
| `adaptive` | both | adaptive hurdle (volatility ratio, venue cost) | FR-AD-01/02 |

## Decision loop (every hour, causal)

1. For each contract, forecast the hourly funding rate from **settled**
   history only (default: trailing mean over `lookback_settlements`, also
   EMA / AR(1) / ridge — `fundarb/forecast.py`).
2. Build candidates: spot-perp per contract, perp-perp per pair of venues for
   the same asset.
3. Edge per hour → net APR after amortising the full round-trip cost over
   `horizon_h`; break-even in 8h-equivalent settlements; sign persistence;
   family filter; basis limit; re-entry cooldown.
4. Rank by `score = net_apr × persistence / (1 + 2 × annualised funding vol)`
   and allocate under portfolio limits (`fundarb/portfolio.py`).
5. Exit on forecast carry < `exit_apr` (after `min_hold_h`), `max_hold_h`,
   basis stop, liquidation, or family-specific exits.

## Baseline parameters (v1.0)

`entry_min_apr 0.12`, `horizon_h 168`, `min_hold_h 24`, `max_hold_h 2160`,
`max_breakeven_settlements 9` (8h-equivalent), `min_persistence 0.6`,
`entry_max_basis_bps 50`, `basis_stop_bps 150`, `reentry_cooldown_h 24`,
`leverage 3`, `max_positions 4`, `max_position_pct 0.3`, `max_asset_pct 0.5`,
`max_exchange_pct 0.6`, `allow_short_spot false`.

Optional parameters added later, neutral by default so v1.0 baselines are
unchanged: `execution` (`taker` | `maker_taker`, see BACKTESTING_GUIDE.md),
`forecast_shrink` (0 = off) and `shrink_prior_h` (2160).

## What the data says (see docs/research/funding_research.md)

On the 2025-12 → 2026-12 window collected from seven venues, median gross
funding carry was a few percent APR and round-trip taker costs were
~0.45–0.6% of notional, so the v1.0 baselines never found an entry. Results
of the research cycles that tested longer holding horizons and lower
hurdles are recorded in `research/experiment_registry.json` and summarised
in the research doc.
