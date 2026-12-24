# Wrist Heart-Rate Monitor


## Question 2 — Error investigation and fix

Run:

```bash
python q1.py
```

The test uses the 600-second simulated recording. The fix changes motion subtraction from 100% to 50%; cadence-overlap tolerance is 5.5 BPM.

### Q2(a) — Plot

`results/q2_true_estimated_step_rate_540_600.png`

This graph shows true heart rate, estimated heart rate and step rate from 540–600 seconds.

### Q2(b) — Second 583

Diagnostic window: 575–583 seconds (8 seconds). True HR: 102.56 BPM. Final estimated HR: 106.93 BPM. Absolute error: 4.38 BPM. Final flag: **Degraded**.

| Stage | Estimated HR (BPM) | Confidence | Error (BPM) |
|---|---:|---:|---:|
| Raw PPG | 105.47 | 0.8538 | 2.91 |
| Gap filling | 105.47 | 0.8538 | 2.91 |
| Band-pass | 105.47 | 0.9303 | 2.91 |
| Light removal | 105.47 | 0.9163 | 2.91 |
| Motion removal | 106.93 | 0.8550 | 4.38 |

The error is present in the raw signal; motion removal increases it from 2.91 to 4.38 BPM. The cadence difference is 5.13 BPM, within the 5.5 BPM tolerance, so the flag is degraded.

Diagnostic graph: `results/q2b_second_583_signal_trace.png`

### Q2(c) — Fix

The tested fix is 50% motion subtraction. The before/after comparison is saved in `results/q2_fix_before_after_540_600.png`.

Final pipeline result:

| MAE | Good | Degraded | No data |
|---:|---:|---:|---:|
| 1.53 BPM | 83.8% | 6.2% | 10.0% |

## Question 3 — Parameter sensitivity

Run:

```bash
python q3.py
```

Each setting was tested on seeds 0–4, changing one parameter at a time. Q2 motion subtraction remained at 50%.

**Baseline:** 8-second window; filter band 0.7–3.5 Hz; flat-line threshold 0.02; no-data fraction 0.4; confidence 0.45; cadence tolerance 5 BPM; saturation 20.

### Five-seed parameter map

| Parameter / setting | MAE (BPM) | Good (%) | Degraded (%) | No data (%) | MAE vs baseline seeds |
|---|---:|---:|---:|---:|---|
| Baseline | 1.542 | 84.7 | 5.3 | 10.0 | Reference |
| Window: 4 s | 1.756 | 82.6 | 8.8 | 8.7 | 5 worse |
| Window: 16 s | 2.649 | 78.3 | 9.4 | 12.3 | 5 worse |
| Filter: 0.35–1.75 Hz | 48.851 | 39.6 | 50.4 | 10.0 | 5 worse |
| Filter: 1.4–7.0 Hz | 20.818 | 82.8 | 7.2 | 10.0 | 5 worse |
| Flat threshold: 0.01 | 1.542 | 84.7 | 5.3 | 10.0 | 5 unchanged |
| Flat threshold: 0.04 | 1.542 | 84.7 | 5.3 | 10.0 | 5 unchanged |
| Saturation: 10 | 1.542 | 84.7 | 5.3 | 10.0 | 5 unchanged |
| Saturation: 40 | 1.542 | 84.7 | 5.3 | 10.0 | 5 unchanged |
| No-data fraction: 0.2 | 1.522 | 84.7 | 3.3 | 12.0 | 5 better |
| No-data fraction: 0.8 | 1.630 | 84.7 | 7.0 | 8.3 | 5 worse |
| No-data fraction: 0.04 (10× lower) | 1.528 | 84.7 | 2.0 | 13.3 | 3 better, 2 worse |
| No-data fraction: 4.0 (10× higher) | 1.696 | 84.7 | 7.3 | 8.0 | 5 worse |
| Confidence: 0.225 | 1.542 | 84.8 | 5.2 | 10.0 | 5 unchanged |
| Confidence: 0.9 | 1.555 | 17.0 | 73.0 | 10.0 | 1 better, 4 worse |
| Confidence: 0.045 (10× lower) | 1.542 | 84.8 | 5.2 | 10.0 | 5 unchanged |
| Confidence: 4.5 (10× higher) | 1.549 | 0.0 | 90.0 | 10.0 | 3 better, 2 worse |
| Cadence: 2.5 BPM | 1.542 | 85.6 | 4.4 | 10.0 | 3 better, 1 worse, 1 same |
| Cadence: 10 BPM | 1.537 | 74.0 | 16.0 | 10.0 | 3 better, 1 worse, 1 same |
| Cadence: 0.5 BPM (10× lower) | 1.541 | 86.5 | 3.5 | 10.0 | 5 better |
| Cadence: 50 BPM (10× higher) | 1.557 | 39.1 | 50.9 | 10.0 | 5 worse |

### Short explanation of changes

- **Window:** Short windows are less stable; long windows can lag behind changing heart rate.
- **Filter band:** The narrower band removes valid heart-rate frequencies; the wider band admits more noise.
- **Flat-line threshold:** No change because simulated contact-loss sections are flat.
- **Saturation:** No change because the simulator does not generate saturated readings.
- **No-data fraction:** Lower thresholds reject more windows; 4.0 is outside the valid 0–1 fraction range.
- **Confidence:** Higher thresholds reject more estimates; 4.5 is impossible because confidence is between 0 and 1.
- **Cadence tolerance:** A wider tolerance marks more estimates close to step rate as degraded.

Q3 CSV files:
- `results/q3_parameter_sweep_summary.csv`
- `results/q3_parameter_sweep_per_seed.csv`

## Question 4 — Confidence threshold

Run:

```bash
python q4.py
```

Confidence measures how concentrated the signal's frequency power is around the selected FFT peak.

| Confidence threshold | MAE (BPM) | Good (%) | Degraded (%) | No data (%) |
|---:|---:|---:|---:|---:|
| 0.20 | 1.54 | 84.8 | 5.2 | 10.0 |
| 0.45 | 1.54 | 84.7 | 5.3 | 10.0 |
| 0.90 | 1.55 | 17.0 | 73.0 | 10.0 |

A higher confidence threshold rejects more estimates, increasing the degraded percentage.

Q4 results are saved in `results/q4_confidence_summary.csv`, `results/q4_confidence_per_seed.csv` and `results/q4_confidence_thresholds.png`.

## Question 5 — System architecture for 50 soldiers

Each soldier wears a device with PPG and accelerometer sensors. The device processes the signals locally using **edge computing** and temporarily stores readings before sending them through **IoT communication** to the cloud.

| Stage | What happens |
|---|---|
| Wearable device | Collects PPG and accelerometer signals |
| Edge computing | Calculates heart rate and signal quality locally |
| Local storage | Saves timestamped readings if the network is unavailable |
| IoT communication | Sends stored readings when the connection returns |
| Cloud server | Receives and stores records for all 50 devices |
| CloudWatch / dashboard | Monitors system status and displays each soldier's latest reading |

**Network issue:** During a 10-second outage, readings remain in local storage. When the connection returns, the device uploads the stored readings to the cloud. The dashboard shows when a device is offline or its last reading is old.

## Question 1

Question 1 uses a separate real-sensor dataset and experiment. Keep its code, results and report section separate from the simulated Q2–Q4 experiments.

## Useful commands

```bash
python q2.py
python q3.py
python q4.py
python -m pytest
```

Plots and CSV results are saved in the `results/` folder.
