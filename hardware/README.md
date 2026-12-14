# IEPE Supply Board

Constant-current IEPE (ICP) microphone power supply & AC-coupled signal extractor, converted from Fritzing to **tscircuit**, **KiCad**, and **Gerbers** with both a hole-accurate **protoboard** layout and a drop-in **2-layer fabricated PCB** matching the same enclosure dimensions (`38.0 × 53.3 mm`).

**Signal chain:**
USB +5 V (`J4`) → Traco `TMR 1-0515` isolated DC-DC (`U2`, 5 V → +24 V) → `LM234Z-3` zero-TC constant-current source (`IC1`, `R4`, `R5`, `D1`) → IEPE microphone on right-angle BNC (`J1`, Molex `0731385003`). The AC mic signal is coupled through `C1` (1 µF film) across `R6` (10 kΩ) to `J3` (ADC output for **NI USB-6210** ±10 V bipolar AI), protected by back-to-back `1N4738A` 8.2 V Zeners (`D2`, `D3`, clamping symmetrically at ±8.9 V).

---

## Previews

### Schematic
![Schematic](renders/schematic.png)

### Protoboard vs. 2-Layer Fabricated PCB (`38.0 × 53.3 mm`)
![Protoboard vs PCB](renders/protoboard-vs-pcb.png)

---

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
│   ├── gerbers/                      # RS-274X .gbr layers + Excellon PTH drill (.drl)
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

## Pre-Fabrication Checklist

Before ordering PCBs from `exports/gerbers/`:
1. **Verify Molex `0731385003` BNC drill chart** against the physical connector (2× Ø2.05 mm shield posts at ±5.08 mm + center/ground pin offset).
2. **Confirm `LM234Z-3` TO-92 pinout** (`1 = V+`, `2 = R`, `3 = V−`) against the physical part orientation.
3. **Measure real enclosure / perfboard outer dimensions** (currently `38.02 × 53.26 mm` estimated from 14×20 holes @ 2.54 mm pitch).
