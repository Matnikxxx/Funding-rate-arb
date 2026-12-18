# Research journal

Append-only log written by the research engine (`python -m fundarb research`).

## 2026-12-18T17:58:47Z

Research cycle for **spot_perp** started. Read 0 experiments, 12 failures, 0 lessons, 6 versions.

## 2026-12-18T17:58:53Z

**EXP-0001** evaluated `spot_perp-v1.0-baseline` on train+validation (exchange data `52f4eccc0b31f0ab`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0013, F-0014.

## 2026-12-18T17:58:58Z

**EXP-0002** spot_perp: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.1`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T17:58:58Z

Research cycle for **spot_perp** started. Read 2 experiments, 14 failures, 1 lessons, 7 versions.

## 2026-12-18T17:59:03Z

**EXP-0003** spot_perp: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.2`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T17:59:03Z

Research cycle for **perp_perp** started. Read 3 experiments, 14 failures, 2 lessons, 8 versions.

## 2026-12-18T17:59:14Z

**EXP-0004** evaluated `perp_perp-v1.0-baseline` on train+validation (exchange data `52f4eccc0b31f0ab`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0015, F-0016.

## 2026-12-18T17:59:27Z

**EXP-0005** perp_perp: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.1`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T17:59:27Z

Research cycle for **perp_perp** started. Read 5 experiments, 16 failures, 3 lessons, 9 versions.

## 2026-12-18T18:02:53Z

**EXP-0006** perp_perp: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.2`: **rejected** (beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '6_risk', '7_sensitivity', '8_vs_baseline']).

## 2026-12-18T18:02:53Z

Research cycle for **mean_reversion** started. Read 6 experiments, 21 failures, 4 lessons, 10 versions.

## 2026-12-18T18:03:07Z

**EXP-0007** evaluated `mean_reversion-v1.0-baseline` on train+validation (exchange data `52f4eccc0b31f0ab`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0022, F-0023.

## 2026-12-18T18:03:24Z

**EXP-0008** mean_reversion: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.1`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:03:24Z

Research cycle for **mean_reversion** started. Read 8 experiments, 23 failures, 5 lessons, 11 versions.

## 2026-12-18T18:03:40Z

**EXP-0009** mean_reversion: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.2`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:03:40Z

Research cycle for **momentum** started. Read 9 experiments, 23 failures, 6 lessons, 12 versions.

## 2026-12-18T18:03:54Z

**EXP-0010** evaluated `momentum-v1.0-baseline` on train+validation (exchange data `52f4eccc0b31f0ab`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0024, F-0025.

## 2026-12-18T18:04:09Z

**EXP-0011** momentum: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `momentum-v1.0-baseline` -> `momentum-v1.1`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:04:09Z

Research cycle for **momentum** started. Read 11 experiments, 25 failures, 7 lessons, 13 versions.

## 2026-12-18T18:07:35Z

Engineering review after the first real-data runs: recorded 4 platform failures (break-even units, KuCoin kline gaps, Gate cap field, venue history limits). Experiments EXP-0001, EXP-0002, EXP-0003, EXP-0004, EXP-0005, EXP-0006, EXP-0007, EXP-0008, EXP-0009, EXP-0010, EXP-0011 ran on gapped KuCoin data and are superseded; the research loop re-runs them on the corrected data (new fingerprint).

## 2026-12-18T18:10:57Z

Research cycle for **spot_perp** started. Read 11 experiments, 35 failures, 12 lessons, 13 versions.

## 2026-12-18T18:11:04Z

**EXP-0012** evaluated `spot_perp-v1.0-baseline` on train+validation (exchange data `a226069312250e46`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0036, F-0037.

## 2026-12-18T18:11:11Z

**EXP-0013** spot_perp: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.3`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:11:11Z

Research cycle for **spot_perp** started. Read 13 experiments, 37 failures, 13 lessons, 14 versions.

## 2026-12-18T18:11:19Z

**EXP-0014** spot_perp: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.4`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:11:19Z

Research cycle for **perp_perp** started. Read 14 experiments, 37 failures, 14 lessons, 15 versions.

## 2026-12-18T18:11:34Z

**EXP-0015** evaluated `perp_perp-v1.0-baseline` on train+validation (exchange data `a226069312250e46`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0038, F-0039.

## 2026-12-18T18:11:50Z

**EXP-0016** perp_perp: weaknesses ['no_trades', 'negative_net', 'exchange_failure', 'settlement_assumption'] -> tested H-NOTRADE-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.3`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:11:50Z

Research cycle for **perp_perp** started. Read 16 experiments, 39 failures, 15 lessons, 16 versions.

## 2026-12-18T18:12:06Z

**EXP-0017** perp_perp: weaknesses ['no_trades', 'negative_net', 'exchange_failure', 'settlement_assumption'] -> tested H-NOTRADE-2 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.4`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:12:06Z

Research cycle for **mean_reversion** started. Read 17 experiments, 39 failures, 16 lessons, 17 versions.

## 2026-12-18T18:12:24Z

**EXP-0018** evaluated `mean_reversion-v1.0-baseline` on train+validation (exchange data `a226069312250e46`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0040, F-0041.

## 2026-12-18T18:12:45Z

**EXP-0019** mean_reversion: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.3`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:12:45Z

Research cycle for **mean_reversion** started. Read 19 experiments, 41 failures, 17 lessons, 18 versions.

## 2026-12-18T18:13:04Z

**EXP-0020** mean_reversion: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.4`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:13:04Z

Research cycle for **momentum** started. Read 20 experiments, 41 failures, 18 lessons, 19 versions.

## 2026-12-18T18:13:21Z

**EXP-0021** evaluated `momentum-v1.0-baseline` on train+validation (exchange data `a226069312250e46`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0042, F-0043.

## 2026-12-18T18:13:39Z

**EXP-0022** momentum: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `momentum-v1.0-baseline` -> `momentum-v1.2`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:13:39Z

Research cycle for **momentum** started. Read 22 experiments, 43 failures, 19 lessons, 20 versions.

## 2026-12-18T18:13:57Z

**EXP-0023** momentum: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `momentum-v1.0-baseline` -> `momentum-v1.3`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:13:57Z

Research cycle for **portfolio** started. Read 23 experiments, 43 failures, 20 lessons, 21 versions.

## 2026-12-18T18:14:14Z

**EXP-0024** evaluated `portfolio-v1.0-baseline` on train+validation (exchange data `a226069312250e46`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0044, F-0045.

## 2026-12-18T18:14:33Z

**EXP-0025** portfolio: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.1`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:14:33Z

Research cycle for **portfolio** started. Read 25 experiments, 45 failures, 21 lessons, 22 versions.

## 2026-12-18T18:14:51Z

**EXP-0026** portfolio: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `portfolio-v1.0-baseline` -> `portfolio-v1.2`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:14:51Z

Research cycle for **adaptive** started. Read 26 experiments, 45 failures, 22 lessons, 23 versions.

## 2026-12-18T18:15:15Z

**EXP-0027** evaluated `adaptive-v1.0-baseline` on train+validation (exchange data `a226069312250e46`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0046, F-0047.

## 2026-12-18T18:15:43Z

**EXP-0028** adaptive: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.1`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T18:15:43Z

Research cycle for **adaptive** started. Read 28 experiments, 47 failures, 23 lessons, 24 versions.

## 2026-12-18T18:16:13Z

**EXP-0029** adaptive: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `adaptive-v1.0-baseline` -> `adaptive-v1.2`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T19:11:49Z

Exploratory runs (not strategy versions): two backtests recorded as version `custom` at 18:26Z ran with mode `both` because `--params` replaced the family's params instead of merging (CLI bug, fixed: overrides now merge onto the family version and are labelled `<version>+custom`). Their result files were deleted and re-run; the history entries are kept. Re-runs with all hurdles removed lost money on real data: spot_perp net -71.95 (18 trades, 3 liquidations), perp_perp net -261.30 (42 trades, 6 liquidations), portfolio net -301.86; funding forecasts at entry over-estimated realised funding (realised/expected 0.71 and 0.53).

## 2026-12-18T19:11:49Z

Live paper session 18:29-19:10Z (perp_perp v1.0 + relaxed exploratory overrides, venues okx, hyperliquid, gate, bitget, kucoin, kraken): opened BTC short Hyperliquid / long Kraken and ETH short Hyperliquid / long Gate. The 19:00Z settlement was booked from the venues' settled rates: Hyperliquid 1.25e-05 (as projected); Kraken settled 5.24e-07 vs 7.59e-06 projected. Net -3.86 (entry costs), funding +0.0749 / -0.0016.
