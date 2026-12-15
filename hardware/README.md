# IEPE Supply Board

Constant-current IEPE (ICP) microphone power supply & AC-coupled signal extractor, designed in **tscircuit** with **KiCad** and **Gerber** exports — includes both a hole-accurate **protoboard** layout and a drop-in **2-layer fabricated PCB** matching the same enclosure dimensions (`38.0 × 53.3 mm`).

**Signal chain:**
USB +5 V (`J4`) → Traco `TMR 1-0515` isolated DC-DC (`U2`, 5 V → +24 V) → `LM234Z-3` zero-TC constant-current source (`IC1`, `R4`, `R5`, `D1`) → IEPE microphone on right-angle BNC (`J1`, Molex `0731385003`). The AC mic signal is coupled through `C1` (1 µF film) across `R6` (10 kΩ) to `J3` (ADC output for **NI USB-6210** ±10 V bipolar AI), protected by back-to-back `1N4738A` 8.2 V Zeners (`D2`, `D3`, clamping symmetrically at ±8.9 V).

---

## Previews

### Schematic
![Schematic](renders/schematic.png)

### Protoboard vs. 2-Layer Fabricated PCB (`38.0 × 53.3 mm`)
![Protoboard vs PCB](renders/protoboard-vs-pcb.png)

---

## Key Artifacts

- **Sources:** [`circuit/iepe-supply-pcb.circuit.tsx`](circuit/iepe-supply-pcb.circuit.tsx) (2-layer fabricated PCB, directly editable), [`circuit/iepe-supply.circuit.tsx`](circuit/iepe-supply.circuit.tsx) (schematic + protoboard grid), [`layout/iepe-board.json`](layout/iepe-board.json) (14×20 perfboard hole grid & jumper wires)
- **KiCad:** [`exports/kicad/iepe-supply.kicad_pro`](exports/kicad/iepe-supply.kicad_pro), [`iepe-supply.kicad_sch`](exports/kicad/iepe-supply.kicad_sch), [`iepe-supply.kicad_pcb`](exports/kicad/iepe-supply.kicad_pcb)
- **Gerbers:** [`exports/gerbers/`](exports/gerbers/) (9 RS-274X `.gbr` layers + PTH & NPTH Excellon `.drl` drills)
- **BOM:** [`exports/bom.csv`](exports/bom.csv)
- **3D-printed parts:** [`stls/`](stls/) (enclosure, mic mount, calibrator adapter, microdot cap — see [3D-printed parts](#3d-printed-parts))

## Repository Structure

```text
hardware/
├── circuit/
│   ├── iepe-supply.circuit.tsx       # tscircuit schematic + protoboard-grid source
│   └── iepe-supply-pcb.circuit.tsx   # tscircuit 2-layer fabricated PCB source (editable directly)
├── layout/
│   └── iepe-board.json               # 14x20 perfboard hole coordinates & jumper wires
├── exports/
│   ├── kicad/
│   │   ├── iepe-supply.kicad_pro     # KiCad project
│   │   ├── iepe-supply.kicad_sch     # KiCad schematic
│   │   └── iepe-supply.kicad_pcb     # KiCad 2-layer PCB
│   ├── gerbers/                      # RS-274X .gbr layers + Excellon PTH & NPTH drills (.drl)
│   └── bom.csv                       # Bill of Materials (MPN + Digi-Key PNs)
├── renders/
│   ├── schematic.{svg,png}           # Schematic render
│   ├── protoboard.{svg,png}          # 14x20 perfboard top-view render
│   ├── pcb-fab.{svg,png}             # 2-layer PCB render (0 DRC errors)
│   ├── protoboard-vs-pcb.png         # Side-by-side enclosure alignment view
│   ├── circuit.json                  # Standard Circuit JSON (schematic)
│   └── pcb-fab.circuit.json          # Standard Circuit JSON (2-layer PCB)
├── scripts/
│   ├── gen-tscircuit.mjs             # layout/iepe-board.json -> circuit/iepe-supply.circuit.tsx
│   ├── build.mjs                     # Evaluates schematic TSX -> renders/schematic.svg + circuit.json
│   ├── render-protoboard.mjs         # layout/iepe-board.json -> renders/protoboard.svg
│   ├── build-pcb.mjs                 # Evaluates PCB TSX -> renders/pcb-fab.{svg,png,circuit.json}
│   ├── rasterize.mjs                 # Converts SVGs -> PNGs (sharp)
│   ├── export.mjs                    # Circuit JSON -> KiCad + Gerbers + BOM CSV
│   └── patch-deps.mjs                # postinstall shim for npm circuit-json/circuit-to-svg skew
├── stls/                             # 3D-printed enclosure, mic mount, calibrator & protector STLs
└── package.json
```

---

## Regenerating Everything (Plain Node, No Bun Required)

```sh
npm install          # installs deps + runs scripts/patch-deps.mjs automatically
npm run all          # rebuilds schematic, protoboard, PCB, PNGs, KiCad, Gerbers, and BOM
```

Individual targets:
- `npm run build` — regenerate all SVGs, PNGs, and Circuit JSONs
- `npm run export` — regenerate `exports/kicad/`, `exports/gerbers/`, and `exports/bom.csv`
- `npm run export:zip` — zip `exports/gerbers/` for GitHub Releases or fab upload (gitignored)

You can also paste `circuit/iepe-supply-pcb.circuit.tsx` directly into [tscircuit.com](https://tscircuit.com) for interactive schematic/PCB/3D inspection without installing anything locally.

---

## Bill of Materials

| Ref | Description | MPN | Digi-Key PN | Qty |
|---|---|---|---|---|
| `J1` | BNC RCPT R/A 50 Ω PCB | Molex `0731385003` | `WM14063-ND` | 1 |
| `U2` | DC-DC Converter 5 V→24 V 1 W (SIP-6, 4 pins) | Traco `TMR 1-0515` | `1951-3184-ND` | 1 |
| `IC1` | Adjustable Current Source 1% TO-92 | TI `LM234Z-3/NOPB` | `LM234Z-3/NOPB-ND` | 1 |
| `R4` | 50 Ω 0.5 W Trimmer Potentiometer | Bourns `3361P-1-500GLF` | `3361P-1-500GLFCT-ND` | 1 |
| `R5` | 332 Ω 1% 1/4 W Axial Resistor | Stackpole `RNF14FTD332R` | `RNF14FTD332RCT-ND` | 1 |
| `R6` | 10 kΩ 1% 1/4 W Axial Resistor | Yageo `MFR-25FRF52-10K` | `13-MFR-25FRF52-10KCT-ND` | 1 |
| `C1` | 1 µF 5% 63 V Radial Film Capacitor | TDK `B32529C0105J000` | `495-1119-ND` | 1 |
| `C2`, `C3` | 100 µF 20% 35 V Radial Electrolytic | KEMET `ESL107M035AE3AA` | `399-15741-ND` | 2 |
| `D1` | Standard Diode 70 V 200 mA DO-35 | onsemi `1N457` | `1N457FS-ND` | 1 |
| `D2`, `D3` | 8.2 V 1 W Zener Diode DO-41 (±8.9 V clamp) | `1N4738A` | — | 2 |
| `J3` | 2-pin 2.54 mm Header (ADC OUT → NI USB-6210) | Generic 1×2 2.54 mm | — | 1 |
| `J4` | 2-pin 2.54 mm Header / USB 5 V Cable Input | Cvilux `DH-20M50057` | `2987-DH-20M50057-ND` | 1 |

---

## Shopping List

The BOM above is electronics-only, for the supply board production run. The
shopping list below covers the rest of the measurement rig: the big-ticket
items that are harder to source new and are typically bought used. Prices are
approximate used-market (eBay) figures from our build. A motivated researcher
can substitute equivalents — the notes give the key specs to hit so the setup
stays mostly MIL-STD-1474-compliant.

| Item | Model | Key specs | Used price (ours) |
|---|---|---|---|
| Measurement microphone | PCB Piezotronics **378C01** — 377C01 1/4" free-field cartridge + **426B03** preamp (TEDS, system-calibrated) | 2.0 mV/Pa (−54 dB re 1 V/Pa); 4 Hz–100 kHz (−3 dB); 165 dB dynamic range | ~$890 |
| Data acquisition | NI **USB-6210** | 16-bit ADC; 250 kS/s; ±10 V input ranges | ~$300 |
| Acoustic calibrator | Larson Davis **CAL200** | 94 / 114 dB ±0.2 dB @ 1 kHz; IEC 60942 Class 1 | ~$420 |
| Mic cable (10-32 → BNC) | HangTon BNC-to-Microdot UNF 10-32 coax, RG174 50 Ω, 2 m ([Amazon](https://www.amazon.com/dp/B0B3DX6459)) | Carries IEPE power + signal from the 426B03 preamp to board J1 | ~$18 (new) |

The enclosure (top and bottom), mic mount/stand and calibrator adapter are
3D-printed — see [3D-printed parts](#3d-printed-parts). Anything else
non-electronics goes in this list as the build turns it up.

### Why these specs

- **MIL-STD-1474 (impulse noise)** requires recording equipment with a minimum
  of 16-bit resolution (24-bit preferred) and a minimum 192 kS/s sample rate
  (the earlier 1474D edition required 160 kS/s). The USB-6210's 16-bit /
  250 kS/s converter meets both — 16-bit exactly at the minimum, 250 kS/s
  above it — which is what allows the full shot waveform (rise time, bow wave,
  oscillation) to be analyzed instead of just a peak level. (NATO RTO-EN-11's impulse-noise guidance asks for at least a 12-bit
  digitizer with 16-bit preferable, so 16-bit clears both that and the
  MIL-STD-1474E minimum.)
- **Resolution budget:** with the 378C01 at 2.0 mV/Pa into the ±10 V range,
  one ADC count is 20 V / 65 536 = 0.305 mV ≈ 0.15 Pa (≈78 dB SPL), and full
  scale is 10 V / 2.0 mV/Pa = 5 000 Pa ≈ 168 dB SPL. Suppressed-report peaks
  (~100–125 dB, i.e. 2–35 Pa) resolve to tens–hundreds of counts; unsuppressed
  pistol peaks (~140–160 dB, 200–2000 Pa → 0.4–4 V) sit comfortably inside the
  ±10 V window. The supply board's back-to-back 1N4738A Zeners clamp the ADC
  input to ±8.9 V for DAQ safety (swap the Zeners to change the clamp).
- **Range modes for suppressed sessions:** the USB-6210 also supports ±5 V,
  ±1 V and ±0.2 V input ranges, and the software sets the range per run via
  `--min-val`/`--max-val` (default ±10 V). Suppressed reports never produce
  the big spikes unsuppressed work does, so run those sessions on a narrower
  range — e.g. `--min-val -1 --max-val 1` — for ~10× finer quantization
  (0.015 Pa ≈ 58 dB SPL per count at ±1 V, vs 0.15 Pa at ±10 V). Keep ±10 V
  whenever unsuppressed peaks (0.4–4 V at the mic output) are possible.
- **Daily field calibration** is required by MIL-STD-1474 (1474D: "at least
  daily"; 1474E: immediately before and after each measurement session of the
  day), which is why a class 1 calibrator is on the list. Note the CAL200 is
  discontinued (successor: CAL1200) and its 1/2" opening needs the 1/4"
  adapter for our mic.

### Known deviation from MIL-STD-1474: no analog low-pass filter

MIL-STD-1474 requires the analog signal to be filtered with a Bessel-type
low-pass at 40 kHz cutoff (≥36 dB/octave roll-off). We omit it deliberately so
the waveform reaching the ADC is unfiltered and can be analyzed in full detail.
At 250 kS/s the Nyquist limit is 125 kHz; measured muzzle-blast and bow-wave
spectra concentrate well below that (bow wave centered around 4 kHz, blast
energy mostly under ~24–40 kHz), so nothing in the band of interest aliases —
in our experience suppressor research never encounters frequencies high enough
to alias at 250 kS/s. The standard's filter exists to bound the measurement
band: impulsive/blast sources have fast rise times and therefore broadband
content (military impulse-noise test specs call for instrumentation flat to
70 kHz). For this rig the omission is a band-of-interest choice, documented
here so the deviation is explicit rather than accidental.

---

## 3D-printed parts

Printed accessories for the rig live in [`stls/`](stls/) (binary STL, millimeters):

| File | Part | Envelope (mm) |
|---|---|---|
| [`stls/iepe-supply-bottom.stl`](stls/iepe-supply-bottom.stl) | Enclosure bottom for the supply board | 45.2 × 26.6 × 65.2 (board is 38.0 × 53.3) |
| [`stls/iepe-supply-top.stl`](stls/iepe-supply-top.stl) | Enclosure top/lid for the supply board | 45.2 × 17.6 × 65.2 |
| [`stls/mic-gopro-stand-adapter.stl`](stls/mic-gopro-stand-adapter.stl) | Mic mount adapter for GoPro-style stands/mounts | 15.0 × 25.5 × 9.5 |
| [`stls/mic-to-calibrator-adapter.stl`](stls/mic-to-calibrator-adapter.stl) | Couples the 1/4" mic to the acoustic calibrator for field calibration | round, Ø13.4 × 15.0 |
| [`stls/microdot-connector-protector.stl`](stls/microdot-connector-protector.stl) | Protector cap for the 10-32 microdot connector | 8.0 × 10.0 × 8.0 (modeled off-origin; re-center in slicer) |
