# Q1 simulator cadence check

This diagnostic compares the same simulated recording with cadence disabled and with cadence estimated from the accelerometer. It holds the Q2 motion-subtraction setting at 50% and the cadence tolerance at 5.0 BPM.

Run it from this folder:

```bash
python q1_simulator_cadence_check.py
```

## Seed-1 result

| Measurement | Result |
|---|---:|
| Valid HR/cadence pairs | 398 |
| HR/cadence pairs within 5.0 BPM | 11 |
| Of those, previously `good` | 11 |
| Changed flags | **11** |
| Changed seconds | **584–594** |

All 11 changes are `good` to `degraded`. They occur in the recover phase. The phase-wise counts are printed by the script. The detailed changed seconds are saved to `results/q1_simulator_cadence_changed_seconds.csv`.

Second 583 does not change: estimated HR is 106.93 BPM, accelerometer-derived cadence is 101.81 steps/min, and the difference is 5.13 BPM. Since 5.13 is greater than 5.0, the rule does not trigger. A 5.5 BPM threshold would trigger there, but that wider threshold has no independent calibration and is not used as the baseline.

## Why a previous run reported zero changes

A zero result means no previously-`good` second in that particular run satisfied all three requirements: a valid HR estimate, a valid cadence estimate, and an absolute HR/cadence difference no greater than 5 BPM. The older simulator experiment used a different cadence input/calculation and produced no qualifying overlaps. The corrected diagnostic now calculates cadence from the simulated accelerometer, which produces 11 qualifying seconds. The rule itself was not changed to force those flags; the input cadence source and resulting overlaps explain the difference.

This simulator diagnostic is distinct from the real-sensor Q1 experiment in the separate `q1_real_sensor` project.
