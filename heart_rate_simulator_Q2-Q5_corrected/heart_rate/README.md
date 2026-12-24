# Wrist Heart-Rate Monitor

This repository contains the simulated experiment for Questions 2–5. Question 1 uses the
separate `q1_real_sensor` folder supplied in the other ZIP.

## Setup

```bash
pip install -r requirements.txt
```

## Question 2 — Error investigation

Run:

```bash
python q2.py
```

`q2.py` and `main.py` use the same pipeline. Q2 changes only motion subtraction from 100%
to 50%. Cadence-overlap tolerance remains at 5.0 BPM. The simulator includes the glare event
at 240–245 seconds and missing PPG data at 570–574 seconds.

The diagnostic second 583 must be interpreted using the printed values from the current run.
At 5.0 BPM, a difference greater than 5.0 does **not** trigger the cadence-overlap rule.
The earlier 5.5 BPM setting was not independently justified and has been removed from the
baseline.

## Question 3 — Parameter sensitivity

Run:

```bash
python q3.py
```

The script changes one parameter at a time across simulator seeds 0–4. Q2 motion subtraction
remains fixed at 50%, and cadence tolerance remains 5.0 BPM except when cadence tolerance
itself is the parameter under test.

Results (generated when the full sweep completes):
- `results/q3_parameter_sweep_summary.csv`
- `results/q3_parameter_sweep_per_seed.csv`

The corrected five-seed Q3 sweep was attempted after restoring the simulator faults but did not finish within the available execution time. Do not treat any older pre-restoration Q3 CSV as current; run `python q3.py` to generate the corrected table.

`Q3_PARAMETER_MAP.md` explains the test cases. No-data fraction 4.0 and confidence threshold
4.5 are invalid-value stress tests: a fraction cannot exceed 1, and confidence cannot exceed 1.

## Question 4 — Confidence threshold

Run:

```bash
python q4.py
```

This tests confidence thresholds while keeping motion subtraction at 50% and cadence
tolerance at 5.0 BPM.

## Question 5 — System architecture

See the Question 5 section in the assignment report / project write-up. This folder focuses
on the simulator and the shared signal-processing pipeline.

## Question 1 — Simulator diagnostic and real-sensor experiment

To reproduce the simulator cadence check (including the phase-wise before/after flag counts), run:

```bash
python q1_simulator_cadence_check.py
```

This diagnostic derives cadence from the accelerometer. It is included to investigate the simulator's earlier zero-change result; it is not a replacement for the real-sensor Q1 experiment.

The real-sensor Q1 experiment is maintained separately in the `q1_real_sensor` project/ZIP. Run its `real_data.py` from that folder after installing its requirements. Do not merge the two datasets or treat one as a substitute for the other.

## Tests

```bash
python -m pytest
```

Generated plots and CSV files are stored in `results/`.
