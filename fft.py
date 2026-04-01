"""
fft_pick_range_csv.py

Waveform -> SHIFT+click 2 points (start, end) -> FFT plot.
Close the waveform window without 2 points => FULL range.

CSV format expected: header "t_s,pa" then rows.

Examples:
  py fft.py --csv path/to/file.csv --db --fmax 20000
  py fft.py --csv 20260228,0,2 --db --fmax 20000
"""

import argparse
import os

import numpy as np
import matplotlib.pyplot as plt

from utils import (
    resolve_path,
    load_csv_t_pa,
    choose_range_shift_click,
    slice_by_time,
    mag_pa_to_db,
)


def compute_spectrum(x: np.ndarray, fs: float, window: str, remove_dc: bool):
    x = np.asarray(x, dtype=np.float64)
    if remove_dc:
        x = x - np.mean(x)

    n = x.size
    if n < 16:
        raise ValueError("Selected range too short for FFT")

    if window == "hann":
        w = np.hanning(n)
        cg = float(np.mean(w))
        x = x * w
    elif window == "rect":
        cg = 1.0
    else:
        raise ValueError("window must be 'hann' or 'rect'")

    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)

    mag = np.abs(X) / n / cg
    if mag.size > 2:
        mag[1:-1] *= 2.0
    elif mag.size == 2:
        mag[1] *= 2.0

    return freqs, mag


def main() -> int:
    ap = argparse.ArgumentParser(description="Plot waveform, SHIFT+click FFT region, then plot FFT (CSV t_s,pa).")
    ap.add_argument("--csv", required=True, help="Path to CSV file or shorthand (e.g. 20260228,0,2)")
    ap.add_argument("--window", choices=["hann", "rect"], default="hann", help="FFT window (default hann)")
    ap.add_argument("--remove-dc", action="store_true", help="Subtract mean before FFT")
    ap.add_argument("--db", action="store_true", help="Plot magnitude as dB re 20uPa")
    ap.add_argument("--fmax", type=float, default=None, help="Max frequency to display (Hz)")
    args = ap.parse_args()

    path = resolve_path(args.csv)
    t, pa, fs = load_csv_t_pa(path)
    name = os.path.basename(path)

    picked = choose_range_shift_click(t, pa, title=f"Waveform: {name}")

    if picked is None:
        t_sel, pa_sel = t, pa
        region_desc = "FULL range"
    else:
        t0, t1 = picked
        t_sel, pa_sel = slice_by_time(t, pa, t0, t1)
        region_desc = f"{t_sel[0]:.6f}s to {t_sel[-1]:.6f}s"

    freqs, mag_pa = compute_spectrum(pa_sel, fs, args.window, bool(args.remove_dc))

    if args.fmax is not None:
        mask = freqs <= float(args.fmax)
        freqs = freqs[mask]
        mag_pa = mag_pa[mask]

    plt.figure()
    if args.db:
        plt.plot(freqs, mag_pa_to_db(mag_pa))
        plt.ylabel("Magnitude (dB re 20 µPa)")
    else:
        plt.plot(freqs, mag_pa)
        plt.ylabel("Magnitude (Pa)")

    plt.xlabel("Frequency (Hz)")
    plt.title(f"FFT: {name} | {region_desc} | fs={fs:.1f} Hz | window={args.window}")
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
