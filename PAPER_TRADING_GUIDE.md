# Paper trading guide

**PAPER ONLY.** `fundarb/paper.py` reads public market data and simulates
fills against live order books. It has no keys, no signing and no order
endpoints.

## Run

```bash
python -m fundarb paper --minutes 60 --interval 60 --family portfolio \
        --exchanges okx,hyperliquid,gate,bitget,kucoin
python -m fundarb paper --reset ...      # start from fresh capital
```

Before trading, the session collects ~45 days of settled funding for the
forecasters. Each tick (default 60 s):

1. Refresh snapshots and prices for the universe.
2. **Settle** due funding: at each scheduled settlement the engine fetches the
   venue's settled rate from its history endpoint and books
   `−q × P_ref × rate` per qualifying leg; if the settled print is not yet
   available after 5 attempts it books the live projection labelled
   `estimated_from_projection`.
3. Margin checks per venue account (liquidation and warnings).
4. Strategy exits, then entries; fills walk the live book (`fill.walk`), with
   taker fees and latency; the second leg matches the first leg's fill.
5. Save state atomically to `state/paper/state.json`.

SIGINT/SIGTERM (including a cancelled workflow) finish the tick and save.

## Outputs

`state/paper/state.json` (balances, positions, funding logs, history),
`reports/paper_report.md`, `reports/paper_trades.csv`; failures recorded via
the learning system. Each position stores the expected funding at entry, so
the report shows **expected vs realised** funding per leg and the forecast
error.

## Backtest vs paper

`reports/paper_report.md` compares realised paper metrics with the backtest
of the same family version over the same instruments.
