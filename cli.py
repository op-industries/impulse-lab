import argparse
import os
import time
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Tuple

import numpy as np
import nidaqmx
from nidaqmx.constants import AcquisitionType, TerminalConfiguration
import matplotlib.pyplot as plt
from scipy.io import wavfile

P0_PA = 20e-6  # 20 µPa reference for dB SPL


@dataclass
class EventCapture:
    index: int
    detected_wall_time: float
    trig_in_window: int
    window_volts: np.ndarray  # volts AFTER vref subtraction (float32)


def pa_to_db_spl(pa: np.ndarray) -> np.ndarray:
    eps = 1e-30
    return 20.0 * np.log10(np.maximum(np.abs(pa), eps) / P0_PA)


def make_output_dirs(base_out: str) -> Tuple[str, str, str]:
    os.makedirs(base_out, exist_ok=True)
    wav_dir = os.path.join(base_out, "wavs")
    csv_dir = os.path.join(base_out, "csvs")
    os.makedirs(wav_dir, exist_ok=True)
    os.makedirs(csv_dir, exist_ok=True)
    return base_out, wav_dir, csv_dir


def save_event_outputs(
    *,
    ev: EventCapture,
    rate: float,
    v_per_pa: float,
    wav_dir: str,
    csv_dir: str,
    prefix: str,
) -> Tuple[str, str, float]:
    """
    Writes:
      - WAV: float32 volts (AFTER vref subtraction)
      - CSV: time_s_relative_to_trigger, pascals
    Returns: (wav_path, csv_path, peak_db)
    """
    volts = ev.window_volts.astype(np.float64, copy=False)
    pa = volts / v_per_pa
    db = pa_to_db_spl(pa)
    peak_db = float(np.max(db))

    t = (np.arange(volts.size) - ev.trig_in_window) / rate

    stamp = datetime.fromtimestamp(ev.detected_wall_time).strftime("%Y%m%d_%H%M%S")
    base = f"{prefix}_evt{ev.index:04d}_{stamp}"
    wav_path = os.path.join(wav_dir, base + "_volts_f32.wav")
    csv_path = os.path.join(csv_dir, base + "_pa.csv")

    scaled_volts = ev.window_volts.astype(np.float32, copy=True)
    scaled_volts /= np.abs(np.max(scaled_volts))
    wavfile.write(wav_path, int(round(rate)), scaled_volts)

    out = np.column_stack([t, pa])
    np.savetxt(csv_path, out, delimiter=",", header="t_s,pa", comments="")

    return wav_path, csv_path, peak_db


def plot_event(
    *,
    ev: EventCapture,
    rate: float,
    v_per_pa: float,
    physical_channel: str,
) -> None:
    volts = ev.window_volts.astype(np.float64, copy=False)
    pa = volts / v_per_pa
    db = pa_to_db_spl(pa)
    peak_db = float(np.max(db))

    t = (np.arange(volts.size) - ev.trig_in_window) / rate

    plt.figure()
    plt.plot(t, volts)
    plt.scatter(t, volts, s=8)
    plt.axvline(0.0, linestyle="--")
    plt.xlabel("Time (s) relative to trigger")
    plt.ylabel("Voltage (V) (after vref subtraction)")
    plt.title(f"{physical_channel} | event {ev.index} | peak {peak_db:.2f} dB SPL")
    plt.grid(True)
    plt.tight_layout()
    plt.show()


def wait_for_enter(stop_event: threading.Event) -> None:
    try:
        input("\nPress Enter to stop capture and write/plot results...\n")
    except EOFError:
        return
    stop_event.set()


def sample_loop(
    *,
    task: nidaqmx.Task,
    buf_n: int,
    threshold_v: float,
    pre_n: int,
    post_n: int,
    rate: float,
    vref: float,
    stop_event: threading.Event,
    rearm_s: float,
    max_events: Optional[int],
    quiet: bool,
    v_per_pa: float
) -> List[EventCapture]:
    """
    Continuous acquisition:
    - Keep n-2, n-1, read n (each chunk is `buf_n` samples)
    - Trigger on |(Vraw - vref)| >= threshold_v in n-1
    - On trigger, copy pre+post window (after vref subtraction) into RAM and keep going
    - Rearm dead-time implemented as a sample countdown (no absolute sample indices)
    """
    events: List[EventCapture] = []

    rearm_samples = int(round(rearm_s * rate))
    rearm_remaining = 0  # countdown in samples

    def read_chunk() -> np.ndarray:
        raw = np.asarray(task.read(number_of_samples_per_channel=buf_n), dtype=np.float64)
        return raw - vref  # apply vref immediately

    # Prime two chunks (already vref-adjusted)
    chunk_nm2 = read_chunk()
    chunk_nm1 = read_chunk()

    while not stop_event.is_set():
        chunk_n = read_chunk()

        # handle rearm countdown (advance by one chunk per loop)
        if rearm_remaining > 0:
            rearm_remaining = max(0, rearm_remaining - buf_n)
        else:
            mask = np.abs(chunk_nm1) >= threshold_v
            if np.any(mask):
                hit_idx = int(np.argmax(mask))  # first exceed in n-1

                triple = np.concatenate([chunk_nm2, chunk_nm1, chunk_n])
                trig_global = buf_n + hit_idx  # trigger sample index inside triple

                start = trig_global - pre_n
                stop = trig_global + post_n
                start = max(start, 0)
                stop = min(stop, triple.size - 1)

                window_volts = triple[start:stop + 1].astype(np.float32, copy=True)
                trig_in_window = trig_global - start

                ev = EventCapture(
                    index=len(events) + 1,
                    detected_wall_time=time.time(),
                    trig_in_window=trig_in_window,
                    window_volts=window_volts,
                )
                events.append(ev)

                # Rearm to avoid repeated triggers on the same event tail
                rearm_remaining = max(1, rearm_samples)

                if not quiet:
                    peak_abs_v = float(np.max(np.abs(window_volts)))
                    peak_pa = peak_abs_v / v_per_pa
                    peak_db = 20.0 * np.log10(max(peak_pa, 1e-30) / P0_PA)
                    print(
                        f"Captured event {ev.index} peak|V|={peak_abs_v:.6e} (after vref) "
                        f"peak={peak_db:.2f} dB SPL"
                    )

                if max_events is not None and len(events) >= max_events:
                    stop_event.set()

        # Shift chunks forward
        chunk_nm2, chunk_nm1 = chunk_nm1, chunk_n

    return events


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Continuous multi-trigger capture: store windows in RAM; stop on Enter; then write WAV/CSV and plot."
    )

    # DAQ
    ap.add_argument("--device", default="Dev1", help="DAQ device name (e.g., Dev1)")
    ap.add_argument("--channel", default="ai0", help="AI channel (e.g., ai0)")
    ap.add_argument("--rate", type=float, default=48000.0, help="Sample rate (Hz)")
    ap.add_argument("--min-val", type=float, default=-10.0, help="AI min voltage")
    ap.add_argument("--max-val", type=float, default=10.0, help="AI max voltage")
    ap.add_argument("--terminal", choices=["rse", "nrse", "diff"], default="nrse",
                    help="Terminal config: rse=single-ended ground-referenced")

    # Reference voltage / zero point
    ap.add_argument("--vref", type=float, default=0.0,
                    help="Reference voltage (V). The script subtracts this from all samples so 0V = vref. Default 2.5")

    # Trigger & conversion
    ap.add_argument("--v-per-pa", type=float, required=True, help="Sensitivity at DAQ input: volts per pascal (V/Pa)")
    ap.add_argument("--threshold-db", type=float, required=True, help="Trigger threshold (dB SPL)")

    # Windowing
    ap.add_argument("--pre", type=float, default=0.1, help="Seconds before trigger to capture")
    ap.add_argument("--post", type=float, default=0.1, help="Seconds after trigger to capture")

    # Chunking
    ap.add_argument("--buffer", type=float, default=0.5, help="Chunk duration seconds (default 0.5)")

    # Quality-of-life
    ap.add_argument("--rearm", type=float, default=0.2,
                    help="Dead time after a trigger (seconds) to avoid repeated triggers (default 0.2)")
    ap.add_argument("--max-events", type=int, default=None, help="Stop after N events (optional)")
    ap.add_argument("--quiet", action="store_true", help="Less console output during capture")

    # Output
    ap.add_argument("--out", default="captures", help="Output base directory")
    ap.add_argument("--run-name", default=None, help="Optional run name; default auto timestamp")
    ap.add_argument("--prefix", default="capture", help="Filename prefix")
    ap.add_argument("--no-plot", action="store_true", help="Skip plotting after capture")

    return ap.parse_args()


def main() -> int:
    args = parse_args()

    # Validate
    if args.rate <= 0:
        raise ValueError("--rate must be > 0")
    if args.v_per_pa <= 0:
        raise ValueError("--v-per-pa must be > 0")
    if args.pre < 0 or args.post < 0:
        raise ValueError("--pre/--post must be >= 0")
    if args.buffer <= 0:
        raise ValueError("--buffer must be > 0")
    if max(args.pre, args.post) > args.buffer:
        raise ValueError("Must satisfy max(--pre, --post) <= --buffer to guarantee 3-chunk window coverage.")
    if args.rearm < 0:
        raise ValueError("--rearm must be >= 0")

    rate = float(args.rate)
    pre_n = int(round(args.pre * rate))
    post_n = int(round(args.post * rate))
    buf_n = max(1, int(round(args.buffer * rate)))

    physical_channel = f"{args.device}/{args.channel}"

    terminal_map = {
        "rse": TerminalConfiguration.RSE,
        "nrse": TerminalConfiguration.NRSE,
        "diff": TerminalConfiguration.DIFF,
    }
    terminal_config = terminal_map[args.terminal]

    # Precompute voltage trigger threshold (instantaneous peak-style SPL)
    threshold_pa = P0_PA * (10.0 ** (args.threshold_db / 20.0))
    threshold_v = threshold_pa * args.v_per_pa  # volts AFTER vref subtraction is what we compare

    # Output directory: captures/<run_name>/wavs|csvs
    run_name = args.run_name or datetime.now().strftime("run_%Y%m%d_%H%M%S")
    base_out = os.path.join(args.out, run_name)
    _, wav_dir, csv_dir = make_output_dirs(base_out)

    print(
        f"Config: {physical_channel}, {rate:.1f} Hz, terminal={args.terminal.upper()}, "
        f"range=[{args.min_val},{args.max_val}] V"
    )
    print(f"Reference: vref={args.vref:.6f} V (all samples are Vraw - vref)")
    print(
        f"Chunking: buffer={args.buffer:.3f}s => {buf_n} samples/chunk; "
        f"pre={args.pre:.3f}s ({pre_n}), post={args.post:.3f}s ({post_n})"
    )
    print(
        f"Trigger: {args.threshold_db:.2f} dB SPL => {threshold_pa:.6e} Pa => {threshold_v:.6e} V (abs threshold, after vref)"
    )
    print(f"Output dir: {base_out}")
    print(f"START capture at {time.strftime('%Y-%m-%d %H:%M:%S')}")

    stop_event = threading.Event()
    threading.Thread(target=wait_for_enter, args=(stop_event,), daemon=True).start()

    events: List[EventCapture] = []
    try:
        with nidaqmx.Task() as task:
            task.ai_channels.add_ai_voltage_chan(
                physical_channel=physical_channel,
                terminal_config=terminal_config,
                min_val=args.min_val,
                max_val=args.max_val,
            )
            task.timing.cfg_samp_clk_timing(rate=rate, sample_mode=AcquisitionType.CONTINUOUS)

            # DAQmx driver buffer (separate from our chunk size)
            try:
                task.in_stream.input_buf_size = int(max(10 * buf_n, 3 * buf_n + 1000))
            except Exception:
                print("failed to set on-device buffer")
                pass

            events = sample_loop(
                task=task,
                buf_n=buf_n,
                threshold_v=threshold_v,
                pre_n=pre_n,
                post_n=post_n,
                rate=rate,
                vref=float(args.vref),
                stop_event=stop_event,
                rearm_s=float(args.rearm),
                max_events=args.max_events,
                quiet=bool(args.quiet),
                v_per_pa=float(args.v_per_pa)
            )

    except KeyboardInterrupt:
        print("\nStopped by user (Ctrl+C).")

    print(f"STOP capture at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Captured {len(events)} events. Writing outputs...")

    peak_list: List[Tuple[int, float, str, str]] = []
    for ev in events:
        wav_path, csv_path, peak_db = save_event_outputs(
            ev=ev,
            rate=rate,
            v_per_pa=float(args.v_per_pa),
            wav_dir=wav_dir,
            csv_dir=csv_dir,
            prefix=args.prefix,
        )
        peak_list.append((ev.index, peak_db, wav_path, csv_path))

        if not args.no_plot:
            plot_event(
                ev=ev,
                rate=rate,
                v_per_pa=float(args.v_per_pa),
                physical_channel=physical_channel,
            )

    if peak_list:
        best = max(peak_list, key=lambda x: x[1])
        print("\nSummary:")
        print(f"  Loudest event: #{best[0]}  peak={best[1]:.2f} dB SPL")
        print(f"  WAVs: {wav_dir}")
        print(f"  CSVs: {csv_dir}")
    else:
        print("No events captured.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
