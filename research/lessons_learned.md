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
