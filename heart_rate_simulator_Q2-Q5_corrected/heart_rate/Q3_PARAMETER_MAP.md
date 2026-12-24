# Question 3 — Parameter sensitivity map

Run `python q3.py` to generate the results. This is the script present in this folder.
It changes one parameter at a time and holds the Q2 motion-subtraction setting at 50%.

## Baseline settings

| Parameter | Baseline |
|---|---:|
| Window | 8 seconds |
| Filter band | 0.7–3.5 Hz |
| Flat-line threshold | 0.02 |
| No-data fraction | 0.4 |
| MIN_CONFIDENCE | 0.45 |
| Cadence-overlap tolerance | 5.0 BPM |
| SATURATION | 20 |
| Q2 motion subtraction | 50% |

## Parameter cases

The sweep includes half/double tests and 10× tests where meaningful. The 4.0 no-data fraction
and 4.5 confidence threshold are retained only as **invalid-value stress tests**, not valid
operating settings:

- A bad-sample fraction is a proportion from 0 to 1. Therefore 4.0 means 400%, which is
  impossible; the `bad.mean() > 4.0` condition can never be true.
- Confidence is a score bounded from 0 to 1. Therefore a minimum confidence of 4.5 is
  impossible to satisfy; no estimate can pass the confidence condition.

These two rows demonstrate why parameter bounds matter. Do not interpret them as realistic
settings or recommend them for the pipeline.

## Interpretation

- MAE measures numerical error against the simulator's known true HR.
- Good/degraded/no-data percentages measure quality labels, not numerical accuracy.
- The Q2 baseline is a single change: motion subtraction is reduced from 100% to 50%.
- Cadence tolerance remains 5.0 BPM throughout Q2–Q4 unless a Q3 sensitivity case explicitly
  changes it.
