import time
import numpy as np
import nidaqmx
from nidaqmx.constants import AcquisitionType, TerminalConfiguration
from scipy.io import wavfile
import matplotlib.pyplot as plt

DEVICE = "Dev1"
CHANNEL = "ai0"

RATE = 192_000          # Hz
DURATION = 2.0         # seconds
N = int(RATE * DURATION)

OUT_WAV = "capture_volts_float32.wav"

# print(f"Arming acquisition: {DEVICE}/{CHANNEL} (RSE), {DURATION:.3f}s @ {RATE} Hz")

# --- Acquire ---
with nidaqmx.Task() as task:
    task.ai_channels.add_ai_voltage_chan(
        physical_channel=DEVICE + "/" + CHANNEL,
        terminal_config=TerminalConfiguration.NRSE,
        min_val=-1.0,
        max_val=1.0,
    )
    task.timing.cfg_samp_clk_timing(
        rate=RATE,
        sample_mode=AcquisitionType.FINITE,
        samps_per_chan=N,
    )

    print(f"START recording at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    t0 = time.perf_counter()

    data = task.read(number_of_samples_per_channel=N)

    t1 = time.perf_counter()
    print(f"STOP  recording at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Read {N} samples in {(t1 - t0):.3f} s")

x = np.asarray(data, dtype=np.float32)  # volts
x = x / np.max(np.abs(x)) # to make quiet sounds audible for fun

# --- Save WAV (float32 volts) ---
wavfile.write(OUT_WAV, RATE, x)
print(f"Wrote {OUT_WAV}  min/max(V)={float(x.min()):.6f}/{float(x.max()):.6f}  peak(V)={float(np.max(np.abs(x))):.6f}")

# --- Plot line + scatter overlay ---
t = np.arange(x.size) / RATE

plt.figure()
plt.plot(t, x)             # line
plt.scatter(t, x, s=6)     # dots right on the line (size tweak as you like)

plt.xlabel("Time (s)")
plt.ylabel("Voltage (V)")
plt.title(f"{DEVICE}/{CHANNEL} (RSE) - {DURATION:.3f}s @ {RATE} Hz")
plt.grid(True)
plt.tight_layout()
plt.show()
