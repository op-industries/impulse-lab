"""
fft_pick_range_csv.py

Waveform -> SHIFT+click 2 points (start, end) -> FFT plot.
Close the waveform window without 2 points => FULL range.

CSV format expected: header "t_s,pa" then rows.

Examples:
  py fft_v2.py --csv path/to/file.csv --db --fmax 20000
  py fft_v2.py --csv 20260228,0,2 --db --fmax 20000

New:
  --mic pcb_378c01_lowercurve_flatten
    Applies a piecewise grazing-incidence correction derived from the PCB 378C01
    datasheet "lower curve" (pressure/actuator response), by multiplying FFT bins
    by 10^(C(f)/20), where C(f) = -L(f).
    Also plots corrected time-domain waveform after inverse FFT.
"""

import argparse
import os
from dataclasses import dataclass
from typing import Tuple, Optional, Protocol

import numpy as np
import matplotlib.pyplot as plt

from utils import (
    P0_PA,
    resolve_path,
    load_csv_t_pa,
    choose_range_shift_click,
    slice_by_time,
    mag_pa_to_db,
)


def _coherent_gain_for_window(w: np.ndarray) -> float:
    return float(np.mean(w))


def _make_window(n: int, window: str) -> Tuple[np.ndarray, float]:
    if window == "hann":
        w = np.hanning(n)
        cg = _coherent_gain_for_window(w)
        return w, cg
    if window == "rect":
        w = np.ones(n, dtype=np.float64)
        return w, 1.0
    raise ValueError("window must be 'hann' or 'rect'")


def _one_sided_mag_from_rfft(X: np.ndarray, n: int, cg: float) -> np.ndarray:
    mag = np.abs(X) / float(n) / float(cg)
    if mag.size > 2:
        mag[1:-1] *= 2.0
    elif mag.size == 2:
        mag[1] *= 2.0
    return mag


@dataclass(frozen=True)
class FFTResult:
    freqs: np.ndarray
    X: np.ndarray
    fs: float
    n: int
    window: str
    coherent_gain: float
    remove_dc: bool
    dc_value: float
    x_windowed: np.ndarray


def compute_fft(x: np.ndarray, fs: float, window: str, remove_dc: bool) -> FFTResult:
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    if n < 16:
        raise ValueError("Selected range too short for FFT")

    dc_value = float(np.mean(x)) if remove_dc else 0.0
    x0 = x - dc_value if remove_dc else x

    w, cg = _make_window(n, window)
    xw = x0 * w

    X = np.fft.rfft(xw)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)

    return FFTResult(
        freqs=freqs,
        X=X,
        fs=float(fs),
        n=int(n),
        window=window,
        coherent_gain=float(cg),
        remove_dc=bool(remove_dc),
        dc_value=dc_value,
        x_windowed=xw,
    )


class MicCorrection(Protocol):
    name: str

    def correction_db(self, freqs_hz: np.ndarray) -> np.ndarray:
        """Return dB to ADD to the spectrum (i.e., correction), per frequency bin."""


@dataclass(frozen=True)
class NoMicCorrection:
    name: str = "none"

    def correction_db(self, freqs_hz: np.ndarray) -> np.ndarray:
        return np.zeros_like(freqs_hz, dtype=np.float64)


@dataclass(frozen=True)
class PCB378C01LowerCurveFlatten(MicCorrection):
    """
    Piecewise correction:
      - f <= 1000 Hz: correction = 0 dB
      - 1000 < f <= 100000 Hz: lower curve L(f) from polynomial (dB), correction C(f) = -L(f)
      - f > 100000 Hz: lower curve = -4.58 dB, correction = +4.58 dB

    Polynomial returns the LOWER curve value (in dB) vs frequency in Hz:
      L(x) = 3.32E-03 + -1.59E-05x + -1.21E-08x^2 + 2.32E-13x^3
             + -3.02E-19x^4 + -1.71E-23x^5 + 8.72E-29x^6
    """

    name: str = "pcb_378c01_lowercurve_flatten"
    f0_hz: float = 1000.0
    f1_hz: float = 100000.0
    lower_db_above_f1: float = -4.58

    def _lower_curve_db_poly(self, f_hz: np.ndarray) -> np.ndarray:
        x = f_hz.astype(np.float64, copy=False)
        return (
            3.32e-03
            + x * (
                -1.59e-05
                + x * (
                    -1.21e-08
                    + x * (
                        2.32e-13
                        + x * (
                            -3.02e-19
                            + x * (
                                -1.71e-23
                                + x * (8.72e-29)
                            )
                        )
                    )
                )
            )
        )

    def correction_db(self, freqs_hz: np.ndarray) -> np.ndarray:
        f = np.asarray(freqs_hz, dtype=np.float64)
        c = np.zeros_like(f, dtype=np.float64)

        mid = (f > self.f0_hz) & (f <= self.f1_hz)
        hi = f > self.f1_hz

        if np.any(mid):
            L = self._lower_curve_db_poly(f[mid])
            c[mid] = -L

        if np.any(hi):
            c[hi] = -float(self.lower_db_above_f1)

        if c.size > 0 and f[0] == 0.0:
            c[0] = 0.0

        return c


def mic_from_name(name: str) -> MicCorrection:
    name = (name or "none").strip().lower()
    if name in ("none", "off", "no"):
        return NoMicCorrection()
    if name in ("pcb_378c01_lowercurve_flatten", "pcb378c01_lowercurve_flatten", "378c01"):
        return PCB378C01LowerCurveFlatten()
    raise ValueError(f"Unknown mic correction: {name}")


def apply_mic_correction_to_rfft_bins(
    X: np.ndarray, freqs: np.ndarray, mic: MicCorrection
) -> Tuple[np.ndarray, np.ndarray]:
    corr_db = mic.correction_db(freqs)
    gain = 10.0 ** (corr_db / 20.0)
    X_corr = X * gain
    return X_corr, corr_db


def plot_corrected_time_domain(
    t: np.ndarray, x_orig: np.ndarray, x_corr: np.ndarray, title: str
) -> None:
    plt.figure()
    plt.plot(t, x_orig, label="Original (selected)", linewidth=1, marker='.', markersize=4)
    plt.plot(t, x_corr, label="Corrected (iFFT after mic corr)", linewidth=1)
    plt.xlabel("Time (s)")
    plt.ylabel("Pressure (Pa)")
    plt.title(title)
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()


def main() -> int:
    ap = argparse.ArgumentParser(description="Plot waveform, SHIFT+click FFT region, then plot FFT (CSV t_s,pa).")
    ap.add_argument("--csv", required=True, help="Path to CSV file or shorthand (e.g. 20260228,0,2)")
    ap.add_argument("--window", choices=["hann", "rect"], default="hann", help="FFT window (default hann)")
    ap.add_argument("--remove-dc", action="store_true", help="Subtract mean before FFT")
    ap.add_argument("--db", action="store_true", help="Plot magnitude as dB re 20uPa")
    ap.add_argument("--fmax", type=float, default=None, help="Max frequency to display (Hz)")
    ap.add_argument(
        "--mic",
        default="none",
        help="Mic correction to apply (default none). Options: none, pcb_378c01_lowercurve_flatten",
    )
    args = ap.parse_args()

    path = resolve_path(args.csv)
    mic = mic_from_name(args.mic)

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

    fftres = compute_fft(pa_sel, fs, args.window, bool(args.remove_dc))

    freqs = fftres.freqs
    X_use = fftres.X

    mic_desc = "mic=none"
    corr_db_used: Optional[np.ndarray] = None

    if mic.name != "none":
        X_use, corr_db_used = apply_mic_correction_to_rfft_bins(X_use, freqs, mic)
        mic_desc = f"mic={mic.name}"

        x_corr = np.fft.irfft(X_use, n=fftres.n)
        x_orig = fftres.x_windowed

        plot_corrected_time_domain(
            t_sel,
            x_orig,
            x_corr,
            title=f"Time-domain (windowed): {name} | {region_desc} | {mic_desc} | window={fftres.window}",
        )

    mag_pa = _one_sided_mag_from_rfft(X_use.copy(), fftres.n, fftres.coherent_gain)

    if args.fmax is not None:
        mask = freqs <= float(args.fmax)
        freqs_plot = freqs[mask]
        mag_plot = mag_pa[mask]
    else:
        freqs_plot = freqs
        mag_plot = mag_pa

    plt.figure()
    if args.db:
        plt.plot(freqs_plot, mag_pa_to_db(mag_plot))
        plt.ylabel("Magnitude (dB re 20 µPa)")
    else:
        plt.plot(freqs_plot, mag_plot)
        plt.ylabel("Magnitude (Pa)")

    plt.xlabel("Frequency (Hz)")
    plt.title(
        f"FFT: {name} | {region_desc} | fs={fs:.1f} Hz | window={args.window} | {mic_desc}"
    )
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
