# Risk management

## Margin model (fundarb/margin.py)

* Each venue's account is independent. Default **isolated** margin at 3×
  leverage per perp leg; `margin.mode = cross` counts the venue's spot
  collateral after a haircut (10%).
* Maintenance margin rate from configured tiers by notional (alt-coins × 2),
  or the venue's published base MMR.
* Isolated liquidation price: `P = (q·e − M) / (q·(1 − m·sign q))`.
* Checked every hour at the bar's adverse extreme (high for shorts, low for
  longs). On liquidation the leg closes at the liquidation price, pays the
  liquidation fee (0.5%), loses at most its margin, and the surviving leg is
  closed (now directional).
* Top-ups: when margin ratio < 2.0 the engine schedules a transfer to bring
  it to 4.0; it arrives after `transfer_h` (1h) and costs `transfer_fee`.

## Stress (`python -m fundarb stress` → results/liquidation_stress.json)

Scenarios (`margin.default_scenarios`): gap up 20% / 35%, gap down 20%,
perp-vs-spot basis divergence (+13% vs +10%), a +15% wick on one venue only,
maintenance margin × 3 with +15%, collateral depreciation 10% with +15%.
Funding reversals, outages and inability to close a leg are exercised in the
backtest engine and its tests (`tests/test_backtest.py`). Reported per
scenario: which legs liquidate, losses, surviving exposure.

## Portfolio limits (config/fundarb.json, strategy params)

`max_positions 4`, `max_position_pct 0.3`, `max_asset_pct 0.5`,
`max_exchange_pct 0.6`, scanner `max_liq_move 0.15` (opportunities whose
liquidation is within 15% are classified *excessive liquidation risk*).

## Strategy-level guards

Basis entry limit 50 bps / stop 150 bps; minimum hold vs churn; re-entry
cooldown 24h; persistence ≥ 0.6; break-even ≤ 9 eight-hour settlements;
exits deferred, not assumed, during outages; partial/missed fills unwind the
first leg rather than leave naked exposure. Residual directional exposure is
measured every hour and reported.

## Not modelled

Auto-deleveraging, insurance-fund events, venue insolvency (counterparty
loss), withdrawal suspensions, cross-venue transfer failures beyond delay.
See KNOWN_LIMITATIONS.md.
