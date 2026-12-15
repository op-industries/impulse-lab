<p align="center">
  <img src="assets/logo.png" alt="Impulse Lab" width="200">
</p>

# Impulse Lab

High-speed acoustic measurement and analysis rig: NI-DAQmx-based capture and analysis software, plus the custom IEPE supply hardware that conditions measurement microphones for it.

## Overview

This project provides a command-line interface for:
- Real-time acoustic event detection and recording
- Calibrated pressure measurements (Pascals)
- High-speed data acquisition (up to 250 kHz sampling rate)
- Automated event-triggered recording with pre/post buffers
- WAV and CSV output formats
- FFT analysis capabilities

## Hardware

The [`hardware/`](hardware/) subdirectory contains the support electronics for the measurement rig: the **IEPE supply board** — a constant-current IEPE (ICP) microphone power supply and AC-coupled signal extractor (USB 5 V → +24 V IEPE → ±10 V ADC output). It is designed in [tscircuit](https://tscircuit.com) with KiCad and Gerber exports, a hole-accurate protoboard layout, and a drop-in 2-layer fabricated PCB. See [`hardware/README.md`](hardware/README.md) for the schematic, renders, and full build instructions.

**Everything in the reference rig is modular and substitutable** — don't be put off by new retail prices on NI DAQs or PCB Piezotronics mics. Our build uses used/eBay hardware (e.g. an NI USB-6210 and PCB 378C01), and you can swap in any equivalent IEPE microphone, NI-DAQmx-compatible (or other) ADC, or acoustic calibrator that hits the target specs documented in the shopping list.

Production documentation:

- **BOM** — [`hardware/exports/bom.csv`](hardware/exports/bom.csv): bill of materials for the IEPE supply board production run (electronic components, with MPNs and Digi-Key part numbers).
- **Shopping list** — [`hardware/README.md#shopping-list`](hardware/README.md#shopping-list): the rest of the rig's big-ticket items (measurement mic, DAQ, acoustic calibrator) with used-market prices and the MIL-STD-1474 rationale behind each spec. The BOM above is electronics-only and specific to the supply board.
- **EDA & fab exports** — [`hardware/exports/kicad/`](hardware/exports/kicad/) (KiCad project/schematic/PCB) and [`hardware/exports/gerbers/`](hardware/exports/gerbers/) (RS-274X Gerbers + PTH/NPTH drills).
- **3D-printed parts** — [`hardware/README.md#3d-printed-parts`](hardware/README.md#3d-printed-parts): enclosure top/bottom, GoPro mic stand adapter, calibrator adapter, and microdot connector protector ([`hardware/stls/`](hardware/stls/)).

## Requirements

- Python >= 3.9
- NI-DAQmx compatible hardware
- [uv](https://github.com/astral-sh/uv) package manager

## Installation

1. Clone the repository:
```bash
git clone https://github.com/op-industries/impulse-lab.git
cd impulse-lab
```

2. Install dependencies using uv:
```bash
uv sync
```

## Usage

### Basic Recording

```bash
uv run cli.py --v-per-pa 0.001957 --threshold-db 130 --pre 0.005 --post 0.1 --rate 250000 --min-val -5 --max-val 5
```

### Command Line Arguments

- `--v-per-pa`: Calibration factor (volts per pascal)
- `--threshold-db`: Detection threshold in dB
- `--pre`: Pre-trigger buffer duration (seconds)
- `--post`: Post-trigger buffer duration (seconds)
- `--rate`: Sampling rate (Hz)
- `--min-val`: Minimum voltage range
- `--max-val`: Maximum voltage range

### Utilities

- [`print_devices.py`](print_devices.py): List available NI-DAQmx devices
- [`calibrate.py`](calibrate.py): Microphone calibration tool
- [`fft.py`](fft.py) / [`fft_v2.py`](fft_v2.py): FFT analysis of recorded data
- [`plot_timeseries.py`](plot_timeseries.py): Time-series waveform plotting
- [`record_wav.py`](record_wav.py): Simple WAV recording utility

## Output

Captured data is organized in timestamped run directories:
```
captures/
└── run_YYYYMMDD_HHMMSS/
    ├── csvs/
    │   └── capture_evt####_timestamp_pa.csv
    └── wavs/
        └── capture_evt####_timestamp_volts_f32.wav
```

## Notes

- WAV files are stored as 32-bit float voltages
- CSV files contain calibrated pressure measurements in Pascals
- The `captures/` directory is excluded from version control

## Project Structure

- [`cli.py`](cli.py) — Main command-line interface
- [`calibrate.py`](calibrate.py) — Calibration utilities
- [`record_wav.py`](record_wav.py) — WAV recording functions
- [`fft.py`](fft.py) / [`fft_v2.py`](fft_v2.py) — Frequency analysis tools
- [`plot_timeseries.py`](plot_timeseries.py) — Waveform plotting
- [`print_devices.py`](print_devices.py) — Device enumeration
- [`hardware/`](hardware/) — IEPE supply board: tscircuit sources, KiCad/Gerber exports, BOM, renders
- [`assets/`](assets/) — Project logo and branding
- [`pyproject.toml`](pyproject.toml) — Project dependencies
- [`usage.txt`](usage.txt) — Quick reference commands

## License

MIT License