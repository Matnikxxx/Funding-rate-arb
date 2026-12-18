# AI learning system

"AI" here is a deterministic, auditable research loop — no LLM API, no paid
service. Code: `fundarb/learning.py`, `fundarb/research.py`.

## Permanent records (research/)

| File | Content | Mutability |
|---|---|---|
| `experiment_registry.json` | every evaluation and hypothesis test, params, windows, decision | append |
| `failure_database.json` | classified failures (ID, date, version, experiment, description, root cause, evidence, severity, corrective action, validation status) | append; status updated |
| `lessons_learned.md` | lessons in prose | append only |
| `strategy_versions.json` | baselines, versions, transitions | append; baselines hash-locked |
| `backtest_history.json` | every backtest's core metrics with data fingerprint | append |
| `research_journal.md` | chronological narrative | append only |

## Failure categories

`funding_reversal`, `forecast_error`, `excessive_fees`, `basis_divergence`,
`liquidation`, `poor_sizing`, `settlement_assumption`, `exchange_failure`,
`data_quality`, `rule_violation`, `backtest_bug`, `no_trades`,
`negative_net`. Each maps to corrective hypotheses (`learning.CATEGORIES`).

## Cycle (`python -m fundarb research`)

1. Load all records and verify baseline hashes.
2. Evaluate the family's current version on train + validation and record
   its failures.
3. Rank weaknesses by severity-weighted frequency.
4. Choose the first hypothesis addressing the top weakness that has **not**
   been tested on this parent version and data fingerprint, skipping
   hypotheses rejected twice for the family (no repeated mistakes without a
   documented reason).
5. Create an `experimental` version with only that rule change.
6. Validation-first screen; then full validation (OOS test window,
   walk-forward, sensitivity, cost and outage stress, risk, vs parent).
7. All 8 gates pass → `candidate` → `validated`; otherwise `rejected` with
   the failing gates written to the journal and lessons.

## Hypothesis library

H-FEE-1/2, H-REV-1/2/3, H-EXIT-1, H-FC-1, H-BAS-1, H-LIQ-1, H-SIZE-1,
H-NOTRADE-1, H-NOTRADE-2 (`research.HYPOTHESES`). H-NOTRADE-2 (30-day hold,
6% hurdle) was added after the real-data finding that baselines never trade
in a low-funding regime. H-EXEC-1 (maker-taker execution; addresses
`excessive_fees`, `no_trades`, `negative_net`) and H-FC-2 (forecast shrink
0.5 toward the 90-day mean; addresses `forecast_error`) were added with the
execution and shrinkage models.

## Paper sessions

`paper.report()` compares expected funding at entry with realised settled
funding per leg and records failures through the same classifier.
