# Paper trading report (SIMULATED - no real orders)

```
{
 "paper_only": true,
 "capital": 10000,
 "equity": 9996.142670711763,
 "net_pnl": -3.8573292882374517,
 "cash": 5993.599363704757,
 "open_positions": 2,
 "closed_positions": 0,
 "funding_received": 0.07492646980157722,
 "funding_paid": 0.0015691677090110565,
 "settlements": 3,
 "estimated_settlements": 0,
 "expected_vs_realised": {
  "n": 3,
  "expected": 0.05213512955047775,
  "realised": 0.07335730209256616
 },
 "liquidations": 0,
 "warnings": 0,
 "sessions": 1
}
```
## Paper vs backtest

```
{
 "version": "perp_perp-v1.0-baseline+custom",
 "backtest": "20261218T182746Z-perp_perp",
 "synthetic_backtest": false,
 "paper_days": 0.027377141203703704,
 "backtest_days": 365.17,
 "rows": [
  {
   "metric": "net_pnl",
   "paper_per_day": -140.895985433118,
   "backtest_per_day": -0.7155501343304645
  },
  {
   "metric": "funding_received",
   "paper_per_day": 2.736825925105753,
   "backtest_per_day": 1.3828113711552974
  },
  {
   "metric": "funding_paid",
   "paper_per_day": 0.05731671168057432,
   "backtest_per_day": 0.8312229375336657
  },
  {
   "metric": "settlements",
   "paper_per_day": 109.58046998691545,
   "backtest_per_day": 85.73814935509489
  }
 ],
 "note": "Rates are per day of observed time; short paper sessions are not statistically comparable."
}
```


## Funding events

| Time (ms) | Position | Exchange | Rate | Source | Payment | Expected |
|---|---|---|---|---|---|---|
| 1797620400000 | PP1-1797618562313 | hyperliquid | 0.000013 | exchange_settled | 0.0375 | 0.0374744883604384 |
| 1797620400000 | PP1-1797618562313 | kraken | 0.000001 | exchange_settled | -0.0016 | -0.022791340251099468 |
| 1797620400000 | PP2-1797618562313 | hyperliquid | 0.000013 | exchange_settled | 0.0375 | 0.037451981441138815 |
