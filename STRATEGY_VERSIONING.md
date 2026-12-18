# Strategy versioning

Code: `fundarb/versioning.py`; data: `research/strategy_versions.json`,
`research/baselines/*.json`.

## Baselines

`python -m fundarb init-baselines` creates one baseline per family
(`spot_perp`, `perp_perp`, `mean_reversion`, `momentum`, `portfolio`,
`adaptive`) from the rules in `research/rules.json` (sourced from
`docs/strategies/ORIGINAL_SPECIFICATION.md`). Each baseline file stores its
params, rule IDs and a sha256 over both; every load re-hashes and refuses to
run if a baseline was altered. Baselines cannot change status.

## Statuses and transitions

```
experimental ─▶ candidate ─▶ validated ─▶ retired
     │              │
     └──▶ rejected ◀┘          (rejected and retired are permanent records)
```

Illegal transitions raise. Every transition is appended with reason and time.

## Version record

`id` (e.g. `perp_perp-v1.1`), `family`, `parent`, `status`, `params`,
`rule_changes` (param diff vs parent), `reason`, `hypothesis`,
`experiment_id`, `backtest` (train/validation), `out_of_sample` (test
window, walk-forward), `gates`, `approval`.

## Promotion gates (all required)

1. Correctness — accounting residual 0 in every window.
2. Costs — net profit > 0 in test and with costs × 1.5.
3. Data quality — real exchange data, every instrument with > 30 settlements.
4. Out of sample — test window profitable, Sharpe > 0, trades > 0.
5. Walk-forward — enough positive folds and positive total.
6. Risk — drawdown within limit, no liquidations, residual exposure bounded.
7. Sensitivity — most ±25% perturbations profitable.
8. Versus baseline/parent — higher test net profit and no worse Sharpe.

Higher historical return alone never promotes a version.
