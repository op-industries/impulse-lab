"""
plot_timeseries.py

Plot pressure time-series data from one or more CSV files.
By default plots the raw pressure waveform (Pa). Use --impulse to plot
the cumulative pressure impulse (Pa-ms) instead.

Examples:
  py plot_timeseries.py 20260301,1,*
  py plot_timeseries.py --impulse 20260228,1,1 20260228,1,2
  py plot_timeseries.py --impulse --offset 0.02 20260301,1,*
"""

import argparse
import os

import numpy as np
import matplotlib.pyplot as plt

from utils import resolve_path_multi, load_csv_t_pa


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Plot pressure time-series (raw Pa or cumulative impulse Pa-ms)."
    )
    ap.add_argument(
        "paths",
        nargs="+",
        help="One or more CSV paths or shorthands (e.g. 20260228,1,2). Use * for trial to include all trials in a run.",
    )
    ap.add_argument(
        "--impulse",
        action="store_true",
        help="Plot cumulative pressure impulse (Pa-ms) instead of raw pressure",
    )
    ap.add_argument(
        "--rate",
        type=float,
        default=None,
        help="Sample rate in Hz (used to compute dt for impulse). If omitted, deduced from the CSV time column.",
    )
    ap.add_argument(
        "--offset",
        type=float,
        default=0.0,
        help="DC offset in Pa to subtract from raw pressure (default 0)",
    )
    ap.add_argument(
        "--padding",
        type=str,
        default=None,
        help="Comma-separated time shifts (seconds) to apply to each trace. "
             "Positive shifts right, negative shifts left. "
             "E.g. --padding 0,0.001,-0.0005",
    )
    args = ap.parse_args()

    resolved: list[str] = []
    for spec in args.paths:
        resolved.extend(resolve_path_multi(spec))

    shifts: list[float] = []
    if args.padding is not None:
        shifts = [float(s) for s in args.padding.split(",")]
        if len(shifts) == 1:
            shifts = shifts * len(resolved)
        elif len(shifts) != len(resolved):
            raise SystemExit(
                f"--padding has {len(shifts)} values but there are {len(resolved)} traces"
            )
    else:
        shifts = [0.0] * len(resolved)

    plt.figure()

    for path, shift in zip(resolved, shifts):
        t, pa, fs = load_csv_t_pa(path)
        name = os.path.basename(path)

        if args.rate is not None:
            dt = 1.0 / args.rate
        else:
            dt = 1.0 / fs
            if args.impulse:
                print(f"{name}: deduced sample rate = {fs:.1f} Hz")

        t = t + shift
        pa = pa - args.offset

        if args.impulse:
            y = np.cumsum(pa) * dt * 1000.0
            plt.plot(t, y, label=name)
        else:
            plt.plot(t, pa, label=name)

    plt.xlabel("Time (s)")
    if args.impulse:
        plt.ylabel("Impulse (Pa·ms)")
        plt.title("Pressure Impulse")
    else:
        plt.ylabel("Pressure (Pa)")
        plt.title("Pressure Waveform")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
