# Lessons learned

Append-only. Each lesson cites the experiment that produced it.

- **L-EXP-0002** (2026-12-18): [spot_perp] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0003** (2026-12-18): [spot_perp] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0005** (2026-12-18): [perp_perp] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0006** (2026-12-18): [perp_perp] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net 10.54 vs parent 0.00. beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '6_risk', '7_sensitivity', '8_vs_baseline'].

- **L-EXP-0008** (2026-12-18): [mean_reversion] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0009** (2026-12-18): [mean_reversion] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0011** (2026-12-18): [momentum] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-ENG-1** (2026-12-18): Check every venue's page limit against the coverage report after the first real collection: a page larger than the API maximum silently drops data (KuCoin 200 candles). Gaps in one leg's prices show up as fake hedge residuals, not as errors.

- **L-ENG-2** (2026-12-18): Normalise every per-settlement threshold to a common clock (8h-equivalent): counting raw settlements penalises 1h venues 8x.

- **L-ENG-3** (2026-12-18): Validate parsers against a real payload, not only a hand-written fixture: the Gate fixture repeated the same wrong field the parser used.

- **L-ENG-4** (2026-12-18): An earlier synthetic-data smoke test churned hundreds of trades after a basis stop (re-entry every hour). Fixed with entry_max_basis_bps and a re-entry cooldown (FR-EX-04, FR-RK-03); every exit now notifies the strategy.

- **L-RES-1** (2026-12-18): Dec 2025 - Dec 2026, seven venues: median gross funding carry was a few % APR and taker round trips cost ~0.25-0.6% of notional, so no v1.0 baseline traded. In a low-funding regime the cost side, not the signal, decides profitability.

- **L-EXP-0013** (2026-12-18): [spot_perp] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0014** (2026-12-18): [spot_perp] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0016** (2026-12-18): [perp_perp] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0017** (2026-12-18): [perp_perp] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -21.27 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0019** (2026-12-18): [mean_reversion] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0020** (2026-12-18): [mean_reversion] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0022** (2026-12-18): [momentum] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0023** (2026-12-18): [momentum] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -20.51 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0025** (2026-12-18): [portfolio] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0026** (2026-12-18): [portfolio] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -21.27 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0028** (2026-12-18): [adaptive] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0029** (2026-12-18): [adaptive] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -22.28 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-RES-2** (2026-12-18): Live paper (2026-12-18 19:00Z): Kraken's settled hourly rate was 14x smaller than its projection 50 minutes earlier, while Hyperliquid settled exactly as projected (baseline-pinned). Treat Kraken projections as noisy.

- **L-EXP-0031** (2026-12-18): [spot_perp] H-LIQ-1 (Lower leverage to reduce one-leg liquidation risk.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0033** (2026-12-18): [perp_perp] H-LIQ-1 (Lower leverage to reduce one-leg liquidation risk.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0035** (2026-12-18): [mean_reversion] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0037** (2026-12-18): [momentum] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0039** (2026-12-18): [portfolio] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0041** (2026-12-18): [adaptive] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0042** (2026-12-18): [spot_perp] H-FC-1 (Use the rolling AR(1) forecaster (mean reversion of funding).) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0043** (2026-12-18): [spot_perp] H-FC-2 (Shrink the funding forecast 50% toward the series' 90-day settled mean.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0044** (2026-12-18): [spot_perp] H-REV-2 (Use an EMA forecaster instead of the plain trailing mean.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0045** (2026-12-18): [spot_perp] H-REV-3 (Double the forecast lookback to smooth transient spikes.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0046** (2026-12-18): [perp_perp] H-FC-1 (Use the rolling AR(1) forecaster (mean reversion of funding).) -> **rejected**. Validation net -49.64 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0047** (2026-12-18): [perp_perp] H-FC-2 (Shrink the funding forecast 50% toward the series' 90-day settled mean.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0048** (2026-12-18): [perp_perp] H-REV-2 (Use an EMA forecaster instead of the plain trailing mean.) -> **rejected**. Validation net -50.93 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0049** (2026-12-18): [perp_perp] H-REV-3 (Double the forecast lookback to smooth transient spikes.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0050** (2026-12-18): [mean_reversion] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0051** (2026-12-18): [mean_reversion] H-FEE-2 (Amortise costs over a longer expected hold and double the minimum hold.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0052** (2026-12-18): [mean_reversion] H-EXEC-1 (Maker-taker execution: rest the cheaper leg at the touch (fills only on a later trade-through), hedge with taker.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0053** (2026-12-18): [mean_reversion] H-FEE-1 (Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0054** (2026-12-18): [momentum] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -20.51 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0055** (2026-12-18): [momentum] H-FEE-2 (Amortise costs over a longer expected hold and double the minimum hold.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0056** (2026-12-18): [momentum] H-EXEC-1 (Maker-taker execution: rest the cheaper leg at the touch (fills only on a later trade-through), hedge with taker.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0057** (2026-12-18): [momentum] H-FEE-1 (Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0058** (2026-12-18): [portfolio] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -21.27 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0059** (2026-12-18): [portfolio] H-FEE-2 (Amortise costs over a longer expected hold and double the minimum hold.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0060** (2026-12-18): [portfolio] H-EXEC-1 (Maker-taker execution: rest the cheaper leg at the touch (fills only on a later trade-through), hedge with taker.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0061** (2026-12-18): [portfolio] H-FEE-1 (Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0062** (2026-12-18): [adaptive] H-NOTRADE-2 (Low-funding regime: plan a 30-day hold (costs amortised over 720h, min hold 7d) and accept 6% net APR with up to 30 8h-equivalent break-even settlements.) -> **rejected**. Validation net -22.28 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0063** (2026-12-18): [adaptive] H-FEE-2 (Amortise costs over a longer expected hold and double the minimum hold.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0064** (2026-12-18): [adaptive] H-EXEC-1 (Maker-taker execution: rest the cheaper leg at the touch (fills only on a later trade-through), hedge with taker.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0065** (2026-12-18): [adaptive] H-FEE-1 (Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0066** (2026-12-18): [spot_perp] H-BAS-1 (Tighten the basis stop by 40%.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0067** (2026-12-18): [spot_perp] H-FEE-1 (Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0068** (2026-12-18): [spot_perp] H-FEE-2 (Amortise costs over a longer expected hold and double the minimum hold.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0069** (2026-12-18): [spot_perp] H-EXEC-1 (Maker-taker execution: rest the cheaper leg at the touch (fills only on a later trade-through), hedge with taker.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0070** (2026-12-18): [spot_perp] H-COMBO-1 (Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle + maker-taker execution + forecast shrink 0.5.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0071** (2026-12-18): [spot_perp] H-NOTRADE-1 (Relax the entry hurdle (x0.6) and allow 3 more break-even settlements.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0072** (2026-12-18): [perp_perp] H-BAS-1 (Tighten the basis stop by 40%.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0073** (2026-12-18): [perp_perp] H-FEE-1 (Raise the entry hurdle by 50% so only carries that clearly cover round-trip costs are taken.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0074** (2026-12-18): [perp_perp] H-REV-1 (Require stronger sign persistence before entry (+0.15).) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0075** (2026-12-18): [perp_perp] H-EXEC-1 (Maker-taker execution: rest the cheaper leg at the touch (fills only on a later trade-through), hedge with taker.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0076** (2026-12-18): [perp_perp] H-FEE-2 (Amortise costs over a longer expected hold and double the minimum hold.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0077** (2026-12-18): [perp_perp] H-COMBO-1 (Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle + maker-taker execution + forecast shrink 0.5.) -> **rejected**. Validation net 14.16 vs parent 0.00. beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '8_vs_baseline'].

- **L-EXP-0078** (2026-12-18): [mean_reversion] H-COMBO-1 (Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle + maker-taker execution + forecast shrink 0.5.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0079** (2026-12-18): [mean_reversion] H-REV-1 (Require stronger sign persistence before entry (+0.15).) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0080** (2026-12-18): [mean_reversion] H-REV-2 (Use an EMA forecaster instead of the plain trailing mean.) -> **rejected**. Validation net -48.21 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0081** (2026-12-18): [mean_reversion] H-REV-3 (Double the forecast lookback to smooth transient spikes.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0082** (2026-12-18): [mean_reversion] H-EXIT-1 (Exit earlier: raise the exit carry threshold to 5% APR.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0083** (2026-12-18): [mean_reversion] H-FC-1 (Use the rolling AR(1) forecaster (mean reversion of funding).) -> **rejected**. Validation net -37.56 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0084** (2026-12-18): [momentum] H-COMBO-1 (Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle + maker-taker execution + forecast shrink 0.5.) -> **rejected**. Validation net 1.35 vs parent 0.00. beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '8_vs_baseline'].

- **L-EXP-0085** (2026-12-18): [momentum] H-SIZE-1 (Smaller positions (60%) to stay inside displayed liquidity.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0086** (2026-12-18): [momentum] H-REV-1 (Require stronger sign persistence before entry (+0.15).) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0087** (2026-12-18): [momentum] H-REV-2 (Use an EMA forecaster instead of the plain trailing mean.) -> **rejected**. Validation net -37.64 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0088** (2026-12-18): [momentum] H-REV-3 (Double the forecast lookback to smooth transient spikes.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0089** (2026-12-18): [momentum] H-EXIT-1 (Exit earlier: raise the exit carry threshold to 5% APR.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0090** (2026-12-18): [portfolio] H-COMBO-1 (Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle + maker-taker execution + forecast shrink 0.5.) -> **rejected**. Validation net 14.16 vs parent 0.00. beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '8_vs_baseline'].

- **L-EXP-0091** (2026-12-18): [portfolio] H-REV-1 (Require stronger sign persistence before entry (+0.15).) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0092** (2026-12-18): [portfolio] H-LIQ-1 (Lower leverage to reduce one-leg liquidation risk.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0093** (2026-12-18): [portfolio] H-BAS-1 (Tighten the basis stop by 40%.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0094** (2026-12-18): [portfolio] H-FC-1 (Use the rolling AR(1) forecaster (mean reversion of funding).) -> **rejected**. Validation net -49.64 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0095** (2026-12-18): [portfolio] H-FC-2 (Shrink the funding forecast 50% toward the series' 90-day settled mean.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0096** (2026-12-18): [adaptive] H-COMBO-1 (Compound (added after every single change tied at 0 trades): H-NOTRADE-2's 30-day hold and 6% hurdle + maker-taker execution + forecast shrink 0.5.) -> **rejected**. Validation net 48.37 vs parent 0.00. beat parent on validation but failed gates ['2_costs', '5_walk_forward', '6_risk'].

- **L-EXP-0097** (2026-12-18): [adaptive] H-LIQ-1 (Lower leverage to reduce one-leg liquidation risk.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0098** (2026-12-18): [adaptive] H-FC-1 (Use the rolling AR(1) forecaster (mean reversion of funding).) -> **rejected**. Validation net -49.64 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0099** (2026-12-18): [adaptive] H-FC-2 (Shrink the funding forecast 50% toward the series' 90-day settled mean.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0100** (2026-12-18): [adaptive] H-REV-2 (Use an EMA forecaster instead of the plain trailing mean.) -> **rejected**. Validation net -41.39 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-EXP-0101** (2026-12-18): [adaptive] H-REV-3 (Double the forecast lookback to smooth transient spikes.) -> **rejected**. Validation net 0.00 vs parent 0.00. did not beat its parent on the validation window; test window left untouched.

- **L-ENG-5** (2026-12-18): `portfolio.allocate` could loop forever when cash was the binding limit: `while need(n) > cash: n = cash / need(1)` never exits if the product lands one float ulp above cash. It surfaced only once reserved maker capital made `free_cash` an arbitrary float (a maker+shrink backtest hung at 100% CPU; found with a faulthandler stack dump). Fixed with a single linear rescale and a regression test (`test_allocate_terminates_when_cash_binds`).

- **L-RES-3** (2026-12-18): Single-change hypotheses on a parent that never trades are uninformative: H-EXEC-1 and H-FC-2 (and most others) tied 0 trades vs 0 trades on the validation window and were rejected without evidence either way. The compound H-COMBO-1 (30-day hold, 6% hurdle, maker-taker, shrink 0.5) is the first change that traded out of sample: 1–2 validation trades per family, positive, but it failed the cost (x1.5), walk-forward (25–50% folds positive) and, for adaptive, risk (one leg liquidation per stress window) gates. Too few trades to call it an edge; rejection is correct.

- **L-RES-4** (2026-12-18): Maker-taker on its own made the exploratory (hurdles-removed) runs worse, not better: fees fell (spot_perp 110→106, perp_perp 157→104) but basis P&L fell more (spot_perp −25→−84, perp_perp +5→−318). The maker leg fills when price trades through it, so the taker hedge is placed after an adverse move (adverse selection). On hourly bars fill rates were 87–92% and the hedge waits up to one bar, so the size is probably overstated; the sign is a real effect.

- **L-RES-5** (2026-12-18): Forecast shrinkage 0.5 toward the 90-day mean roughly halved entries (spot_perp 18→10, perp_perp 42→21) and turned the hurdles-removed spot_perp run positive (−71.95 → +37.43) by skipping carries chosen on a high trailing mean. As a pure forecaster ("shrunk") it was worse than "last" for the next settlement (median skill −6.5%) and behind EMA for the next day (+15% vs +21%): its value is against selection bias, not accuracy. Maker+shrink: spot_perp +42.78, perp_perp +119.85, but perp_perp's result rests on +89.52 of basis P&L (−318 with maker alone), i.e. noise, on in-sample exploratory parameters.
