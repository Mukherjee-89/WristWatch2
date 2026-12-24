"""Q1 simulator diagnostic: compare flags without and with accelerometer cadence."""
from pathlib import Path
import csv
import numpy as np
import quality_check
import motion_removal
from simulator import simulate, PHASES
from preprocessing import FS, align_accelerometer
from motion_removal import step_rate_from_acc
from main import run_pipeline

SEED = 1
motion_removal.MOTION_SUBTRACTION = 0.5  # Hold the corrected Q2 setting fixed.
quality_check.CADENCE_OVERLAP_BPM = 5.0   # Use the original 5 BPM rule.

data = simulate(seed=SEED)
acc = align_accelerometer(data["acc"], len(data["ppg"]))
cadence = step_rate_from_acc(acc, window_s=8)

hr_without, flags_without = run_pipeline(data["ppg"], data["acc"], data["ambient"], None)
hr_with, flags_with = run_pipeline(data["ppg"], data["acc"], data["ambient"], cadence)

changed = np.flatnonzero(flags_without != flags_with)
good_to_degraded = np.flatnonzero((flags_without == "good") & (flags_with == "degraded"))
valid_pairs = overlap_pairs = good_overlap_pairs = 0
rows = []

for sec in range(len(flags_with)):
    if not np.isfinite(hr_with[sec]):
        continue
    start = max(0, (sec - 1) * FS)
    end = sec * FS
    cv = cadence[start:end]
    cv = cv[np.isfinite(cv)]
    if not cv.size:
        continue
    valid_pairs += 1
    step = float(cv.mean())
    difference = abs(float(hr_with[sec]) - step)
    if difference <= quality_check.CADENCE_OVERLAP_BPM:
        overlap_pairs += 1
        if flags_without[sec] == "good":
            good_overlap_pairs += 1
    if flags_without[sec] != flags_with[sec]:
        rows.append({
            "second": sec,
            "hr_bpm": float(hr_with[sec]),
            "step_rate_bpm": step,
            "difference_bpm": difference,
            "flag_without_cadence": flags_without[sec],
            "flag_with_cadence": flags_with[sec],
        })

out = Path(__file__).parent / "results"
out.mkdir(exist_ok=True)
with (out / "q1_simulator_cadence_changed_seconds.csv").open("w", newline="", encoding="utf-8") as f:
    fields = ["second", "hr_bpm", "step_rate_bpm", "difference_bpm", "flag_without_cadence", "flag_with_cadence"]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print(f"Simulator seed: {SEED}")
print(f"Cadence tolerance: {quality_check.CADENCE_OVERLAP_BPM:.1f} BPM")
print("Cadence source: accelerometer-derived, using step_rate_from_acc()")
print(f"Valid HR/cadence pairs: {valid_pairs}")
print(f"Pairs within tolerance: {overlap_pairs}")
print(f"Previously-good pairs within tolerance: {good_overlap_pairs}")
print(f"Changed flags: {len(changed)}")
print(f"Good -> degraded: {len(good_to_degraded)}")
print("Changed seconds:", ", ".join(map(str, changed.tolist())) or "none")

print("\nPHASE-WISE FLAGS: WITHOUT CADENCE -> WITH ACCELEROMETER CADENCE")
print(f"{'Phase':10} {'Flag':10} {'Without':>8} {'With':>8} {'Changed':>9}")
for name, start, end, *_ in PHASES:
    before, after = flags_without[start:end], flags_with[start:end]
    for label in ("good", "degraded", "no data"):
        n_before = int(np.sum(before == label))
        n_after = int(np.sum(after == label))
        delta = n_after - n_before
        print(f"{name:10} {label:10} {n_before:8d} {n_after:8d} {delta:9d}")
    print(f"{'':10} {'seconds changed':10} {'':>8} {'':>8} {int(np.sum(before != after)):9d}")

if 583 < len(hr_with) and np.isfinite(hr_with[583]):
    s = cadence[582 * FS:583 * FS]
    s = s[np.isfinite(s)]
    if s.size:
        step = float(s.mean())
        diff = abs(float(hr_with[583]) - step)
        print(f"\nSecond 583: HR={hr_with[583]:.2f}, cadence={step:.2f}, difference={diff:.2f} BPM")
        print(f"At 5.0 BPM: {'triggers' if diff <= 5.0 else 'does not trigger'}")

print("\nInterpretation: the cadence rule only downgrades a second that was GOOD before the rule, has a valid cadence estimate, and differs from cadence by <= 5 BPM.")
print("Detailed changed-second values: results/q1_simulator_cadence_changed_seconds.csv")
