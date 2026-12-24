# Question 2 — Controlled error investigation

Run `python q2.py` (or `python main.py`) from this folder.

The Q2 intervention changes **one variable only**:
- `motion_removal.py`: `MOTION_SUBTRACTION` changes from 1.0 to 0.5.
- `quality_check.py`: cadence overlap remains at 5.0 BPM. It is not changed as part of Q2.

The 5.5 BPM value was previously introduced to force the second-583 cadence condition to
trigger. It was not supported by an independent calibration, so it is not retained as the
Q2 baseline. The 5.0 BPM comparison is shown in the report/output instead.

The simulator includes the specified glare event (240–245 s) and missing-data event
(570–574 s). Results and report figures must be regenerated from this simulator version.

## Regenerated result with both specified simulator faults restored

Using seed 1 and the 5.0 BPM cadence threshold:
- MAE: 1.52 BPM
- Good: 82.8%
- Degraded: 5.8%
- No data: 11.3%

At second 583: true HR 102.56 BPM; estimate 106.93 BPM; error 4.38 BPM;
step rate 101.81 steps/min; HR/cadence difference 5.13 BPM. Since 5.13 > 5.0,
the cadence-overlap rule does not trigger and the final flag is `good`.
This is the observed result, not a reason to increase the threshold to 5.5.
