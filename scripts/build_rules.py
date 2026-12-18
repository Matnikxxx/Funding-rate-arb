"""Writes research/rules.json and docs/strategies/funding_rules.md from the single table below.
Source references (§) point at docs/strategies/ORIGINAL_SPECIFICATION.md (the user's master specification)."""
import json
import os

R = [
 # id, rule, source, implementation, tests
 ("FR-MECH-01", "Sign convention: rate > 0 longs pay shorts; rate < 0 shorts pay longs. Verified per venue (all supported venues use it).", "§5 Funding direction", ["fundarb/mechanics.py::payment"], ["tests/test_mechanics.py::test_direction_positive_rate_longs_pay_shorts"]),
 ("FR-MECH-02", "Normalise rates to hourly / 8h / daily / APR equivalents by each contract's own interval before comparing.", "§5 Funding normalisation", ["fundarb/mechanics.py::normalise"], ["tests/test_mechanics.py::test_interval_normalisation_4h_vs_8h"]),
 ("FR-MECH-03", "Linear payment = qty(base) x reference price x rate; inverse payment = contracts x face / price x rate in coin.", "§5 Funding payment calculation", ["fundarb/mechanics.py::payment"], ["tests/test_mechanics.py::test_inverse_contract_pays_in_coin"]),
 ("FR-MECH-04", "Pay funding only to positions that qualify at the settlement timestamp; receipts need the position to clearly span settlement (buffer), payments are assumed whenever the position might have been open.", "§5 Settlement timing", ["fundarb/mechanics.py::qualifies", "fundarb/backtest/engine.py::Engine.settle"], ["tests/test_mechanics.py::test_qualification_is_conservative_near_boundaries"]),
 ("FR-MECH-05", "Distinguish settled, projected (predicted / current-period), normalised and estimated funding; projected funding is never income.", "§5 Funding normalisation", ["fundarb/models.py::FundingSnapshot", "fundarb/paper.py::PaperEngine.settle_due"], ["tests/test_paper.py::test_paper_opens_hedged_position_and_settles_real_rate"]),
 ("FR-MECH-06", "Use the venue's funding reference price (mark, or oracle on Hyperliquid) for funding notional.", "§5 Funding payment calculation", ["fundarb/scanner.py::expected_leg", "fundarb/exchanges/hyperliquid.py"], ["tests/test_exchanges.py::test_hyperliquid_hourly_oracle_based"]),
 ("FR-MECH-07", "Respect funding caps/floors where published.", "§5 (caps and floors)", ["fundarb/mechanics.py::clamp", "fundarb/models.py::ContractSpec"], ["tests/test_mechanics.py::test_clamp_cap_floor"]),
 ("FR-SP-01", "Spot-perp positive funding: buy spot, short an equal BASE quantity of the perpetual; receive funding while it stays positive.", "§4A", ["fundarb/strategies.py::FundingStrategy.candidates"], ["tests/test_backtest.py::test_funding_only_at_settlement_events_and_per_leg"]),
 ("FR-SP-02", "Spot-perp negative funding: short spot only where borrowing is available, charge borrow cost; disabled by default.", "§4A", ["fundarb/strategies.py::DEFAULTS", "fundarb/costs.py::borrow_cost"], ["tests/test_backtest.py::test_spot_short_negative_funding_pays_borrow"]),
 ("FR-SP-03", "Do not assume the two legs offset all risk: track basis P&L separately and stop on basis divergence.", "§4A", ["fundarb/positions.py::Leg.basis_pnl", "fundarb/strategies.py::FundingStrategy.exit_reason"], ["tests/test_backtest.py::test_accounting_identity_and_costs"]),
 ("FR-PP-01", "Perp-perp: short the venue whose expected funding for a short is larger, long the other, matched in base units.", "§4B", ["fundarb/strategies.py::FundingStrategy.candidates", "fundarb/scanner.py::evaluate_perp_perp"], ["tests/test_backtest.py::test_negative_funding_flips_perp_perp_direction_and_pays_less"]),
 ("FR-PP-02", "Net funding = funding received - funding paid - costs, computed settlement by settlement on each venue's own schedule, not by subtracting displayed percentages.", "§4B", ["fundarb/scanner.py::expected_leg", "fundarb/mechanics.py::leg_expected_funding"], ["tests/test_scanner_margin_forecast.py::test_perp_perp_uses_real_settlement_counts"]),
 ("FR-PP-03", "Equal dollar notional is not matched exposure: legs are matched in base units after lot rounding; residual exposure is measured.", "§10 Critical backtesting rules", ["fundarb/backtest/engine.py::Engine.open_position"], ["tests/test_backtest.py::test_partial_fill_liquidity_cap_and_matching"]),
 ("FR-MR-01", "Mean-reversion family: enter only when the receiving leg's latest settled funding is extreme (z >= z_entry).", "§4C", ["fundarb/strategies.py::FundingStrategy._filter_ok"], []),
 ("FR-MR-02", "Mean-reversion family: exit when z falls below z_exit (funding normalised).", "§4C", ["fundarb/strategies.py::FundingStrategy.exit_reason"], []),
 ("FR-MO-01", "Momentum family: enter only after a streak of same-sign settlements with a non-adverse trend.", "§4D", ["fundarb/strategies.py::FundingStrategy._filter_ok"], []),
 ("FR-MO-02", "Momentum family: exit on the first sign flip; never assume rising funding keeps rising.", "§4D", ["fundarb/strategies.py::FundingStrategy.exit_reason"], []),
 ("FR-PF-01", "Portfolio: rank candidates by risk-adjusted expected net return (score), never by headline APR.", "§4E, §7, §16", ["fundarb/portfolio.py::allocate", "fundarb/scanner.py::_finish"], ["tests/test_scanner_margin_forecast.py::test_scan_ranks_by_score_not_apr"]),
 ("FR-PF-02", "Portfolio limits: max positions, max position, asset and exchange share of equity; capital needs include margin buffers.", "§4E, §16", ["fundarb/portfolio.py::allocate"], ["tests/test_scanner_margin_forecast.py::test_portfolio_allocation_respects_limits"]),
 ("FR-AD-01", "Adaptive family: entry hurdle scales with volatility relative to its longer-run level.", "§4F", ["fundarb/strategies.py::FundingStrategy._hurdle"], []),
 ("FR-AD-02", "Adaptive family: costlier venues need more expected edge (hurdle adds half the amortised round-trip cost).", "§4F", ["fundarb/strategies.py::FundingStrategy._hurdle"], []),
 ("FR-EN-01", "Enter only if expected NET carry APR (after round-trip costs amortised over the horizon) >= entry_min_apr.", "§7 Profitability requirements", ["fundarb/strategies.py::FundingStrategy._cand"], ["tests/test_backtest.py::test_no_trade_when_costs_exceed_funding"]),
 ("FR-EN-02", "Costs are amortised over an explicit expected holding horizon.", "§7", ["fundarb/strategies.py::DEFAULTS"], []),
 ("FR-EN-03", "Break-even: settlements on the receiving leg needed to recover open+close costs, expressed in 8h-equivalent settlements (hours / 8), must be <= max_breakeven_settlements.", "§7 break-even holding period", ["fundarb/strategies.py::FundingStrategy._cand", "fundarb/mechanics.py::break_even_settlements"], ["tests/test_mechanics.py::test_break_even"]),
 ("FR-EN-04", "Sign persistence over the lookback must be >= min_persistence (for perp-perp: persistence of the differential).", "§4C/D persistence", ["fundarb/strategies.py::FundingStrategy._diff_persistence"], ["tests/test_backtest.py::test_different_settlement_intervals_counted_separately"]),
 ("FR-EX-01", "Exit when forecast carry falls below exit_apr (after the minimum hold).", "§4", ["fundarb/strategies.py::FundingStrategy.exit_reason"], []),
 ("FR-EX-02", "Exit after max_hold_h.", "§4", ["fundarb/strategies.py::FundingStrategy.exit_reason"], []),
 ("FR-EX-03", "Minimum hold to avoid churning costs; risk exits (liquidation, basis stop) ignore it.", "§7", ["fundarb/strategies.py::FundingStrategy.exit_reason"], []),
 ("FR-EX-04", "Re-entry cooldown on the same pair after an exit (added after churn was found in testing, see lessons).", "§12 learning (engine finding)", ["fundarb/strategies.py::FundingStrategy._cand"], []),
 ("FR-RK-01", "Leverage is explicit and each venue's margin account is modelled independently.", "§11", ["fundarb/margin.py", "fundarb/backtest/engine.py::Engine.margin_step"], ["tests/test_backtest.py::test_one_leg_liquidation_on_price_gap"]),
 ("FR-RK-02", "Liquidation is checked at intra-bar worst prices; one leg can be liquidated while the other stays open; the orphan leg is closed.", "§11", ["fundarb/margin.py::check_isolated", "fundarb/strategies.py::FundingStrategy.exit_reason"], ["tests/test_backtest.py::test_one_leg_liquidation_on_price_gap"]),
 ("FR-RK-03", "Spot-perp basis: no entry beyond entry_max_basis_bps; exit beyond basis_stop_bps.", "§4A, §7 excessive basis risk", ["fundarb/strategies.py::FundingStrategy.candidates"], []),
 ("FR-RK-04", "Collateral top-ups between venues are delayed and cost a fee (no instant transfers).", "§11", ["fundarb/backtest/engine.py::Engine.margin_step"], []),
 ("FR-BT-01", "Backtests are causal: decisions use only data printed by the decision time.", "§10 Critical backtesting rules", ["fundarb/backtest/data.py", "fundarb/backtest/engine.py"], ["tests/test_backtest.py::test_no_lookahead_future_changes_do_not_affect_past_decisions"]),
 ("FR-BT-02", "Historical projected rates are not reconstructible from public APIs: backtest decisions use settled history only.", "§10", ["fundarb/strategies.py::FundingStrategy.fc"], []),
 ("FR-BT-03", "Simulate actual settled funding events per leg with the rate and reference price at that settlement.", "§10", ["fundarb/backtest/engine.py::Engine.settle"], ["tests/test_backtest.py::test_each_credited_payment_equals_qty_price_rate_at_settlement"]),
 ("FR-COST-01", "All costs: taker fees both legs both ways, half-spread, size impact, latency drift, borrow, transfer fees, liquidation fees.", "§7, §10", ["fundarb/costs.py"], ["tests/test_backtest.py::test_accounting_identity_and_costs"]),
 ("FR-COST-02", "Partial fills (participation cap), missed fills and venue outages are simulated; a failed second leg unwinds the first.", "§10", ["fundarb/backtest/engine.py::Broker"], ["tests/test_backtest.py::test_outages_and_missed_fills_are_handled"]),
 ("FR-COST-03", "Optional maker-taker execution: one leg rests at the touch and fills only when a later bar (backtest) or the live opposite quote (paper) trades through it, with a queue-fill probability; the other leg is hedged with a taker order on fill, capped to hedgeable depth. Unfilled entries expire free; discretionary exits fall back to taker on timeout; risk exits are always taker.", "§7, §10 (extension)", ["fundarb/execution.py", "fundarb/backtest/engine.py::Engine.process_pending", "fundarb/paper.py::PaperEngine.process_pending"], ["tests/test_execution_shrink.py::test_maker_taker_backtest_fills_causally_and_keeps_accounting", "tests/test_execution_shrink.py::test_unfilled_entries_expire_at_no_cost_and_release_capital", "tests/test_paper.py::test_paper_maker_entry_waits_for_trade_through_then_hedges"]),
 ("FR-FC-02", "Optional forecast shrinkage: blend the forecast toward the series' long-run settled mean (shrink_prior_h) with weight forecast_shrink.", "§6 (extension)", ["fundarb/forecast.py::shrink", "fundarb/strategies.py::FundingStrategy.fc"], ["tests/test_execution_shrink.py::test_strategy_shrinkage_pulls_forecast_toward_long_run_mean"]),
 ("FR-DATA-01", "Store UTC timestamps with provenance (exchange_api / reconstructed / simulated / synthetic); never fill gaps.", "§9", ["fundarb/store.py"], []),
 ("FR-VAL-01", "Promotion requires all 8 gates (correctness, costs, data quality, OOS, walk-forward, risk, sensitivity, vs baseline).", "§13", ["fundarb/validation.py::gates", "fundarb/versioning.py::Versions.transition"], ["tests/test_learning_versioning.py::test_version_transitions_and_promotion_requires_gates"]),
 ("FR-VAL-02", "Baselines are immutable and hash-locked; unsuccessful experiments are kept.", "§13", ["fundarb/versioning.py"], ["tests/test_learning_versioning.py::test_baseline_tampering_detected_and_immutable"]),
 ("FR-SAFE-01", "Paper trading only: no order endpoints, keys, signing, withdrawals or transfers anywhere.", "§1 Absolute restriction", ["fundarb/exchanges/base.py"], ["tests/test_safety_platform.py::test_no_live_trading_code_paths"]),
]
CONFLICTS = [
 {"id": "C-01", "rules": ["FR-MECH-05", "§10 'use the projected rate available at the historical decision timestamp if reliable historical records exist'"],
  "conflict": "The spec asks to use historical projected rates where reliable records exist, but no supported venue publishes history of its projected rate; only settled rates are available.",
  "resolution": "Documented, not silently chosen: backtests use settled history only (FR-BT-02). Paper trading records live projections and compares them with the settled outcome."},
 {"id": "C-02", "rules": ["FR-SP-02", "§4A 'investigate short spot / long perp'"],
  "conflict": "Negative-funding spot shorts need margin borrowing, whose rate/availability history is not public.",
  "resolution": "Implemented behind allow_short_spot (default off) with configured, UNVERIFIED borrow APRs; labelled as an assumption."},
 {"id": "C-03", "rules": ["§18 'start/stop funding scanner'", "Crypto-arb rule 'no scheduled or 24/7 workflows'"],
  "conflict": "A 'start' control implies a long-running service; GitHub Actions jobs are bounded (max ~6h) and the reused project forbids 24/7 workflows.",
  "resolution": "Start = bounded manual run (minutes input); Stop = workflow that cancels in-progress runs; state persisted on cancel."},
]
doc = {"source": "docs/strategies/ORIGINAL_SPECIFICATION.md", "note": "No funding-rate strategy notes existed in this or the user's other repositories at audit time; rules are extracted from the master specification.",
       "rules": [{"id": i, "text": t, "source": s, "implementation": im, "tests": te} for i, t, s, im, te in R], "conflicts": CONFLICTS}
os.makedirs("research", exist_ok=True)
json.dump(doc, open("research/rules.json", "w"), indent=1)
L = ["# Funding-rate strategy rules (knowledge base)", "",
     "Generated by `python scripts/build_rules.py` from one table (also written to `research/rules.json`).",
     "Traceability: original spec section -> rule ID -> implementation -> tests -> experiments (`research/experiment_registry.json`, which cites rule-changing hypotheses) -> lessons (`research/lessons_learned.md`).",
     "", doc["note"], "", "| ID | Rule | Source | Implementation | Tests |", "|---|---|---|---|---|"]
for r in doc["rules"]:
    L.append(f"| {r['id']} | {r['text']} | {r['source']} | {'<br>'.join('`'+x+'`' for x in r['implementation'])} | {'<br>'.join('`'+x.split('::')[-1]+'`' for x in r['tests'])} |")
L += ["", "## Documented conflicts", ""]
for c in CONFLICTS:
    L += [f"### {c['id']}", "", f"- Between: {', '.join(c['rules'])}", f"- Conflict: {c['conflict']}", f"- Resolution: {c['resolution']}", ""]
open("docs/strategies/funding_rules.md", "w").write("\n".join(L) + "\n")
print(len(R), "rules")
