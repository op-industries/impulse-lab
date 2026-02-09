# mic-code

High-speed acoustic measurement and analysis tool using NI-DAQmx hardware for capturing and analyzing transient acoustic events.

## Overview

This project provides a command-line interface for:
- Real-time acoustic event detection and recording
- Calibrated pressure measurements (Pascals)
- High-speed data acquisition (up to 250 kHz sampling rate)
- Automated event-triggered recording with pre/post buffers
- WAV and CSV output formats
- FFT analysis capabilities

## Requirements

- Python >= 3.9
- NI-DAQmx compatible hardware
- [uv](https://github.com/astral-sh/uv) package manager

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/mic-code.git
cd mic-code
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

- `print_devices.py`: List available NI-DAQmx devices
- `calibrate.py`: Microphone calibration tool
- `fft.py`: FFT analysis of recorded data
- `record_wav.py`: Simple WAV recording utility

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

- `cli.py` - Main command-line interface
- `calibrate.py` - Calibration utilities
- `record_wav.py` - WAV recording functions
- `fft.py` - Frequency analysis tools
- `print_devices.py` - Device enumeration
- `pyproject.toml` - Project dependencies
- `usage.txt` - Quick reference commands
- `run notes.txt` - Experiment notes and parameters

## License

Private project - All rights reserved
