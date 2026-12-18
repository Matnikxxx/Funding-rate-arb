# Perpetual–perpetual funding arbitrage

Rules: FR-PP-01, FR-PP-02, FR-PP-03, FR-EN-03/04, FR-RK-01/02/04.
Implementation: `FundingStrategy.candidates` (perp_perp branch),
`FundingStrategy._diff_persistence`, `mechanics.leg_expected_funding`.

## Construction

For each asset and each pair of venues, the venue with the higher forecast
hourly rate is shorted and the other is longed, with **equal base quantity
after both venues' lot rounding** (equal dollars is not equal exposure).
Each leg sits in its own isolated margin account on its own venue.

## Cash flows, not percentage differences

Expected funding is computed per leg on its own schedule:

    E[funding] = Σ_settlements_on_A ( +q_A · P_A · r̂_A )  +  Σ_settlements_on_B ( −q_B · P_B · r̂_B )

so a 1h venue (Hyperliquid, Kraken) paired with an 8h venue accrues on
different timestamps; reference prices differ (Hyperliquid uses its oracle
price). The backtester credits each leg separately at each qualifying
settlement with the settled rate and the venue's price at that moment
(FR-BT-03), and the paper engine does the same with live data.

## Entry filters

* Net APR of the hourly differential after amortised round-trip costs (four
  taker fills across two venues) ≥ `entry_min_apr`.
* Break-even ≤ `max_breakeven_settlements`, counted in 8h-equivalent
  settlements of the receiving leg (a 1h venue needs 8 of its settlements to
  count as one). The original implementation counted raw settlements, which
  made 1h venues 8× stricter; recorded as a backtest bug and fixed.
* Persistence of the *differential* (share of recent settlements where the
  short leg's rate exceeded the long leg's) ≥ `min_persistence`.

## Specific risks

* Two counterparties; either venue can halt (outages simulated at
  `outage_prob_h`; exits deferred while a venue is down).
* Basis between venues (mark vs oracle, index composition) — tracked as
  basis P&L.
* Margin: one leg can be liquidated while the other remains open; the
  survivor is then directional and closed by the engine.
* Funding convergence: differentials tend to compress; persistence and
  forecast exits handle this.

## Observed (2025-12 → 2026-12, see research doc)

The largest differentials were BTC Hyperliquid vs KuCoin (gross up to
~17% APR at the extreme), but round trip ≈ 0.25–0.6% of notional and
differential persistence was often < 0.6, so no candidate met the v1.0
baseline.
