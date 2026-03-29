import argparse
import numpy as np
from typing import Tuple

# TODO: dedup this from fft.py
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path", type=str)
    ap.add_argument("output_path", type=str)
    args = ap.parse_args()

    csv_path = args.csv_path
    output_path = args.output_path
    t, pa, fs = load_csv_t_pa(csv_path)
    t_deltas = np.diff(t)
    t_deltas_mean = np.mean(t_deltas)
    print(f"Deduced sample rate: {1.0 / t_deltas_mean:.3f} Hz")

    # output 1d pa to file
    np.savetxt(output_path, pa, comments="")
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
