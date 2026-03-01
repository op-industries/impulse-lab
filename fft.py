"""
fft_pick_range_csv.py

Waveform -> SHIFT+click 2 points (start, end) -> FFT plot.
Close the waveform window without 2 points => FULL range.

CSV format expected: header "t_s,pa" then rows.

Examples:
  py fft_pick_range_csv.py --csv "captures\\run_...\\csvs\\*.csv" --db --fmax 20000
"""

import argparse
import glob
import os
from typing import List, Tuple, Optional

import numpy as np
import matplotlib.pyplot as plt

P0_PA = 20e-6  # 20 µPa reference


def iter_files(pattern_or_path: str) -> List[str]:
    if any(ch in pattern_or_path for ch in ["*", "?", "["]):
        return sorted(glob.glob(pattern_or_path))
    if os.path.exists(pattern_or_path):
        return [pattern_or_path]
    return []


def load_csv_t_pa(path: str) -> Tuple[np.ndarray, np.ndarray, float]:
    arr = np.loadtxt(path, delimiter=",", skiprows=1)
    if arr.ndim != 2 or arr.shape[1] < 2:
        raise ValueError(f"CSV format not recognized (need columns t_s,pa): {path}")

    t = arr[:, 0].astype(np.float64, copy=False)
    pa = arr[:, 1].astype(np.float64, copy=False)

    if t.size < 4:
        raise ValueError(f"Not enough samples: {path}")

    dt = float(np.median(np.diff(t)))
    if dt <= 0:
        raise ValueError(f"Bad/unsorted time axis: {path}")

    fs = 1.0 / dt
    return t, pa, fs


def choose_range_shift_click(t: np.ndarray, y: np.ndarray, title: str) -> Optional[Tuple[float, float]]:
    """
    Use SHIFT + left click to set start/end times.
    Returns (t0, t1) if 2 points selected. Returns None if window closed first.

    This avoids accidental selection when the user clicks-and-drags to zoom.
    """
    fig, ax = plt.subplots()
    ax.plot(t, y, marker='.', markersize=2, linewidth=1)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Pressure (Pa)")
    ax.set_title(
        title
        + "\nZoom/pan freely. SHIFT+LeftClick = select START/END (2 points). Close window = FULL range."
    )
    ax.grid(True)
    fig.tight_layout()

    picked: List[float] = []
    vlines = []

    def on_click(event):
        # Must click inside axes
        if event.inaxes != ax:
            return

        # Only accept SHIFT + left mouse button
        # event.key includes modifier; on many backends it will be "shift"
        if event.button != 1:
            return
        if event.key != "shift":
            return

        if event.xdata is None:
            return

        picked.append(float(event.xdata))

        # Visual feedback: vertical line where you clicked
        ln = ax.axvline(picked[-1], linestyle="--")
        vlines.append(ln)
        fig.canvas.draw_idle()

        # If we have 2 points, close automatically
        if len(picked) >= 2:
            plt.close(fig)

    cid = fig.canvas.mpl_connect("button_press_event", on_click)

    try:
        plt.show()  # blocks until closed
    finally:
        try:
            fig.canvas.mpl_disconnect(cid)
        except Exception:
            pass

    if len(picked) < 2:
        return None

    t0 = min(picked[0], picked[1])
    t1 = max(picked[0], picked[1])
    return t0, t1


def slice_by_time(t: np.ndarray, y: np.ndarray, t0: float, t1: float) -> Tuple[np.ndarray, np.ndarray]:
    t0 = max(t0, float(t[0]))
    t1 = min(t1, float(t[-1]))
    if t1 <= t0:
        raise ValueError("Invalid selected time range")

    i0 = int(np.searchsorted(t, t0, side="left"))
    i1 = int(np.searchsorted(t, t1, side="right"))
    i0 = max(0, min(i0, t.size - 2))
    i1 = max(i0 + 2, min(i1, t.size))
    return t[i0:i1], y[i0:i1]


def compute_spectrum(x: np.ndarray, fs: float, window: str, remove_dc: bool) -> Tuple[np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=np.float64)
    if remove_dc:
        x = x - np.mean(x)

    n = x.size
    if n < 16:
        raise ValueError("Selected range too short for FFT")

    if window == "hann":
        w = np.hanning(n)
        cg = float(np.mean(w))  # coherent gain for amplitude correction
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


def mag_pa_to_db(mag_pa: np.ndarray) -> np.ndarray:
    eps = 1e-30
    return 20.0 * np.log10(np.maximum(mag_pa, eps) / P0_PA)


def main() -> int:
    ap = argparse.ArgumentParser(description="Plot waveform, SHIFT+click FFT region, then plot FFT (CSV t_s,pa).")
    ap.add_argument("--csv", required=True, help="Path or glob to CSV file(s) containing t_s,pa")
    ap.add_argument("--window", choices=["hann", "rect"], default="hann", help="FFT window (default hann)")
    ap.add_argument("--remove-dc", action="store_true", help="Subtract mean before FFT")
    ap.add_argument("--db", action="store_true", help="Plot magnitude as dB re 20uPa")
    ap.add_argument("--fmax", type=float, default=None, help="Max frequency to display (Hz)")
    args = ap.parse_args()

    paths = iter_files(args.csv)
    if not paths:
        raise SystemExit("No CSV files matched.")

    for path in paths:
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
