# Funding-rate research — findings on real data

Data: public exchange history collected 2026-12-18 (`python -m fundarb collect --days 365`),
seven venues (Binance via data.binance.vision, OKX, Hyperliquid, Gate.io, Bitget,
KuCoin, Kraken), five assets (BTC, ETH, SOL, XRP, DOGE), Dec 2025 → Dec 2026.
All figures are reproducible with the commands named in each section; nothing
here uses synthetic data. Coverage: `data/coverage.json`, `reports/data_coverage.csv`.

## 1. Regime: low, baseline-pinned funding

Funding expressed as APR of the settled rate (`hourly × 8760`):

| Series | n | iv h | mean APR % | median APR % | p99 APR % | min APR % | % positive | best fc | skill vs last | dir acc | reversal model beats base rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| binance:BTC | 1041 | 8 | 3.51 | 4.05 | 10.95 | -16.62 | 77 | ema | 0.11 | 0.84 | False |
| binance:DOGE | 1041 | 8 | 3.17 | 4.01 | 10.95 | -28.51 | 69 | ridge | 0.05 | 0.73 | False |
| binance:ETH | 1041 | 8 | 2.28 | 3.17 | 10.95 | -40.00 | 72 | ridge | 0.11 | 0.80 | True |
| binance:SOL | 1041 | 8 | -0.09 | 1.56 | 10.95 | -75.79 | 57 | ar1 | 0.07 | 0.72 | False |
| binance:XRP | 1041 | 8 | 0.63 | 1.23 | 10.95 | -48.43 | 56 | ridge | 0.07 | 0.69 | False |
| bitget:BTC | 271 | 8 | 4.75 | 5.15 | 10.95 | -12.81 | 83 | ema | 0.18 | 0.81 | False |
| bitget:DOGE | 270 | 8 | 4.75 | 5.20 | 10.95 | -22.89 | 79 | ema | 0.15 | 0.76 | False |
| bitget:ETH | 271 | 8 | 4.30 | 5.04 | 10.95 | -17.08 | 79 | ridge | 0.11 | 0.84 | False |
| bitget:SOL | 271 | 8 | 2.48 | 2.85 | 10.95 | -24.64 | 66 | ridge | 0.03 | 0.74 | True |
| bitget:XRP | 271 | 8 | 4.88 | 5.80 | 10.95 | -19.71 | 78 | ridge | 0.03 | 0.77 | False |
| gate:BTC | 537 | 8 | 4.25 | 4.18 | 10.95 | -7.72 | 85 | ema | 0.14 | 0.85 | False |
| gate:DOGE | 537 | 8 | 3.58 | 3.50 | 10.95 | -16.64 | 75 | ridge | 0.04 | 0.77 | False |
| gate:ETH | 537 | 8 | 2.83 | 2.96 | 10.95 | -17.97 | 75 | ridge | 0.12 | 0.80 | True |
| gate:SOL | 537 | 8 | 1.39 | 1.42 | 10.95 | -23.32 | 58 | ridge | 0.07 | 0.68 | True |
| gate:XRP | 537 | 8 | 3.99 | 3.83 | 10.95 | -10.18 | 76 | ridge | 0.00 | 0.82 | True |
| hyperliquid:BTC | 8766 | 1 | 5.74 | 10.28 | 10.95 | -60.78 | 80 | last | 0.00 | 0.91 | True |
| hyperliquid:DOGE | 8766 | 1 | 5.29 | 10.12 | 26.60 | -66.71 | 75 | last | 0.00 | 0.92 | True |
| hyperliquid:ETH | 8761 | 1 | 5.89 | 10.95 | 10.95 | -67.20 | 82 | last | 0.00 | 0.90 | True |
| hyperliquid:SOL | 8766 | 1 | 1.22 | 5.81 | 10.95 | -121.29 | 66 | last | 0.00 | 0.88 | True |
| hyperliquid:XRP | 8766 | 1 | 2.33 | 5.84 | 12.67 | -93.76 | 65 | last | 0.00 | 0.89 | True |
| kraken:BTC | 8756 | 1 | 3.59 | 3.01 | 25.57 | -64.82 | 67 | ridge | 0.02 | 0.87 | False |
| kraken:DOGE | 8757 | 1 | 1.83 | 1.71 | 37.46 | -240.53 | 56 | ridge | 0.06 | 0.78 | False |
| kraken:ETH | 8756 | 1 | 3.55 | 3.42 | 26.52 | -53.79 | 67 | ridge | 0.03 | 0.86 | True |
| kraken:SOL | 8757 | 1 | 0.25 | 0.33 | 49.06 | -181.43 | 51 | ridge | 0.05 | 0.78 | False |
| kraken:XRP | 8757 | 1 | 0.74 | 0.00 | 37.57 | -122.11 | 50 | ridge | 0.06 | 0.79 | False |
| kucoin:BTC | 1096 | 8 | 1.52 | 2.41 | 13.26 | -36.68 | 64 | ridge | 0.06 | 0.80 | False |
| kucoin:DOGE | 1096 | 8 | 2.75 | 3.94 | 20.95 | -50.15 | 66 | ridge | 0.09 | 0.74 | False |
| kucoin:ETH | 1096 | 8 | 1.56 | 2.41 | 12.29 | -41.83 | 65 | ridge | 0.13 | 0.79 | False |
| kucoin:SOL | 1096 | 8 | -0.86 | 0.33 | 12.27 | -64.93 | 52 | ema | 0.09 | 0.72 | True |
| kucoin:XRP | 1096 | 8 | 3.67 | 4.82 | 21.25 | -39.97 | 69 | ar1 | 0.06 | 0.77 | False |
| okx:BTC | 284 | 8 | 4.49 | 4.76 | 10.95 | -11.74 | 81 | ema | 0.19 | 0.79 | False |
| okx:DOGE | 283 | 8 | 4.87 | 5.35 | 10.95 | -13.03 | 79 | ema | 0.10 | 0.74 | True |
| okx:ETH | 283 | 8 | 2.57 | 2.51 | 10.95 | -20.97 | 74 | ridge | 0.16 | 0.75 | False |
| okx:SOL | 283 | 8 | 2.99 | 4.12 | 10.95 | -27.79 | 70 | ridge | 0.09 | 0.69 | False |
| okx:XRP | 284 | 8 | 3.77 | 4.06 | 10.95 | -16.97 | 74 | ridge | 0.04 | 0.74 | False |

Across all 35 series: mean 2.9% APR, median 4.3%, p90 10.95%, p99 29.7%,
66% of settlements positive. **21% of all settlements sit exactly at
0.01% per 8h (10.95% APR)** — the interest-rate component that most venues'
funding formula clamps toward when the premium is small — and that value is
also the p99 for most 8h venues. Funding above that level was rare and short.
Negative extremes are deeper than positive ones (SOL, DOGE, XRP on Kraken and
Hyperliquid down to −100…−240% APR for single hours).

## 2. Spot–perpetual carry (§4A)

Candidate funnel over the year, 7-day horizon (every candidate the strategy
evaluated, sampled daily): gross carry median ~4% APR, p99 ~11%; round-trip cost
(spot + perp taker both ways, spread, impact) 0.52–0.62% of notional → needs
≈27–32% APR on a 7-day hold, ≈6.5% on a 30-day hold. **No candidate met the
baseline; none met a 30-day / 6% variant (H-NOTRADE-2) either.**

Exploratory run with every hurdle removed (`--params
'{"entry_min_apr":0,"horizon_h":720,"max_breakeven_settlements":200,"min_persistence":0.5,"min_hold_h":168}'`,
`results/backtests/20261218T182758Z-spot_perp.json`, not a strategy version):
18 trades, funding +140.79, fees −110.44, slippage −42.41, basis −24.83,
**net −71.95** (−0.72%), 3 short-perp liquidations at 3× in rallies,
accounting residual 0. Realised funding was 71% of the funding forecast at entry.

## 3. Perpetual–perpetual differentials (§4B)

Widest persistent differentials involved Hyperliquid (1h, oracle-referenced,
often at its 0.00125%/h baseline) against KuCoin/Kraken. Gross differential
up to ~17% APR at the extreme, median ~2.4%; four taker fills cost 0.25–0.6%.
Differential persistence was ≥ 0.6 in only 58% of candidate-hours.

Exploratory unconstrained run (`results/backtests/20261218T182746Z-perp_perp.json`):
42 trades, funding received 504.96 / paid 303.54 (net +201.42), fees −156.71,
slippage −186.63, basis −87.16, **net −261.30** (−2.6%), 6 leg liquidations,
max residual exposure 119 USD, realised/expected funding 0.53. Differentials
compressed after entry (selection on a high trailing mean).

## 4. Mean reversion (§4C)

Z-score buckets of the latest settled rate vs a 90-settlement window
(`results/forecast.json → reversal`): a bucketed reversal-probability model
beat the base-rate Brier score in **13 of 35** series out of sample. Extreme
funding did not give a reliable, tradeable reversal signal; extremes mostly
coincided with sharp price moves (where hedges are most fragile). The
mean-reversion family's baseline took no trades.

## 5. Momentum / persistence (§4D)

Funding is persistent but not trending: lag-1 autocorrelation of settled
rates median 0.61 (0.38–0.90), mean same-sign run 4.4 settlements. Persistence
makes *recent average* a decent forecast, not a rising trend; the momentum
family's baseline took no trades.

## 6. Forecasting (§8)

Walk-forward, one-step and one-day-ahead, vs the "last settled" baseline
(`python -m fundarb forecast`):

* Next settlement: best model beats "last" by a median **6%** MAE
  (EMA / ridge on 8h venues; on Hyperliquid "last" is best — its rate sits on
  the baseline most hours). Direction accuracy 0.68–0.92.
* Next day: median **21%** MAE improvement (EMA/ridge).
* Forecasts at *selected* entries over-estimated realised funding by 30–47%
  (selection bias): ranking on a forecast picks its positive errors. A
  shrinkage toward the long-run mean is the obvious next hypothesis.
* Machine learning beyond ridge was not justified by these gains.
* The `shrunk` forecaster (50/50 window mean and 10×-window mean) was worse
  than "last" for the next settlement (median skill −6.5%) and behind EMA for
  the next day (+15% vs +21%; best in 9/35 series). Shrinkage inside the
  strategy (`forecast_shrink`) helps by countering the selection bias, not by
  better point accuracy (see §8b).

## 7. Portfolio and adaptive (§4E, §4F)

With no single opportunity above its hurdle, the portfolio and adaptive
baselines also never allocated. Their unconstrained exploratory runs reproduce
§3 (the portfolio picks perp-perp pairs first).

## 8. Research loop outcome

Two cycles per family on corrected data (EXP-0012 … EXP-0029): weakness
`no_trades` for all six families → H-NOTRADE-1 (hurdle × 0.6) and
H-NOTRADE-2 (30-day hold, 6%) both **rejected** for every family (no trade or
no improvement on the validation window). An earlier run on gapped KuCoin data
(EXP-0001 … EXP-0011) is superseded; see failure F-0027.

## 8b. Maker execution and forecast shrinkage

Same hurdles-removed exploratory parameters as §2/§3 (in-sample, not
strategy versions; `results/backtests/20261218T2242*–2256*`):

| Variant | spot_perp net (trades) | perp_perp net (trades) |
|---|---|---|
| taker | −71.95 (18) | −156.31 (42) |
| maker_taker | −119.93 (24) | −381.42 (44) |
| shrink 0.5 | +37.43 (10) | −137.87 (21) |
| maker_taker + shrink 0.5 | +42.78 (13) | +119.85 (24) |

(The taker perp_perp number replaces −261.30, which was computed on the
pre-fix KuCoin data.) Maker fill rate 87–100%, average wait 1.1–1.2 h.
Maker alone lowered fees but basis P&L fell from +5 to −318 on perp_perp:
the resting leg fills after the price moves through it, and the taker hedge
pays for that move (adverse selection, probably overstated by hourly bars).
Shrinkage reduced realised-vs-expected over-estimation only slightly
(spot 0.71 → 0.79) but skipped half the entries. The positive maker+shrink
perp_perp result depends on +89.52 of basis P&L and is not evidence of edge.

Research loop (EXP-0030 … EXP-0101): H-EXEC-1 and H-FC-2 tied 0 vs 0 trades
on the validation window. The compound H-COMBO-1 traded out of sample
(validation: perp_perp/portfolio +14.16 on 1 trade, momentum +1.35 on 1,
adaptive +48.37 on 2) and failed gates 2 (costs ×1.5), 4/5 (out-of-sample,
walk-forward 25–50% folds positive), 8 (vs baseline), adaptive also 6 (leg
liquidations in stress). Rejected.

## 9. Conclusions and next hypotheses

1. In this regime, a taker-only funding carry does not cover costs; abstaining
   was correct. The cost side decides: maker execution (≈0–2 bps vs 5–10 bps)
   would change the arithmetic. Now modelled (§8b): fee savings are real but
   adverse selection on the resting leg ate them in this data; a finer
   (minute-bar or trade) fill model is needed to size that effect.
2. Forecast shrinkage before ranking (§8b) halves entries and removes the
   worst selection-bias trades; it is a filter, not a better forecast.
3. Liquidation risk at 3× over multi-week holds is material even for hedged
   positions (9 leg liquidations across the two exploratory runs).
