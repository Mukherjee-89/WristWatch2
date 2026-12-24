"""Question 3: one-at-a-time sensitivity sweep on simulator seeds 0-4."""
from pathlib import Path
import csv
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import preprocessing
import heart_rate
import quality_check
import motion_removal
from simulator import simulate
from preprocessing import FS, align_accelerometer
from main import run_pipeline

OUT = Path(__file__).parent / "results"
OUT.mkdir(exist_ok=True)

# Q3 baselines come directly from the assignment brief.
BASE = {
    "window_s": 8,
    "band": (0.7, 3.5),
    "flat_threshold": 0.02,
    "no_data_fraction": 0.4,
    "min_confidence": 0.45,
    "cadence_tolerance": 5.0,
    "saturation": 20.0,
}

CASES = [
    ("Baseline", "8 s", None),
    ("Window", "4 s (half)", {"window_s": 4}),
    ("Window", "16 s (double)", {"window_s": 16}),
    ("Filter band", "0.35-1.75 Hz (half)", {"band": (0.35, 1.75)}),
    ("Filter band", "1.4-7.0 Hz (double)", {"band": (1.4, 7.0)}),
    ("Flat-line threshold", "0.01 (half)", {"flat_threshold": 0.01}),
    ("Flat-line threshold", "0.04 (double)", {"flat_threshold": 0.04}),
    ("SATURATION", "10 (half)", {"saturation": 10.0}),
    ("SATURATION", "40 (double)", {"saturation": 40.0}),
    ("No-data fraction", "0.2 (half)", {"no_data_fraction": 0.2}),
    ("No-data fraction", "0.8 (double)", {"no_data_fraction": 0.8}),
    ("No-data fraction", "0.04 (10x lower)", {"no_data_fraction": 0.04}),
    ("No-data fraction", "4.0 (10x; >100%)", {"no_data_fraction": 4.0}),
    ("MIN_CONFIDENCE", "0.225 (half)", {"min_confidence": 0.225}),
    ("MIN_CONFIDENCE", "0.9 (double)", {"min_confidence": 0.9}),
    ("MIN_CONFIDENCE", "0.045 (10x lower)", {"min_confidence": 0.045}),
    ("MIN_CONFIDENCE", "4.5 (10x; impossible)", {"min_confidence": 4.5}),
    ("Cadence tolerance", "2.5 BPM (half)", {"cadence_tolerance": 2.5}),
    ("Cadence tolerance", "10 BPM (double)", {"cadence_tolerance": 10.0}),
    ("Cadence tolerance", "0.5 BPM (10x lower)", {"cadence_tolerance": 0.5}),
    ("Cadence tolerance", "50 BPM (10x higher)", {"cadence_tolerance": 50.0}),
]

SEED_COUNT = int(os.environ.get("Q3_SEED_COUNT", "5"))
CHUNK = os.environ.get("Q3_CHUNK")
if CHUNK is not None:
    CHUNK = int(CHUNK)
    CASES = CASES[CHUNK * 5:(CHUNK + 1) * 5]


def configure(changes):
    cfg = BASE.copy()
    if changes:
        cfg.update(changes)

    # Reset every tested setting before each run: one parameter changes at a time.
    quality_check.FLAT_THRESHOLD = cfg["flat_threshold"]
    quality_check.NO_DATA_FRACTION = cfg["no_data_fraction"]
    quality_check.MIN_CONFIDENCE = cfg["min_confidence"]
    quality_check.CADENCE_OVERLAP_BPM = cfg["cadence_tolerance"]
    quality_check.SATURATION = cfg["saturation"]
    preprocessing.BAND = cfg["band"]
    heart_rate.BAND = cfg["band"]
    motion_removal.MOTION_SUBTRACTION = 0.5  # Hold the Q2 motion fix constant.
    return cfg


def run_one(seed, changes):
    cfg = configure(changes)
    data = simulate(seed=seed)
    acc = align_accelerometer(data["acc"], len(data["ppg"]))
    cadence = motion_removal.step_rate_from_acc(acc, window_s=8)

    hr, flags = run_pipeline(
        data["ppg"], data["acc"], data["ambient"], cadence,
        window_s=cfg["window_s"]
    )
    truth = data["true_hr"][np.arange(len(hr)) * FS]
    valid = np.isfinite(hr)
    mae = float(np.mean(np.abs(hr[valid] - truth[valid]))) if valid.any() else float("nan")

    return {
        "seed": seed,
        "mae": mae,
        "good_pct": 100 * float(np.mean(flags == "good")),
        "degraded_pct": 100 * float(np.mean(flags == "degraded")),
        "no_data_pct": 100 * float(np.mean(flags == "no data")),
    }


def worker(seed):
    results = []
    for parameter, setting, changes in CASES:
        result = run_one(seed, changes)
        result.update(parameter=parameter, setting=setting)
        results.append(result)
    return results


def seed_trend(subset, baseline_by_seed):
    """Describe whether MAE improves/worsens consistently against same-seed baseline."""
    deltas = [
        r["mae"] - baseline_by_seed[r["seed"]]
        for r in subset
        if r["seed"] in baseline_by_seed
    ]
    improved = sum(d < -1e-9 for d in deltas)
    worsened = sum(d > 1e-9 for d in deltas)
    unchanged = len(deltas) - improved - worsened

    if improved == len(deltas):
        return f"better {improved}/{len(deltas)}"
    if worsened == len(deltas):
        return f"worse {worsened}/{len(deltas)}"
    if unchanged == len(deltas):
        return f"same {unchanged}/{len(deltas)}"
    return f"MIXED ({improved} better, {worsened} worse)"


def main():
    workers = min(SEED_COUNT, os.cpu_count() or 1)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        per_seed = list(pool.map(worker, range(SEED_COUNT)))

    rows = [row for group in per_seed for row in group]
    case_order = {(p, s): i for i, (p, s, _) in enumerate(CASES)}
    rows.sort(key=lambda r: (case_order[(r["parameter"], r["setting"])], r["seed"]))

    suffix = "" if CHUNK is None else f"_chunk{CHUNK}"
    per_seed_path = OUT / f"q3_parameter_sweep_per_seed{suffix}.csv"
    summary_path = OUT / f"q3_parameter_sweep_summary{suffix}.csv"

    with per_seed_path.open("w", newline="", encoding="utf-8") as f:
        fields = ["parameter", "setting", "seed", "mae", "good_pct", "degraded_pct", "no_data_pct"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    baseline_rows = [r for r in rows if r["parameter"] == "Baseline"]
    baseline_by_seed = {r["seed"]: r["mae"] for r in baseline_rows}

    summary = []
    for parameter, setting, _ in CASES:
        subset = [r for r in rows if r["parameter"] == parameter and r["setting"] == setting]
        summary.append({
            "parameter": parameter,
            "setting": setting,
            "mae_mean": float(np.mean([r["mae"] for r in subset])),
            "good_mean": float(np.mean([r["good_pct"] for r in subset])),
            "degraded_mean": float(np.mean([r["degraded_pct"] for r in subset])),
            "no_data_mean": float(np.mean([r["no_data_pct"] for r in subset])),
            "mae_seed_trend": "reference" if parameter == "Baseline" else seed_trend(subset, baseline_by_seed),
        })

    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    print(f"\nQ3 PARAMETER SENSITIVITY — MEAN OF SEEDS 0–{SEED_COUNT - 1}")
    print("Q3 baseline: window 8 s | band 0.7–3.5 Hz | flat 0.02 | no-data 0.4")
    print("             confidence 0.45 | cadence 5 BPM | saturation 20 | Q2 motion subtraction 50%")
    print("\nOne parameter changes per row; all other parameters remain at baseline.")
    print(f"{'Parameter / setting':<42} {'MAE':>7} {'Good':>7} {'Degraded':>10} {'No data':>9}  {'MAE vs seeds':>20}")
    print("-" * 101)

    for r in summary:
        label = r["setting"] if r["parameter"] == "Baseline" else f"{r['parameter']}: {r['setting']}"
        print(f"{label:<42.42} {r['mae_mean']:>7.3f} {r['good_mean']:>6.1f}% "
              f"{r['degraded_mean']:>9.1f}% {r['no_data_mean']:>8.1f}%  {r['mae_seed_trend']:>20}")

    print("\nWHAT THE CHANGES MEAN")
    print("- Window: 4 s uses less signal and is less stable; 16 s smooths more but can lag during HR changes.")
    print("- Filter band: the narrower band excludes some valid HR frequencies; the wider band admits more noise.")
    print("- Flat-line threshold: no change because simulated contact-loss sections are exactly flat and both thresholds detect them.")
    print("- Saturation: no change because the simulator does not generate clipped/saturated PPG readings.")
    print("- No-data fraction: lower values reject more windows; 4.0 is above the possible 0–1 bad-sample fraction, so its fraction test is effectively disabled.")
    print("- MIN_CONFIDENCE: 0.9 rejects more estimates; 4.5 is impossible because confidence is a ratio bounded between 0 and 1.")
    print("- Cadence tolerance: a wider BPM band marks more cadence-overlapping estimates degraded; it changes flags more than the BPM estimates.")

    print("\nSeed consistency means whether MAE moves in the same direction as the baseline for each matching seed.")
    print(f"Detailed per-seed results: {per_seed_path}")
    print(f"Average results table:     {summary_path}")


if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()
    main()
