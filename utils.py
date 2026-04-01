import os
import re
from datetime import datetime
from typing import List, Tuple, Optional

import numpy as np
import matplotlib.pyplot as plt

P0_PA = 20e-6  # 20 µPa reference


def _parse_date(date_str: str) -> str:
    """Normalize a date string to YYYYMMDD. Supports YYYYMMDD, YYYY-MM-DD, MM/DD/YYYY, M/D/YYYY."""
    date_str = date_str.strip()

    if re.fullmatch(r"\d{8}", date_str):
        datetime.strptime(date_str, "%Y%m%d")
        return date_str

    for fmt, strp in [
        (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
        (r"\d{1,2}/\d{1,2}/\d{4}", "%m/%d/%Y"),
    ]:
        if re.fullmatch(fmt, date_str):
            return datetime.strptime(date_str, strp).strftime("%Y%m%d")

    raise ValueError(f"Unrecognized date format: {date_str!r}")


def resolve_path(spec: str, captures_dir: str = "captures") -> str:
    """Resolve a CSV path from either a direct path or a 'date,run,trial' shorthand.

    Shorthand format: date,run,trial  (1-indexed)
    Examples: 20260228,2,3  or  2026-02-28,1,1
    """
    spec = spec.strip()

    parts = spec.split(",")
    if len(parts) == 3:
        date_str, run_str, trial_str = parts
        try:
            date_norm = _parse_date(date_str)
            run_idx = int(run_str) - 1
            trial_idx = int(trial_str) - 1
        except (ValueError, IndexError):
            pass
        else:
            return _resolve_shorthand(date_norm, run_idx, trial_idx, captures_dir)

    if not os.path.exists(spec):
        raise FileNotFoundError(f"Path does not exist: {spec}")
    return os.path.abspath(spec)


def resolve_path_multi(spec: str, captures_dir: str = "captures") -> List[str]:
    """Like resolve_path, but supports '*' as the trial field (e.g. 20260228,2,*).
    Always returns a list of resolved paths."""
    spec = spec.strip()

    parts = spec.split(",")
    if len(parts) == 3:
        date_str, run_str, trial_str = parts
        try:
            date_norm = _parse_date(date_str)
            run_idx = int(run_str) - 1
        except (ValueError, IndexError):
            pass
        else:
            if trial_str.strip() == "*":
                return _resolve_shorthand_all_trials(date_norm, run_idx, captures_dir)
            try:
                trial_idx = int(trial_str) - 1
            except ValueError:
                pass
            else:
                return [_resolve_shorthand(date_norm, run_idx, trial_idx, captures_dir)]

    if not os.path.exists(spec):
        raise FileNotFoundError(f"Path does not exist: {spec}")
    return [os.path.abspath(spec)]


def _resolve_run_dir(date: str, run_idx: int, captures_dir: str) -> Tuple[str, str]:
    """Return (run_dir_name, csv_dir_path) for a given date and run index."""
    if not os.path.isdir(captures_dir):
        raise FileNotFoundError(f"Captures directory not found: {captures_dir}")

    prefix = f"run_{date}_"
    runs = sorted(
        d for d in os.listdir(captures_dir)
        if d.startswith(prefix) and os.path.isdir(os.path.join(captures_dir, d))
    )
    if not runs:
        raise FileNotFoundError(f"No runs found for date {date} in {captures_dir}")
    if run_idx < 0 or run_idx >= len(runs):
        raise IndexError(
            f"Run {run_idx + 1} out of range (1..{len(runs)}) for date {date}"
        )

    csv_dir = os.path.join(captures_dir, runs[run_idx], "csvs")
    if not os.path.isdir(csv_dir):
        raise FileNotFoundError(f"No csvs/ directory in run: {runs[run_idx]}")

    return runs[run_idx], csv_dir


def _resolve_shorthand_all_trials(date: str, run_idx: int, captures_dir: str) -> List[str]:
    run_name, csv_dir = _resolve_run_dir(date, run_idx, captures_dir)
    csvs = sorted(f for f in os.listdir(csv_dir) if f.endswith(".csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV files in {csv_dir}")
    return [os.path.abspath(os.path.join(csv_dir, f)) for f in csvs]


def _resolve_shorthand(date: str, run_idx: int, trial_idx: int, captures_dir: str) -> str:
    run_name, csv_dir = _resolve_run_dir(date, run_idx, captures_dir)

    csvs = sorted(f for f in os.listdir(csv_dir) if f.endswith(".csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV files in {csv_dir}")
    if trial_idx < 0 or trial_idx >= len(csvs):
        raise IndexError(
            f"Trial {trial_idx + 1} out of range (1..{len(csvs)}) in {run_name}"
        )

    return os.path.abspath(os.path.join(csv_dir, csvs[trial_idx]))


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


def choose_range_shift_click(
    t: np.ndarray, y: np.ndarray, title: str
) -> Optional[Tuple[float, float]]:
    """Show waveform, let user SHIFT+click two points to define a time range.
    Returns (t0, t1) or None if window closed without 2 picks."""
    fig, ax = plt.subplots()
    ax.plot(
        t,
        y,
        # marker=".",
        # markersize=2,
        linewidth=1,
        markerfacecolor="black",
        markeredgecolor="black",
    )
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
        if event.inaxes != ax:
            return
        if event.button != 1:
            return
        if event.key != "shift":
            return
        if event.xdata is None:
            return

        picked.append(float(event.xdata))
        ln = ax.axvline(picked[-1], linestyle="--")
        vlines.append(ln)
        fig.canvas.draw_idle()

        if len(picked) >= 2:
            plt.close(fig)

    cid = fig.canvas.mpl_connect("button_press_event", on_click)

    try:
        plt.show()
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


def slice_by_time(
    t: np.ndarray, y: np.ndarray, t0: float, t1: float
) -> Tuple[np.ndarray, np.ndarray]:
    t0 = max(t0, float(t[0]))
    t1 = min(t1, float(t[-1]))
    if t1 <= t0:
        raise ValueError("Invalid selected time range")

    i0 = int(np.searchsorted(t, t0, side="left"))
    i1 = int(np.searchsorted(t, t1, side="right"))
    i0 = max(0, min(i0, t.size - 2))
    i1 = max(i0 + 2, min(i1, t.size))
    return t[i0:i1], y[i0:i1]


def mag_pa_to_db(mag_pa: np.ndarray) -> np.ndarray:
    eps = 1e-30
    return 20.0 * np.log10(np.maximum(mag_pa, eps) / P0_PA)
