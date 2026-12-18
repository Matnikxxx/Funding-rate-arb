# Funding-rate research — summary

Full findings with tables: [docs/research/funding_research.md](docs/research/funding_research.md).
Venue conventions: [docs/research/funding_market_mechanics.md](docs/research/funding_market_mechanics.md).
Every number below was computed on real exchange data collected 2026-12-18
(Dec 2025 → Dec 2026, 7 venues × 5 assets) and is reproducible with the
platform's commands.

| Question (§4) | Finding |
|---|---|
| A. Spot–perp carry | Gross carry median ~4% APR, p99 ~11%; taker round trip 0.52–0.62% of notional. No baseline entry in a year. Unconstrained: net −0.72%, 3 liquidations. |
| B. Perp–perp differentials | Largest edges vs Hyperliquid (1h, oracle-referenced). Median differential ~2.4% APR, extreme ~17%. Unconstrained: funding +201 but fees + slippage −343, basis −87, net −2.6%. |
| C. Mean reversion | Z-bucket reversal model beat the base rate in 13/35 series out of sample: no reliable edge. Extremes coincide with price shocks. |
| D. Momentum | Persistent, not trending: lag-1 ACF median 0.61, mean same-sign run 4.4 settlements. |
| E. Portfolio | No opportunity above hurdle, so nothing to allocate; ranking and limits verified in tests and the exploratory run. |
| F. Adaptive | Same: adaptive hurdles only raise the bar in this regime. |
| Forecasting | EMA/ridge beat "last" by a median of 6% (next settlement) and 21% (next day) MAE. Selected entries over-estimated realised funding by 30–47% (selection bias). |
| Regime | 21% of settlements sit exactly at 0.01%/8h (10.95% APR), the formula's interest component. |

**Conclusion.** In the observed low-funding regime, taker-executed funding
arbitrage did not cover costs, and the platform's baselines correctly
abstained.

**Maker execution and shrinkage (added later).** A maker-taker execution model
and forecast shrinkage were added and tested (journal 2026-12-18T23:55Z,
lessons L-RES-3 … L-RES-5). Maker execution alone cut fees but lost more to
adverse selection in basis P&L. Shrinkage halved entries and turned the
hurdles-removed spot-perp run positive (+37); maker + shrinkage was positive
on both families in-sample (+43 / +120), with perp-perp carried by basis
noise. In the research loop the compound H-COMBO-1 (30-day hold, 6% hurdle,
maker, shrink) was the first change to trade out of sample (1–2 trades per
window) but failed the cost-stress, walk-forward and (adaptive) risk gates.
No strategy version was promoted.
