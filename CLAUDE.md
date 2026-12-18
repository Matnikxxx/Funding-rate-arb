# Project rules

* PAPER TRADING ONLY. Never add order placement, private endpoints, API keys,
  request signing, transfers or withdrawals. `tests/test_safety_platform.py`
  enforces this.
* Never fabricate data or connectivity results. Synthetic data is for tests
  only, must set `synthetic=True`, and must be labelled SYNTHETIC wherever it
  is shown. Missing data stays missing.
* Backtests must stay causal: decisions at `t` may only use bars closed and
  settlements printed by `t`.
* Baselines in `research/baselines/` are immutable (hash-locked). Change
  strategies only through new versions in `research/strategy_versions.json`.
* Research records (`research/*.json`, `lessons_learned.md`,
  `research_journal.md`) are append-only; keep failed experiments.
* No scheduled (cron) workflows, no paid services or dependencies.
* Do not modify the separate cross-exchange project (`matnikxxx/crypto-arb`).
* Run `python -m pytest -q tests` before committing.
