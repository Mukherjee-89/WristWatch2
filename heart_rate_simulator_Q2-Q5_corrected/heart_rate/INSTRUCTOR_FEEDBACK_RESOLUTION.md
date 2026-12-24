# Instructor feedback — corrected simulator project

This document records what is present in the current code and which experiments were actually rerun.

## 1. Restored simulator faults

`simulator.py` includes both requested events:

- **Glare:** ambient light increases by 3.0 units for `240 <= t < 245` seconds. The PPG signal includes the ambient-light contribution, so this creates an optical-light disturbance in PPG.
- **Missing data:** PPG samples are set to `NaN` for `570 <= t < 575` seconds, and the `lost` mask is set to `True`.

The submitted simulator version inspected earlier did not contain these two events. The ZIP files do not establish why they were removed. It would be speculation to claim a specific reason. The safe explanation is that they were inadvertently absent from that version during editing; the exact historical cause cannot be verified. They have now been restored in the simulator source, and the Q2 and Q4 results below were regenerated from that source.

## 2. Why 5.5 BPM was used, and what 5.0 BPM does at second 583

The 5.5 BPM value was not supported by an independent calibration. It was 0.5 BPM wider than the original 5.0 BPM rule and changes the label at second 583. It should not have been presented as the Q2 fix.

For seed 1, with the corrected Q2 run:

| Measurement | Value |
|---|---:|
| True HR (evaluation only) | 102.56 BPM |
| Estimated HR | 106.93 BPM |
| Absolute HR error | 4.38 BPM |
| Step rate | 101.81 steps/min |
| Absolute HR–step-rate difference | 5.13 BPM |

- At **5.0 BPM**, `5.13 > 5.0`, so cadence overlap does not trigger. The flag is **good**.
- At **5.5 BPM**, `5.13 <= 5.5`, so cadence overlap triggers. The flag would be **degraded**.

Q2 now changes only `MOTION_SUBTRACTION`, from 1.0 to 0.5. Cadence tolerance remains 5.0 BPM. This separates the motion-subtraction intervention from the cadence threshold.

The regenerated Q2 run reports MAE **1.52 BPM**, Good **82.8%**, Degraded **5.8%**, and No data **11.3%**.

## 3. Q1 simulator: why the earlier run changed zero flags

The cadence rule can downgrade a previously-good estimate only when an HR estimate and cadence estimate both exist and their absolute difference is no greater than 5.0 BPM. A zero-change result means no previously-good second in that particular run met all those conditions; it does not prove that the rule is broken.

The corrected diagnostic now derives cadence from the simulated accelerometer using `step_rate_from_acc()` rather than relying on the earlier simulator cadence input. For seed 1 it reports:

- 398 valid HR/cadence pairs;
- 11 pairs within 5.0 BPM;
- all 11 were previously good;
- 11 `good` → `degraded` changes, at seconds 584–594.

Phase-wise comparison: rest 0 changes; run 0; sprint 0; recover 11. The script prints the full before/after `good`, `degraded`, and `no data` counts for every phase. It also saves the changed-second evidence to `results/q1_simulator_cadence_changed_seconds.csv`.

Second 583 does not change because its HR/cadence difference is 5.13 BPM, above the 5.0 BPM threshold.

This simulator diagnostic is separate from the real-sensor Q1 experiment. The real-sensor project reports 15 `good` → `degraded` changes across its 10 recordings.

## 4. Meaning of no-data fraction 4.0 and confidence 4.5

These are invalid-value stress tests, not meaningful operating thresholds:

- **No-data fraction = 4.0:** a fraction is bounded from 0 to 1. A value of 4.0 means 400%. Since `bad.mean()` cannot exceed 1, the `bad.mean() > 4.0` part of the no-data test can never be true. The separate “last two seconds entirely bad” condition can still trigger.
- **MIN_CONFIDENCE = 4.5:** confidence is bounded from 0 to 1. No estimate can reach 4.5, so no estimate can pass the confidence test and be labelled good.

They remain in Q3 only to demonstrate the effect of out-of-range values. They must not be described as realistic settings.

## 5. README and script-name corrections

- The simulator project README directs Q2 to `python q2.py`; it does not direct the user to a missing `q1.py`.
- Q3 is run with `python q3.py`; the obsolete `q3_parameter_sweep.py` instruction has been removed from the run instructions.
- The simulator Q1 diagnostic is run with `python q1_simulator_cadence_check.py`.
- The real-sensor Q1 experiment remains in its separate project.

## 6. Rerun status

- **Q1 simulator diagnostic:** rerun after restoring the two simulator events; 11 changes verified.
- **Q2:** rerun after restoring the events; results and Q2 graphs/CSV regenerated.
- **Q4:** rerun across seeds 0–4 after restoring the events; results and graph/CSVs regenerated. Averages:

| MIN_CONFIDENCE | MAE (BPM) | Good | Degraded | No data |
|---:|---:|---:|---:|---:|
| 0.20 | 1.53 | 82.8% | 5.9% | 11.3% |
| 0.45 | 1.53 | 82.7% | 6.0% | 11.3% |
| 0.90 | 1.54 | 15.6% | 73.1% | 11.3% |

- **Q3:** the full five-seed sweep was attempted but did not finish within the execution limit. No corrected full Q3 result table is claimed here. Run `python q3.py` from the simulator folder to generate the five-seed table. Do not use any older Q3 CSV generated before the simulator faults were restored.
