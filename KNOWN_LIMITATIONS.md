# Known limitations

## Data

* **Binance and Bybit are geo-blocked** from the build environment (HTTP 451 /
  403) and are expected to be blocked on US-based GitHub runners. Binance
  history comes from `data.binance.vision` archives (monthly files, so the
  latest partial month is missing); its live snapshots, books and contract
  specs are unavailable, and specs fall back to static defaults labelled
  `reconstructed_static`. Bybit has no data.
* **History depth differs by venue**: OKX funding ~3 months, Bitget ~3
  months, Gate 180 days, Hyperliquid candles the last 5000 hours (~208 days),
  KuCoin perp klines ~155 days. Backtests use the union and only trade an
  instrument while it has data; multi-venue comparisons are effectively
  limited to the most recent ~3–6 months for some pairs.
* **No historical projected/predicted rates** exist on any public API; backtests
  decide on settled history only (conflict C-01).
* **No historical order books**: spreads and impact are modelled from
  configured half-spreads and hourly volume, not replayed books.
* **Borrow rates and availability** for short spot are configured
  assumptions (UNVERIFIED); reverse carry is disabled by default.
* Fee tiers are default retail taker/maker rates per venue, not account-specific;
  historical fee changes are not modelled.
* Open interest and liquidation history are only captured live (scanner and
  paper), not historically; they are not used by the backtest forecasters.

## Modelling

* Settlement qualification uses a conservative 60 s buffer rather than each
  venue's exact (unpublished) snapshot rule.
* Mark prices in backtests are hourly bar closes (mark klines where the venue
  provides them, last-trade otherwise; Hyperliquid funding uses its oracle in
  reality but its candle close in backtests).
* Liquidation is checked on hourly highs/lows; intra-hour liquidation
  cascades, auto-deleveraging and insurance-fund events are not modelled.
* Exchange counterparty default and withdrawal freezes are not modelled.
* Transfers between venues are a delay plus a fee; failed transfers are not.
* Maker execution (`maker_taker`) is a bar/quote trade-through model, not a
  queue simulation: there is no historical order-book or trade data, so
  queue position is a flat `fill_prob`. On hourly bars a 1 bp trade-through
  happens in most hours, so fill rates come out high (87–100% in the real-data
  runs); the hedge is priced at the fill bar's close, so adverse selection
  shows up as basis P&L and is likely overstated in size by the up-to-1 h
  hedge delay. Baselines stay taker.
* Paper maker orders live in memory and are cancelled at session end.

## Research results

* In the collected window (Dec 2025 – Dec 2026) the baselines take **no
  trades**: gross funding carry was too low relative to taker round-trip
  costs. This is a finding, not a defect; it also means the promotion gates
  could not be exercised on real data with positive results. Gate logic is
  verified in tests with synthetic data.
* Forecasting skill is evaluated on settled history only and on the venues
  with data.

## Operations

* WebSocket streams are implemented for Binance, Bybit, OKX and Hyperliquid;
  Gate, Bitget, KuCoin and Kraken are polled over REST.
* GitHub Actions jobs are bounded (≤ 6 h); "start scanner / paper" means a
  bounded run, continued by starting another run (state persists).
* The GitHub Actions workflows were validated statically (YAML structure,
  inputs, permissions, concurrency, no secrets) and their commands were run
  locally; they were **not executed on GitHub** from the build environment.
* The dashboard is static and reads `data.json`; it does not update live.
