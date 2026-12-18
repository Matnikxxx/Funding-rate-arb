# Funding market mechanics — per-venue conventions

Verified against live public endpoints on 2026-12-18 (`results/connectivity.json`,
`python -m fundarb connectivity`) and against the adapters' parsers
(`fundarb/exchanges/*.py`, fixtures in `tests/test_exchanges.py`). Where a
field is not published, the table says how the platform derives it and
labels it.

## Common convention

Every supported venue uses the same sign convention: **rate > 0 → longs pay
shorts; rate < 0 → shorts pay longs** (FR-MECH-01). The cash flow to a
holder of signed base quantity `q` is

    payment = −sign(q) · |q| · P_ref · rate          (linear, quote currency)
    payment = −sign(q) · contracts · face / P_ref · rate   (inverse, base coin)

where `P_ref` is the venue's funding reference price at the settlement
(`fundarb/mechanics.py::payment`).

## Venue table

| Venue | Product used | Interval | Rate kind exposed live | Reference price | Cap / floor | Next settlement | History depth (public API) |
|---|---|---|---|---|---|---|---|
| Binance USDⓈ-M | `BTCUSDT` etc. | 8h (some symbols 4h; `fundingInfo.fundingIntervalHours`) | predicted (`premiumIndex.lastFundingRate` is the current-period estimate) | mark | `adjustedFundingRateCap/Floor` | exchange API | full (also `data.binance.vision` monthly archives) |
| Bybit linear | `BTCUSDT` | per symbol, `fundingInterval` **in minutes** (480 = 8h) | predicted | mark | `upperFundingRate/lowerFundingRate` | exchange API | 200 rows per page, full |
| OKX swap | `BTC-USDT-SWAP` (linear), `BTC-USD-SWAP` (inverse) | derived: `nextFundingTime − fundingTime` (8h observed) | current period (`fundingRate`); history prefers `realizedRate` | mark | `maxFundingRate/minFundingRate` (0.375% observed for BTC) | exchange API | **~3 months** (283 events in 365-day request) |
| Hyperliquid | `BTC` | **1h** | predicted (`funding` in `metaAndAssetCtxs`) | **oracle** price | 4%/h | reconstructed (top of next hour) | full funding; **candles: last 5000 only** |
| Gate.io USDT | `BTC_USDT` | `funding_interval` **in seconds** (28800) | current period (`funding_rate`; `funding_rate_indicative`) | mark | `funding_rate_limit` (0.3% for BTC). `funding_cap_ratio` is a ratio, not a cap | exchange API (`funding_next_apply`) | **180 days** (API rejects older `from`) |
| Bitget USDT-M | `BTCUSDT` | `fundInterval` in hours (8h observed) | predicted | mark | `maxFundRate` when published | reconstructed | **~90 days** (270 events) |
| KuCoin Futures | `XBTUSDTM` (XBT→BTC) | 8h (`fundingRateGranularity` ms) | current period | mark | `fundingRateCap/Floor` (0.3%) | exchange API (countdown `nextFundingRateTime` converted to a timestamp) | ~1 year; perp klines ~155 days |
| Kraken Futures | `PF_XBTUSD` | **1h** | current period; **absolute** `fundingRate` (USD per contract) → relative = `fundingRate / markPrice` | mark | not published | reconstructed (top of next hour) | full |

`reconstructed` next-settlement times are computed from the interval and
UTC alignment and carry `next_ts_source = "reconstructed"`.

## Rate kinds

The platform distinguishes (FR-MECH-05, `FundingSnapshot.rate_kind`):

* `last_settled` — the rate that was actually applied (history endpoints).
* `current_period` — the rate that will apply at the next settlement if
  nothing changes (OKX, Gate, KuCoin, Kraken). It still moves until settlement.
* `predicted` — an exchange estimate (Binance, Bybit, Bitget, Hyperliquid).
* normalised — any of the above converted to hourly / 8h / daily / APR by the
  contract's own interval (`mechanics.normalise`).
* estimated — the platform's forecast (`fundarb/forecast.py`), never treated
  as income.

No venue publishes a *history* of its projected rates, so backtests decide on
settled history only (conflict C-01, rule FR-BT-02).

## Settlement qualification

Exchanges snapshot positions at the settlement timestamp; exact windows are
not published consistently. The engine is conservative
(`mechanics.qualifies`, FR-MECH-04): a *receipt* is only credited if the
position was open at least `settlement_buffer_s` (60 s) before and after the
timestamp; a *payment* is charged whenever the position was possibly held
across it. Bars are indexed by close time, so a position opened at bar close
`t` never earns the settlement at `t`.

## Contract units

Quantities are matched in **base units** after each venue's lot rounding, not
in dollars (FR-PP-03). Multipliers verified live: OKX BTC 0.01 BTC/contract,
Gate BTC 0.0001, Bitget 0.0001 (lot), KuCoin XBTUSDTM 0.001, Kraken PF 1,
Hyperliquid 1 (size decimals define the lot).

## Accessibility from this environment (2026-12-18)

* Binance `fapi.binance.com` → HTTP 451 (restricted location). Historical data
  is taken from `data.binance.vision` (same exchange data, labelled
  `exchange_api`); the contract list falls back to static USDT-perp specs
  (`spec_source = reconstructed_static`).
* Bybit `api.bybit.com` → HTTP 403 (CloudFront country block). No data.
* GitHub-hosted runners run in the US, where both blocks are expected too.
