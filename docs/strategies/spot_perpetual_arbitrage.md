# Spot–perpetual funding arbitrage

Rules: FR-SP-01, FR-SP-02, FR-SP-03, FR-RK-03, FR-EN-01..04, FR-EX-01..04.
Implementation: `FundingStrategy.candidates` (spot_perp branch),
`backtest/engine.py::Engine.open_position`, `paper.py::PaperEngine.open`.

## Positive funding (default)

* Buy spot and short the perpetual **on the same venue**, with equal base
  quantity after lot rounding (the second leg matches the first leg's actual
  fill, so partial fills never leave unmatched exposure).
* Receives `|q| · P_mark · rate` at each qualifying settlement while
  rate > 0; pays when it turns negative.
* Spot is fully funded (1× cash); the short perp posts margin at the
  configured leverage (default 3×) in an isolated account. Capital need =
  spot notional + perp margin (`portfolio.capital_need`).

## Negative funding (reverse carry)

Short spot via margin borrowing and long the perp. Gated by
`allow_short_spot` (default **off**) and `borrow.available[asset]`; the hourly
borrow APR is subtracted from the edge and charged per hour in backtests.
Borrow rates and availability are configured assumptions (UNVERIFIED — public
history does not exist; conflict C-02).

## Risks that are *not* hedged away

* **Basis**: the perp/spot spread moves; tracked as basis P&L per leg. Entry
  blocked if |basis| > `entry_max_basis_bps` (50); forced exit if it exceeds
  `basis_stop_bps` (150).
* **Liquidation of the short perp** in a rally: spot gains do not top up the
  isolated perp margin. Checked at the intra-bar high; top-ups arrive after a
  transfer delay (1h) and cost a fee (FR-RK-02/04).
* **Funding reversal**: carry can flip; exits on forecast carry < exit_apr.
* **Costs**: spot taker fees (≈0.1%) dominate; round trip ≈ 0.5–0.6% of
  notional with spread and impact, which requires ≥ ~26% APR on a 7-day hold
  or ≥ ~6% APR on a 30-day hold just to break even.

## Capital efficiency

Per $10k of hedge: $10k spot + $3.3k perp margin at 3× = $13.3k capital.
Gross 10% APR funding → ~7.5% on capital before costs.
