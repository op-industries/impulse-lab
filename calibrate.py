import argparse
import time
from dataclasses import dataclass
from typing import Tuple

import numpy as np
import nidaqmx
from nidaqmx.constants import AcquisitionType, TerminalConfiguration
import matplotlib.pyplot as plt

P0_PA = 20e-6  # 20 µPa reference


@dataclass
class FitResult:
    vrms: float
    vpk: float
    dc: float
    a_sin: float
    b_cos: float


def db_to_prms(db_spl: float) -> float:
    return P0_PA * (10.0 ** (db_spl / 20.0))


def read_finite_ai(
    physical_channel: str,
    fs: float,
    duration: float,
    terminal: str,
    vmin: float,
    vmax: float,
) -> np.ndarray:
    terminal_map = {
        "rse": TerminalConfiguration.RSE,
        "nrse": TerminalConfiguration.NRSE,
        "diff": TerminalConfiguration.DIFF,
    }
    terminal_config = terminal_map[terminal]
    n = max(1, int(round(fs * duration)))

    with nidaqmx.Task() as task:
        task.ai_channels.add_ai_voltage_chan(
            physical_channel=physical_channel,
            terminal_config=terminal_config,
            min_val=vmin,
            max_val=vmax,
        )
        task.timing.cfg_samp_clk_timing(
            rate=fs,
            sample_mode=AcquisitionType.FINITE,
            samps_per_chan=n,
        )
        data = task.read(number_of_samples_per_channel=n)

    return np.asarray(data, dtype=np.float64)


def estimate_freq_fft_band(x: np.ndarray, fs: float, f_lo: float, f_hi: float) -> float:
    """
    Estimate dominant tone frequency by rFFT peak in [f_lo, f_hi] Hz.
    Uses a Hann window + quadratic interpolation around the peak bin.
    Assumes x is roughly zero-mean (DC removed).
    """
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    if n < 64:
        raise ValueError("Not enough samples for FFT frequency estimate")

    # Window to reduce leakage
    w = np.hanning(n)
    xw = x * w

    X = np.fft.rfft(xw)
    mag = np.abs(X)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)

    band = (freqs >= f_lo) & (freqs <= f_hi)
    if not np.any(band):
        raise ValueError("FFT band contains no bins (check fs/duration)")

    mag_band = mag[band]
    idx_band0 = int(np.where(band)[0][0])
    k_rel = int(np.argmax(mag_band))
    k = idx_band0 + k_rel  # peak bin index in full spectrum

    # Quadratic interpolation using log-magnitude (more stable)
    # k must have neighbors
    if 1 <= k < (mag.size - 1):
        m1 = mag[k - 1]
        m0 = mag[k]
        p1 = mag[k + 1]

        # Guard against zeros
        m1 = max(m1, 1e-30)
        m0 = max(m0, 1e-30)
        p1 = max(p1, 1e-30)

        y1 = np.log(m1)
        y0 = np.log(m0)
        y2 = np.log(p1)

        denom = (y1 - 2.0 * y0 + y2)
        if abs(denom) > 1e-30:
            delta = 0.5 * (y1 - y2) / denom  # in bins, between -0.5..0.5 typically
            delta = float(np.clip(delta, -0.5, 0.5))
        else:
            delta = 0.0
    else:
        delta = 0.0

    f_est = (k + delta) * (fs / n)
    return float(f_est)


def sine_fit(volts: np.ndarray, fs: float, f0: float) -> FitResult:
    """
    Linear least squares fit:
      x(t) ≈ a*sin(wt) + b*cos(wt) + dc
    """
    n = volts.size
    t = np.arange(n, dtype=np.float64) / fs
    w = 2.0 * np.pi * f0

    s = np.sin(w * t)
    c = np.cos(w * t)
    ones = np.ones_like(t)

    X = np.column_stack([s, c, ones])
    coeffs, *_ = np.linalg.lstsq(X, volts, rcond=None)
    a, b, dc = coeffs

    vpk = float(np.hypot(a, b))
    vrms = float(vpk / np.sqrt(2.0))
    return FitResult(vrms=vrms, vpk=vpk, dc=float(dc), a_sin=float(a), b_cos=float(b))


def reconstruct_fit(t: np.ndarray, f0: float, fit: FitResult) -> np.ndarray:
    w = 2.0 * np.pi * f0
    return fit.a_sin * np.sin(w * t) + fit.b_cos * np.cos(w * t) + fit.dc


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x * x)))


def main() -> int:
    ap = argparse.ArgumentParser(description="CAL200 calibration: warmup, FFT frequency estimate, full-window fit, overlay plot.")

    ap.add_argument("--device", default="Dev1")
    ap.add_argument("--channel", default="ai0")
    ap.add_argument("--terminal", choices=["rse", "nrse", "diff"], default="nrse")
    ap.add_argument("--rate", type=float, default=48000.0)
    ap.add_argument("--warmup", type=float, default=2.0)
    ap.add_argument("--duration", type=float, default=2.0)
    ap.add_argument("--min-val", type=float, default=-10.0)
    ap.add_argument("--max-val", type=float, default=10.0)

    ap.add_argument("--mode-db", type=float, choices=[94.0, 114.0], required=True)
    ap.add_argument("--cert-offset-db", type=float, default=0.0)
    ap.add_argument("--ff-corr-db", type=float, default=-0.12)

    ap.add_argument("--fband-lo", type=float, default=900.0)
    ap.add_argument("--fband-hi", type=float, default=1100.0)
    ap.add_argument("--no-plot", action="store_true")

    args = ap.parse_args()

    fs = float(args.rate)
    if fs <= 0:
        raise ValueError("--rate must be > 0")
    if args.warmup < 0:
        raise ValueError("--warmup must be >= 0")
    if args.duration <= 0:
        raise ValueError("--duration must be > 0")
    if args.fband_lo <= 0 or args.fband_hi <= args.fband_lo:
        raise ValueError("Invalid frequency band")

    physical_channel = f"{args.device}/{args.channel}"

    level_db = float(args.mode_db) + float(args.cert_offset_db) + float(args.ff_corr_db)
    prms = db_to_prms(level_db)

    print(f"Config: {physical_channel} ({args.terminal.upper()}), fs={fs:.1f} Hz, range=[{args.min_val},{args.max_val}] V")
    print(f"Cal level: mode={args.mode_db:.2f} dB, cert={args.cert_offset_db:+.3f} dB, FF={args.ff_corr_db:+.3f} dB")
    print(f"Effective: {level_db:.3f} dB SPL => Prms={prms:.6e} Pa")
    print(f"Freq search band: [{args.fband_lo:.1f}, {args.fband_hi:.1f}] Hz")

    if args.warmup > 0:
        print(f"\nWarmup: capturing {args.warmup:.3f}s and discarding...")
        _ = read_finite_ai(
            physical_channel=physical_channel,
            fs=fs,
            duration=float(args.warmup),
            terminal=str(args.terminal),
            vmin=float(args.min_val),
            vmax=float(args.max_val),
        )
        print("Warmup done.")

    print(f"\nCalibration capture: {args.duration:.3f}s")
    print(f"START {time.strftime('%Y-%m-%d %H:%M:%S')}")
    raw = read_finite_ai(
        physical_channel=physical_channel,
        fs=fs,
        duration=float(args.duration),
        terminal=str(args.terminal),
        vmin=float(args.min_val),
        vmax=float(args.max_val),
    )
    print(f"STOP  {time.strftime('%Y-%m-%d %H:%M:%S')}")

    t = np.arange(raw.size, dtype=np.float64) / fs

    # DC estimate / remove
    vref_est = float(np.mean(raw))
    v_ac = raw - vref_est

    # Frequency estimate via FFT peak in band
    f_est = estimate_freq_fft_band(v_ac, fs, float(args.fband_lo), float(args.fband_hi))

    # Fit using estimated frequency, full capture
    fit = sine_fit(v_ac, fs, f_est)
    fit_curve = reconstruct_fit(t, f_est, fit)

    # Vrms over full capture
    v_rms_fit = fit.vrms
    v_rms_raw = rms(v_ac)

    v_per_pa_fit = v_rms_fit / prms
    v_per_pa_raw = v_rms_raw / prms

    print("\nDC estimate:")
    print(f"  vref_est (mean raw): {vref_est:+.9f} V")

    print("\nTone frequency estimate (FFT peak in band):")
    print(f"  f_est: {f_est:.4f} Hz")

    print("\nVrms (full capture, after DC removal):")
    print(f"  sine-fit Vrms: {v_rms_fit:.6e} V (Vpk={fit.vpk:.6e} V, dc_fit={fit.dc:+.3e} V)")
    print(f"  raw RMS  Vrms: {v_rms_raw:.6e} V")

    print("\nSensitivity (V/Pa):")
    print(f"  sine-fit based: {v_per_pa_fit:.6e} V/Pa")
    print(f"  raw-RMS  based: {v_per_pa_raw:.6e} V/Pa")

    if v_rms_raw > 0:
        extra = 100.0 * max(0.0, (v_rms_raw**2 - v_rms_fit**2) / (v_rms_raw**2))
        print(f"\nOut-of-tone energy estimate: ~{extra:.2f}% of RMS^2 not explained by fitted tone")

    if not args.no_plot:
        plt.figure()
        plt.plot(t, v_ac, label="Measured (DC removed)", linewidth=1.0)
        plt.plot(t, fit_curve, label=f"Fitted tone (f_est={f_est:.2f} Hz)", linewidth=1.0)
        plt.xlabel("Time (s)")
        plt.ylabel("Voltage (V)")
        plt.title(f"Calibration overlay (FULL capture) | {physical_channel}")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.show()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
