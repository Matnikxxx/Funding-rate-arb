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

## 2026-12-18T22:56:46Z

Research cycle for **spot_perp** started. Read 29 experiments, 151 failures, 25 lessons, 25 versions.

## 2026-12-18T22:56:54Z

**EXP-0030** evaluated `spot_perp-v1.0-baseline` on train+validation (exchange data `817fe18d9c4b1dfc`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0152, F-0153.

## 2026-12-18T22:57:01Z

**EXP-0031** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-LIQ-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.5`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T22:57:01Z

Research cycle for **perp_perp** started. Read 31 experiments, 153 failures, 26 lessons, 26 versions.

## 2026-12-18T22:57:18Z

**EXP-0032** evaluated `perp_perp-v1.0-baseline` on train+validation (exchange data `817fe18d9c4b1dfc`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0154, F-0155.

## 2026-12-18T22:57:36Z

**EXP-0033** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-LIQ-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.5`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T22:57:36Z

Research cycle for **mean_reversion** started. Read 33 experiments, 155 failures, 27 lessons, 27 versions.

## 2026-12-18T22:57:55Z

**EXP-0034** evaluated `mean_reversion-v1.0-baseline` on train+validation (exchange data `817fe18d9c4b1dfc`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0156, F-0157.

## 2026-12-18T22:58:17Z

**EXP-0035** mean_reversion: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.5`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T22:58:17Z

Research cycle for **momentum** started. Read 35 experiments, 157 failures, 28 lessons, 28 versions.

## 2026-12-18T22:58:36Z

**EXP-0036** evaluated `momentum-v1.0-baseline` on train+validation (exchange data `817fe18d9c4b1dfc`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0158, F-0159.

## 2026-12-18T22:58:58Z

**EXP-0037** momentum: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `momentum-v1.0-baseline` -> `momentum-v1.4`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T22:58:58Z

Research cycle for **portfolio** started. Read 37 experiments, 159 failures, 29 lessons, 29 versions.

## 2026-12-18T22:59:17Z

**EXP-0038** evaluated `portfolio-v1.0-baseline` on train+validation (exchange data `817fe18d9c4b1dfc`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0160, F-0161.

## 2026-12-18T22:59:39Z

**EXP-0039** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-NOTRADE-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.3`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T22:59:39Z

Research cycle for **adaptive** started. Read 39 experiments, 161 failures, 30 lessons, 30 versions.

## 2026-12-18T23:00:06Z

**EXP-0040** evaluated `adaptive-v1.0-baseline` on train+validation (exchange data `817fe18d9c4b1dfc`): train net 0.00 (0 trades); validation net 0.00 (0 trades). Failures recorded: F-0162, F-0163.

## 2026-12-18T23:00:37Z

**EXP-0041** adaptive: weaknesses ['no_trades'] -> tested H-NOTRADE-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.3`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:01:32Z

Research cycle for **spot_perp** started. Read 41 experiments, 163 failures, 31 lessons, 31 versions.

## 2026-12-18T23:01:42Z

**EXP-0042** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-FC-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.6`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:01:42Z

Research cycle for **spot_perp** started. Read 42 experiments, 163 failures, 32 lessons, 32 versions.

## 2026-12-18T23:01:50Z

**EXP-0043** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-FC-2 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.7`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:01:50Z

Research cycle for **spot_perp** started. Read 43 experiments, 163 failures, 33 lessons, 33 versions.

## 2026-12-18T23:01:58Z

**EXP-0044** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-REV-2 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.8`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:01:58Z

Research cycle for **spot_perp** started. Read 44 experiments, 163 failures, 34 lessons, 34 versions.

## 2026-12-18T23:02:06Z

**EXP-0045** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-REV-3 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.9`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:02:06Z

Research cycle for **perp_perp** started. Read 45 experiments, 163 failures, 35 lessons, 35 versions.

## 2026-12-18T23:02:27Z

**EXP-0046** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-FC-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.6`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:02:27Z

Research cycle for **perp_perp** started. Read 46 experiments, 163 failures, 36 lessons, 36 versions.

## 2026-12-18T23:02:47Z

**EXP-0047** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-FC-2 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.7`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:02:47Z

Research cycle for **perp_perp** started. Read 47 experiments, 163 failures, 37 lessons, 37 versions.

## 2026-12-18T23:03:06Z

**EXP-0048** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-REV-2 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.8`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:03:06Z

Research cycle for **perp_perp** started. Read 48 experiments, 163 failures, 38 lessons, 38 versions.

## 2026-12-18T23:03:26Z

**EXP-0049** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-REV-3 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.9`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:03:26Z

Research cycle for **mean_reversion** started. Read 49 experiments, 163 failures, 39 lessons, 39 versions.

## 2026-12-18T23:03:48Z

**EXP-0050** mean_reversion: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.6`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:03:48Z

Research cycle for **mean_reversion** started. Read 50 experiments, 163 failures, 40 lessons, 40 versions.

## 2026-12-18T23:04:10Z

**EXP-0051** mean_reversion: weaknesses ['no_trades'] -> tested H-FEE-2 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.7`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:04:10Z

Research cycle for **mean_reversion** started. Read 51 experiments, 163 failures, 41 lessons, 41 versions.

## 2026-12-18T23:04:31Z

**EXP-0052** mean_reversion: weaknesses ['no_trades'] -> tested H-EXEC-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.8`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:04:31Z

Research cycle for **mean_reversion** started. Read 52 experiments, 163 failures, 42 lessons, 42 versions.

## 2026-12-18T23:04:53Z

**EXP-0053** mean_reversion: weaknesses ['no_trades'] -> tested H-FEE-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.9`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:04:53Z

Research cycle for **momentum** started. Read 53 experiments, 163 failures, 43 lessons, 43 versions.

## 2026-12-18T23:05:17Z

**EXP-0054** momentum: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `momentum-v1.0-baseline` -> `momentum-v1.5`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:05:17Z

Research cycle for **momentum** started. Read 54 experiments, 163 failures, 44 lessons, 44 versions.

## 2026-12-18T23:05:41Z

**EXP-0055** momentum: weaknesses ['no_trades'] -> tested H-FEE-2 on `momentum-v1.0-baseline` -> `momentum-v1.6`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:05:41Z

Research cycle for **momentum** started. Read 55 experiments, 163 failures, 45 lessons, 45 versions.

## 2026-12-18T23:06:01Z

**EXP-0056** momentum: weaknesses ['no_trades'] -> tested H-EXEC-1 on `momentum-v1.0-baseline` -> `momentum-v1.7`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:06:01Z

Research cycle for **momentum** started. Read 56 experiments, 163 failures, 46 lessons, 46 versions.

## 2026-12-18T23:06:23Z

**EXP-0057** momentum: weaknesses ['no_trades'] -> tested H-FEE-1 on `momentum-v1.0-baseline` -> `momentum-v1.8`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:06:23Z

Research cycle for **portfolio** started. Read 57 experiments, 163 failures, 47 lessons, 47 versions.

## 2026-12-18T23:06:45Z

**EXP-0058** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-NOTRADE-2 on `portfolio-v1.0-baseline` -> `portfolio-v1.4`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:06:45Z

Research cycle for **portfolio** started. Read 58 experiments, 163 failures, 48 lessons, 48 versions.

## 2026-12-18T23:07:07Z

**EXP-0059** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-FEE-2 on `portfolio-v1.0-baseline` -> `portfolio-v1.5`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:07:07Z

Research cycle for **portfolio** started. Read 59 experiments, 163 failures, 49 lessons, 49 versions.

## 2026-12-18T23:07:27Z

**EXP-0060** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-EXEC-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.6`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:07:27Z

Research cycle for **portfolio** started. Read 60 experiments, 163 failures, 50 lessons, 50 versions.

## 2026-12-18T23:07:48Z

**EXP-0061** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-FEE-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.7`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:07:48Z

Research cycle for **adaptive** started. Read 61 experiments, 163 failures, 51 lessons, 51 versions.

## 2026-12-18T23:08:20Z

**EXP-0062** adaptive: weaknesses ['no_trades'] -> tested H-NOTRADE-2 on `adaptive-v1.0-baseline` -> `adaptive-v1.4`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:08:20Z

Research cycle for **adaptive** started. Read 62 experiments, 163 failures, 52 lessons, 52 versions.

## 2026-12-18T23:08:52Z

**EXP-0063** adaptive: weaknesses ['no_trades'] -> tested H-FEE-2 on `adaptive-v1.0-baseline` -> `adaptive-v1.5`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:08:52Z

Research cycle for **adaptive** started. Read 63 experiments, 163 failures, 53 lessons, 53 versions.

## 2026-12-18T23:09:22Z

**EXP-0064** adaptive: weaknesses ['no_trades'] -> tested H-EXEC-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.6`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:09:22Z

Research cycle for **adaptive** started. Read 64 experiments, 163 failures, 54 lessons, 54 versions.

## 2026-12-18T23:09:54Z

**EXP-0065** adaptive: weaknesses ['no_trades'] -> tested H-FEE-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.7`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:17:35Z

Research cycle for **spot_perp** started. Read 65 experiments, 163 failures, 55 lessons, 55 versions.

## 2026-12-18T23:17:44Z

**EXP-0066** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-BAS-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.10`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:17:44Z

Research cycle for **spot_perp** started. Read 66 experiments, 163 failures, 56 lessons, 56 versions.

## 2026-12-18T23:17:52Z

**EXP-0067** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-FEE-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.11`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:17:52Z

Research cycle for **spot_perp** started. Read 67 experiments, 163 failures, 57 lessons, 57 versions.

## 2026-12-18T23:18:01Z

**EXP-0068** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-FEE-2 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.12`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:18:01Z

Research cycle for **spot_perp** started. Read 68 experiments, 163 failures, 58 lessons, 58 versions.

## 2026-12-18T23:18:09Z

**EXP-0069** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-EXEC-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.13`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:18:09Z

Research cycle for **spot_perp** started. Read 69 experiments, 163 failures, 59 lessons, 59 versions.

## 2026-12-18T23:18:18Z

**EXP-0070** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-COMBO-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.14`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:18:18Z

Research cycle for **spot_perp** started. Read 70 experiments, 163 failures, 60 lessons, 60 versions.

## 2026-12-18T23:18:27Z

**EXP-0071** spot_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'excessive_fees'] -> tested H-NOTRADE-1 on `spot_perp-v1.0-baseline` -> `spot_perp-v1.15`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:18:27Z

Research cycle for **perp_perp** started. Read 71 experiments, 163 failures, 61 lessons, 61 versions.

## 2026-12-18T23:18:47Z

**EXP-0072** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-BAS-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.10`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:18:47Z

Research cycle for **perp_perp** started. Read 72 experiments, 163 failures, 62 lessons, 62 versions.

## 2026-12-18T23:19:06Z

**EXP-0073** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-FEE-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.11`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:19:06Z

Research cycle for **perp_perp** started. Read 73 experiments, 163 failures, 63 lessons, 63 versions.

## 2026-12-18T23:19:28Z

**EXP-0074** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-REV-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.12`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:19:28Z

Research cycle for **perp_perp** started. Read 74 experiments, 163 failures, 64 lessons, 64 versions.

## 2026-12-18T23:19:47Z

**EXP-0075** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-EXEC-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.13`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:19:47Z

Research cycle for **perp_perp** started. Read 75 experiments, 163 failures, 65 lessons, 65 versions.

## 2026-12-18T23:20:07Z

**EXP-0076** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-FEE-2 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.14`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:20:07Z

Research cycle for **perp_perp** started. Read 76 experiments, 163 failures, 66 lessons, 66 versions.

## 2026-12-18T23:24:19Z

**EXP-0077** perp_perp: weaknesses ['liquidation', 'forecast_error', 'basis_divergence', 'negative_net'] -> tested H-COMBO-1 on `perp_perp-v1.0-baseline` -> `perp_perp-v1.15`: **rejected** (beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '8_vs_baseline']).

## 2026-12-18T23:24:19Z

Research cycle for **mean_reversion** started. Read 77 experiments, 165 failures, 67 lessons, 67 versions.

## 2026-12-18T23:24:39Z

**EXP-0078** mean_reversion: weaknesses ['no_trades'] -> tested H-COMBO-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.10`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:24:39Z

Research cycle for **mean_reversion** started. Read 78 experiments, 165 failures, 68 lessons, 68 versions.

## 2026-12-18T23:25:02Z

**EXP-0079** mean_reversion: weaknesses ['no_trades'] -> tested H-REV-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.11`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:25:02Z

Research cycle for **mean_reversion** started. Read 79 experiments, 165 failures, 69 lessons, 69 versions.

## 2026-12-18T23:25:24Z

**EXP-0080** mean_reversion: weaknesses ['no_trades'] -> tested H-REV-2 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.12`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:25:24Z

Research cycle for **mean_reversion** started. Read 80 experiments, 165 failures, 70 lessons, 70 versions.

## 2026-12-18T23:25:45Z

**EXP-0081** mean_reversion: weaknesses ['no_trades'] -> tested H-REV-3 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.13`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:25:45Z

Research cycle for **mean_reversion** started. Read 81 experiments, 165 failures, 71 lessons, 71 versions.

## 2026-12-18T23:26:07Z

**EXP-0082** mean_reversion: weaknesses ['no_trades'] -> tested H-EXIT-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.14`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:26:07Z

Research cycle for **mean_reversion** started. Read 82 experiments, 165 failures, 72 lessons, 72 versions.

## 2026-12-18T23:26:30Z

**EXP-0083** mean_reversion: weaknesses ['no_trades'] -> tested H-FC-1 on `mean_reversion-v1.0-baseline` -> `mean_reversion-v1.15`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:26:30Z

Research cycle for **momentum** started. Read 83 experiments, 165 failures, 73 lessons, 73 versions.

## 2026-12-18T23:31:18Z

**EXP-0084** momentum: weaknesses ['no_trades'] -> tested H-COMBO-1 on `momentum-v1.0-baseline` -> `momentum-v1.9`: **rejected** (beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '8_vs_baseline']).

## 2026-12-18T23:31:19Z

Research cycle for **momentum** started. Read 84 experiments, 167 failures, 74 lessons, 74 versions.

## 2026-12-18T23:31:40Z

**EXP-0085** momentum: weaknesses ['no_trades', 'poor_sizing'] -> tested H-SIZE-1 on `momentum-v1.0-baseline` -> `momentum-v1.10`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:31:40Z

Research cycle for **momentum** started. Read 85 experiments, 167 failures, 75 lessons, 75 versions.

## 2026-12-18T23:32:02Z

**EXP-0086** momentum: weaknesses ['no_trades', 'poor_sizing'] -> tested H-REV-1 on `momentum-v1.0-baseline` -> `momentum-v1.11`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:32:02Z

Research cycle for **momentum** started. Read 86 experiments, 167 failures, 76 lessons, 76 versions.

## 2026-12-18T23:32:24Z

**EXP-0087** momentum: weaknesses ['no_trades', 'poor_sizing'] -> tested H-REV-2 on `momentum-v1.0-baseline` -> `momentum-v1.12`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:32:24Z

Research cycle for **momentum** started. Read 87 experiments, 167 failures, 77 lessons, 77 versions.

## 2026-12-18T23:32:47Z

**EXP-0088** momentum: weaknesses ['no_trades', 'poor_sizing'] -> tested H-REV-3 on `momentum-v1.0-baseline` -> `momentum-v1.13`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:32:47Z

Research cycle for **momentum** started. Read 88 experiments, 167 failures, 78 lessons, 78 versions.

## 2026-12-18T23:33:10Z

**EXP-0089** momentum: weaknesses ['no_trades', 'poor_sizing'] -> tested H-EXIT-1 on `momentum-v1.0-baseline` -> `momentum-v1.14`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:33:10Z

Research cycle for **portfolio** started. Read 89 experiments, 167 failures, 79 lessons, 79 versions.

## 2026-12-18T23:38:23Z

**EXP-0090** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-COMBO-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.8`: **rejected** (beat parent on validation but failed gates ['2_costs', '4_out_of_sample', '5_walk_forward', '8_vs_baseline']).

## 2026-12-18T23:38:23Z

Research cycle for **portfolio** started. Read 90 experiments, 169 failures, 80 lessons, 80 versions.

## 2026-12-18T23:38:46Z

**EXP-0091** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-REV-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.9`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:38:46Z

Research cycle for **portfolio** started. Read 91 experiments, 169 failures, 81 lessons, 81 versions.

## 2026-12-18T23:39:08Z

**EXP-0092** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-LIQ-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.10`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:39:08Z

Research cycle for **portfolio** started. Read 92 experiments, 169 failures, 82 lessons, 82 versions.

## 2026-12-18T23:39:30Z

**EXP-0093** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-BAS-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.11`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:39:30Z

Research cycle for **portfolio** started. Read 93 experiments, 169 failures, 83 lessons, 83 versions.

## 2026-12-18T23:39:53Z

**EXP-0094** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-FC-1 on `portfolio-v1.0-baseline` -> `portfolio-v1.12`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:39:53Z

Research cycle for **portfolio** started. Read 94 experiments, 169 failures, 84 lessons, 84 versions.

## 2026-12-18T23:40:15Z

**EXP-0095** portfolio: weaknesses ['no_trades', 'negative_net', 'liquidation', 'basis_divergence'] -> tested H-FC-2 on `portfolio-v1.0-baseline` -> `portfolio-v1.13`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:40:15Z

Research cycle for **adaptive** started. Read 95 experiments, 169 failures, 85 lessons, 85 versions.

## 2026-12-18T23:47:48Z

**EXP-0096** adaptive: weaknesses ['no_trades'] -> tested H-COMBO-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.8`: **rejected** (beat parent on validation but failed gates ['2_costs', '5_walk_forward', '6_risk']).

## 2026-12-18T23:47:48Z

Research cycle for **adaptive** started. Read 96 experiments, 172 failures, 86 lessons, 86 versions.

## 2026-12-18T23:48:20Z

**EXP-0097** adaptive: weaknesses ['no_trades', 'liquidation', 'forecast_error', 'settlement_assumption'] -> tested H-LIQ-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.9`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:48:20Z

Research cycle for **adaptive** started. Read 97 experiments, 172 failures, 87 lessons, 87 versions.

## 2026-12-18T23:48:55Z

**EXP-0098** adaptive: weaknesses ['no_trades', 'liquidation', 'forecast_error', 'settlement_assumption'] -> tested H-FC-1 on `adaptive-v1.0-baseline` -> `adaptive-v1.10`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:48:55Z

Research cycle for **adaptive** started. Read 98 experiments, 172 failures, 88 lessons, 88 versions.

## 2026-12-18T23:49:29Z

**EXP-0099** adaptive: weaknesses ['no_trades', 'liquidation', 'forecast_error', 'settlement_assumption'] -> tested H-FC-2 on `adaptive-v1.0-baseline` -> `adaptive-v1.11`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:49:29Z

Research cycle for **adaptive** started. Read 99 experiments, 172 failures, 89 lessons, 89 versions.

## 2026-12-18T23:50:05Z

**EXP-0100** adaptive: weaknesses ['no_trades', 'liquidation', 'forecast_error', 'settlement_assumption'] -> tested H-REV-2 on `adaptive-v1.0-baseline` -> `adaptive-v1.12`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:50:05Z

Research cycle for **adaptive** started. Read 100 experiments, 172 failures, 90 lessons, 90 versions.

## 2026-12-18T23:50:38Z

**EXP-0101** adaptive: weaknesses ['no_trades', 'liquidation', 'forecast_error', 'settlement_assumption'] -> tested H-REV-3 on `adaptive-v1.0-baseline` -> `adaptive-v1.13`: **rejected** (did not beat its parent on the validation window; test window left untouched).

## 2026-12-18T23:55Z — maker execution and forecast shrinkage

Added an optional maker-taker execution model (FR-COST-03, `fundarb/execution.py`) and forecast shrinkage (FR-FC-02), both neutral by default so the hash-locked baselines are unchanged. New hypotheses: H-EXEC-1, H-FC-2 and, after both tied at zero trades, the compound H-COMBO-1.

Exploratory runs on the hurdles-removed parameters (`entry_min_apr 0, horizon_h 720, max_breakeven_settlements 200, min_persistence 0.5, min_hold_h 168`; not strategy versions):

| Variant | spot_perp net (trades) | perp_perp net (trades) |
|---|---|---|
| taker | −71.95 (18) | −156.31 (42) |
| maker_taker | −119.93 (24) | −381.42 (44) |
| shrink 0.5 | +37.43 (10) | −137.87 (21) |
| maker_taker + shrink 0.5 | +42.78 (13) | +119.85 (24) |

The taker perp_perp figure differs from the −261.30 recorded at 18:27Z because the dataset was re-collected after the KuCoin gap fix; re-running the committed code on the current data gave the same −156.31 (diagnostic run, its record writes were discarded so as not to double-count). A maker+shrink run first hung in `portfolio.allocate` (L-ENG-5); the hung run was killed and wrote nothing.

Research cycles EXP-0030 … EXP-0101 (fingerprint 817fe18d9c4b1dfc): every hypothesis rejected. H-EXEC-1 and H-FC-2 tied 0 vs 0 trades (no evidence). H-COMBO-1 traded in validation for perp_perp/portfolio (+14.16, 1 trade), momentum (+1.35, 1), adaptive (+48.37, 2) and failed gates 2/4/5/8 (adaptive: 2/5/6). Lessons L-ENG-5, L-RES-3 … L-RES-5.
