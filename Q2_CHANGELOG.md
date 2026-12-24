# Heart-rate monitor — Question 2 revised experiment

## Run
Install dependencies from `requirements.txt`, then run:

```bash
python main.py
```

The simulator generates a reproducible 600-second recording (`seed=1` in `main.py`).
The pipeline produces a heart-rate estimate and quality flag for each second, phase-wise
metrics, diagnostic reports, a CSV, and plots in `results/`.

## Q2 changes
Two controlled changes were made and tested:

1. `motion_removal.py`: `MOTION_SUBTRACTION = 0.5`.
   The previous implementation subtracted 100% of the least-squares accelerometer-correlated
   component. The revised version subtracts 50%. This is a tuning experiment, not proof that
   50% is universally optimal.
2. `quality_check.py`: `CADENCE_OVERLAP_BPM = 5.5`.
   A result is marked degraded if estimated heart rate is within 5.5 BPM of the measured
   step rate. This is a conservative heuristic, not a medical diagnostic. It is only 0.5 BPM
   wider than the previous 5 BPM rule, and its impact is recorded in the validation CSV.

## Key seed=1 results
- Original worst 10-second interval: seconds 582–591, mean absolute error 7.62 BPM.
- Revised error over seconds 582–591: 2.78 BPM.
- Revised flags over seconds 582–591: 9 degraded, 1 good.
- Revised error over seconds 570–584: 2.93 BPM, with 12 good and 3 degraded flags.
- Revised error at second 583: 4.38 BPM (true 102.56 BPM; estimate 106.93 BPM); flag degraded.

## Repeatability
The revised settings were checked with simulator seeds 0–4. See
`results/q2_five_seed_validation.csv`. Results improve in the highlighted recovery interval
across these five seeds, but the exact figures depend on the random noise seed.

## Important interpretation
The simulator provides ground-truth heart rate for evaluation. The live quality checker
does not use that hidden ground truth; it uses signal quality, confidence, heart-rate jumps,
and accelerometer-derived cadence. The degraded flag means “less trustworthy”, not that the
heart-rate number is necessarily wrong. These settings are suitable for explaining this
simulated assignment experiment and must be validated on real wearable data before real use.
