# Funding mechanics

Implementation: `fundarb/mechanics.py`; tests: `tests/test_mechanics.py`.
Per-venue facts: [docs/research/funding_market_mechanics.md](docs/research/funding_market_mechanics.md).

## Direction

`rate > 0` → longs pay shorts; `rate < 0` → shorts pay longs. Verified for
all eight venues. `payment(qty, price, rate)` returns the cash flow *to* the
holder: `−qty × price × rate` (qty signed, base units).

## Normalisation

`normalise(rate, interval_h)` returns `{hourly, 8h, daily, apr}` using the
contract's own interval. Example: 0.02% per 4h = 0.005%/h = 0.04% per 8h;
0.04% per 8h is the same hourly rate. Comparisons, ranking and forecasts use
hourly rates; displays show APR = hourly × 8760.

## Payments

* **Linear** (USDT/USDC margined): `−q × P_ref × rate`, paid in quote. `q` is
  base units = contracts × contract_size.
* **Inverse** (coin margined, e.g. OKX `BTC-USD-SWAP`): `−contracts × face /
  P_ref × rate`, paid in the base coin (`payment_usd` converts at P_ref).
* `P_ref` is the venue's mark price (oracle on Hyperliquid) at the
  settlement. Backtests use the bar close at the settlement hour; paper
  trading uses the live mark.
* Caps and floors are applied with `clamp` where published.

## Settlement timing

* `next_settlement(ts, interval)` aligns to the UTC grid (00/08/16 for 8h;
  every hour for 1h). When the venue publishes `nextFundingTime`, that wins.
* `settlements_between(start, end, interval, first)` enumerates events and
  handles interval changes by using the stored per-event interval.
* `qualifies(open, close, settle, buffer, receiving)`: receipts need the
  position open `buffer` seconds (60) before and after the settlement;
  payments are charged whenever the position might have been held. A
  position opened just before a settlement therefore does **not** earn it.

## Kinds of funding (never mixed)

| Kind | Meaning | Used for |
|---|---|---|
| settled | rate actually applied | backtest P&L, forecasts' inputs |
| current period / predicted | venue's live estimate | scanner, paper entries, recorded vs outcome |
| normalised | any rate converted by interval | comparison |
| estimated | platform forecast | entry decisions only, never booked as income |

## Break-even

`break_even_settlements(round_trip_cost_frac, hourly_edge, interval_h)` =
cost / (edge × interval). Strategy limits compare it in 8h-equivalent
settlements (× interval / 8).
