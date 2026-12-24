
"""Question 2 controlled experiment. Run with: python q2.py"""

import numpy as np  # Imports NumPy for working with numerical data and arrays.

from simulator import simulate  # Imports the function that generates simulated sensor data.

from preprocessing import FS, align_accelerometer, fill_gaps  # Imports sampling frequency, sensor alignment, and missing-data handling functions.

from motion_removal import clean_window, step_rate_from_acc  # Imports the function that removes movement-related noise from the PPG signal.

from heart_rate import estimate_hr  # Imports the function that calculates heart rate (BPM) and confidence.

from quality_check import bad_samples, is_no_data, quality_flag  # Imports functions that identify bad samples, check missing data, and judge signal quality.

from evaluation import (print_report, save_plots, save_q2_fix_comparison, print_second_table, save_csv,
                        print_bad_sensor_report, print_worst_error_report)  # Imports reporting and plotting functions.


WINDOW_S = 8  # Sets the processing window to 8 seconds. Each calculation uses 8 seconds of PPG data.


def run_pipeline(ppg, acc, ambient, step_rate=None, window_s=None):  # Defines the main function that processes sensor data and estimates heart rate.
    """One heart rate and quality flag for every second."""

    acc = align_accelerometer(acc, len(ppg))  # Aligns accelerometer data with PPG data so both have matching lengths.

    window_s = WINDOW_S if window_s is None else window_s  # Uses 8 seconds by default, unless a different window duration is provided.

    bad = bad_samples(ppg)  # Identifies bad or unreliable samples in the original PPG signal.

    n = len(ppg) // FS  # Calculates the total number of complete seconds in the PPG recording.

    hr, flags = np.full(n, np.nan), np.full(n, "no data", dtype=object)  # Creates two arrays: one for heart rates (initially NaN) and another for quality labels (initially no data).

    previous, untrusted = None, 0  # Previous stores the last trusted heart rate; untrusted counts consecutive seconds with results that are not good.

    for sec in range(window_s, n):  # Starts processing from second 8 and moves forward by 1 second each time.

        s = slice((sec - window_s) * FS, sec * FS)  # Selects the latest 8 seconds of data by calculating the starting and ending sample positions.

        if not is_no_data(bad[s]):  # Checks whether the selected 8-second window contains usable PPG data.

            cleaned = clean_window(fill_gaps(ppg[s], bad[s]), acc[s], ambient[s])  # Fills bad PPG samples and then removes motion-related noise using accelerometer and ambient-light data.

            hr[sec], confidence = estimate_hr(cleaned, previous)  # Estimates heart rate in BPM and calculates confidence using the cleaned signal and previous trusted estimate.

            cadence = None if step_rate is None else float(step_rate[(sec - 1) * FS:sec * FS].mean())  # If step-rate data exists, calculates its average for the latest 1 second; otherwise, keeps cadence as None.

            flags[sec] = quality_flag(bad[s], confidence, hr[sec], previous, cadence)  # Checks the signal quality using bad samples, confidence, current HR, previous HR, and cadence; stores the quality label.

        if flags[sec] == "good":  # Checks whether the current heart-rate estimate has good quality.

            previous, untrusted = hr[sec], 0  # Saves the current HR as the previous trusted value and resets the untrusted counter to zero.

        else:  # Runs when the current quality flag is not good (degraded or no data).

            untrusted += 1  # Increases the counter by one for each consecutive untrusted second.

            if untrusted > 10:  # Checks whether more than 10 consecutive seconds have been untrusted.

                previous = None  # Resets the previous trusted HR because the older estimate may no longer be reliable.

    return hr, flags  # Returns the heart-rate array and corresponding quality flags.


if __name__ == "__main__":
    from pathlib import Path
    import motion_removal

    data = simulate(seed=1)
    step_rate = step_rate_from_acc(align_accelerometer(data["acc"], len(data["ppg"])))

    # Q2: change only motion subtraction; cadence tolerance stays at 5.0 BPM.
    motion_removal.MOTION_SUBTRACTION = 1.0
    original_hr, original_flags = run_pipeline(
        data["ppg"], data["acc"], data["ambient"], step_rate
    )
    motion_removal.MOTION_SUBTRACTION = 0.5
    hr, flags = run_pipeline(data["ppg"], data["acc"], data["ambient"], step_rate)
    save_q2_fix_comparison(data, original_hr, hr)

    # Q2(c): quantify the intervention on the highlighted interval and the run.
    truth = data["true_hr"][np.arange(len(hr)) * FS]
    print("\nQUESTION 2(c) — CONTROLLED FIX COMPARISON")
    print("Only motion subtraction changes: 100% -> 50%; cadence tolerance stays 5.0 BPM.")
    print(f"{'Metric':32s} {'100% subtraction':>18s} {'50% subtraction':>18s}")
    print("-" * 72)
    comparison_rows = []
    intervals = [
        ("Whole recording", 0, len(hr), None),
        ("Highlighted seconds 575–584", 575, min(585, len(hr)), None),
        ("Outside highlighted interval", 0, len(hr), (575, min(585, len(hr)))),
    ]
    for label, a, b, excluded in intervals:
        row = {"interval": label}
        for fraction, estimate, quality in [
            (1.0, original_hr, original_flags),
            (0.5, hr, flags),
        ]:
            section = estimate[a:b].copy()
            actual = truth[a:b]
            quality_section = quality[a:b]
            if excluded is not None:
                lo, hi = excluded
                section[lo-a:hi-a] = np.nan
                quality_section = quality_section.copy()
                quality_section[lo-a:hi-a] = "excluded"
            valid_section = np.isfinite(section)
            mae_section = (float(np.mean(np.abs(section[valid_section] - actual[valid_section])))
                           if valid_section.any() else float("nan"))
            counts = {name: int(np.sum(quality_section == name))
                      for name in ("good", "degraded", "no data")}
            row[f"mae_{fraction:.1f}"] = mae_section
            for name, count in counts.items():
                row[f"{name.replace(' ', '_')}_{fraction:.1f}"] = count
            row[f"valid_estimates_{fraction:.1f}"] = int(valid_section.sum())
        comparison_rows.append(row)
        left = row["mae_1.0"]
        right = row["mae_0.5"]
        print(f"{label:32s} {left:18.2f} {right:18.2f}")
        print(f"  Flags at 100%: good={row['good_1.0']}, degraded={row['degraded_1.0']}, "
              f"no data={row['no_data_1.0']}; at 50%: good={row['good_0.5']}, "
              f"degraded={row['degraded_0.5']}, no data={row['no_data_0.5']}")

    import csv
    comparison_path = Path(__file__).parent / "results" / "q2_fix_comparison.csv"
    with comparison_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(comparison_rows[0]))
        writer.writeheader()
        writer.writerows(comparison_rows)
    print(f"Saved Q2(c) numerical comparison: {comparison_path}")
    print("The fix is judged by lower MAE on seconds 575–584 and by checking that "
          "whole-recording MAE does not worsen; it does not guarantee every "
          "second is relabelled degraded.")

    # Compact report: only the metrics needed to compare the pipeline.
    truth = data["true_hr"][np.arange(len(hr)) * FS]
    valid = np.isfinite(hr)
    mae = np.mean(np.abs(hr[valid] - truth[valid])) if valid.any() else float("nan")
    print("\nFINAL PIPELINE — Q2 FIX HELD CONSTANT FOR Q3/Q4")
    print(f"Motion subtraction: {motion_removal.MOTION_SUBTRACTION:.1f} (50%)")
    print(f"Cadence overlap tolerance: {__import__('quality_check').CADENCE_OVERLAP_BPM:.1f} BPM")
    print(f"MAE: {mae:.2f} BPM")
    for label in ("good", "degraded", "no data"):
        print(f"{label.title():9s}: {100*np.mean(flags == label):5.1f}%")

    data["measured_step_rate"] = step_rate
    save_plots(data, hr, flags)
    save_csv(hr, flags)
    # The requested compact package omits the separate flat-line/saturation diagnostic plot.
    bad_plot = Path(__file__).parent / "results" / "bad_sensor_detection.png"
    if bad_plot.exists():
        bad_plot.unlink()
