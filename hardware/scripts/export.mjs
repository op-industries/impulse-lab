// Exports universal EDA & fabrication deliverables from Circuit JSON:
//   - exports/kicad/    (.kicad_pro, .kicad_sch, .kicad_pcb)
//   - exports/gerbers/  (RS-274X .gbr layers + Excellon .drl drill files)
//   - exports/bom.csv   (Bill of Materials with MPNs & Digi-Key PNs)
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  CircuitJsonToKicadProConverter,
  CircuitJsonToKicadSchConverter,
  CircuitJsonToKicadPcbConverter,
} from "circuit-json-to-kicad";
import {
  convertCircuitJsonToGerberCommands,
  stringifyGerberCommandLayers,
  convertCircuitJsonToExcellonDrillCommands,
  stringifyExcellonDrill,
} from "circuit-json-to-gerber";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const pcbJson = JSON.parse(readFileSync(join(root, "renders/pcb-fab.circuit.json"), "utf8"));
const schJson = JSON.parse(readFileSync(join(root, "renders/circuit.json"), "utf8"));
const layout = JSON.parse(readFileSync(join(root, "layout/iepe-board.json"), "utf8"));

// 1. KiCad project (.kicad_pro, .kicad_sch, .kicad_pcb)
const kicadDir = join(root, "exports/kicad");
mkdirSync(kicadDir, { recursive: true });

const proConv = new CircuitJsonToKicadProConverter(pcbJson, { projectName: "iepe-supply" });
proConv.runUntilFinished();
writeFileSync(join(kicadDir, "iepe-supply.kicad_pro"), proConv.getOutputString());

const schConv = new CircuitJsonToKicadSchConverter(schJson);
schConv.runUntilFinished();
writeFileSync(join(kicadDir, "iepe-supply.kicad_sch"), schConv.getOutputString());

const pcbConv = new CircuitJsonToKicadPcbConverter(pcbJson);
pcbConv.runUntilFinished();
writeFileSync(join(kicadDir, "iepe-supply.kicad_pcb"), pcbConv.getOutputString());

console.log("wrote exports/kicad/iepe-supply.{kicad_pro,kicad_sch,kicad_pcb}");

// 2. Gerbers + Excellon drill files (from 2-layer fabricated PCB)
const gerberDir = join(root, "exports/gerbers");
mkdirSync(gerberDir, { recursive: true });

const gerberCmds = convertCircuitJsonToGerberCommands(pcbJson, { flip_y_axis: false });
const gerberFiles = stringifyGerberCommandLayers(gerberCmds);
for (const [name, content] of Object.entries(gerberFiles)) {
  if (!content) continue;
  const fname = name.endsWith(".gbr") ? name : `${name}.gbr`;
  writeFileSync(join(gerberDir, fname), content);
}

const drillCmds = convertCircuitJsonToExcellonDrillCommands({
  circuitJson: pcbJson,
  is_plated: true,
});
writeFileSync(join(gerberDir, "iepe-supply-PTH.drl"), stringifyExcellonDrill(drillCmds));

const npthCmds = convertCircuitJsonToExcellonDrillCommands({
  circuitJson: pcbJson,
  is_plated: false,
});
writeFileSync(join(gerberDir, "iepe-supply-NPTH.drl"), stringifyExcellonDrill(npthCmds));
console.log(
  "wrote exports/gerbers/:",
  Object.keys(gerberFiles).length,
  "gerber layers + PTH & NPTH drill",
);

// 3. BOM CSV
const bomLines = ["Ref,Description,MPN,DigiKey_PN,Qty,Notes"];
const escCsv = (s) => `"${String(s ?? "").replace(/"/g, '""')}"`;
for (const p of layout.parts) {
  const note =
    p.ref === "J1"
      ? "Right-angle panel-isolated PCB BNC (Molex MX01 p.32 footprint verified)"
      : p.ref === "U2"
        ? "SIP-6 isolated DC-DC (4 populated pins: 1,2,4,6)"
        : p.ref === "D2" || p.ref === "D3"
          ? "8.2V 1W Zener; back-to-back clamp (+-8.9V) for NI USB-6210"
          : p.ref === "IC1"
            ? "TO-92 constant-current source (TI SNVS746E Fig.4 verified: 1=V+,2=R,3=V-)"
            : "";
  bomLines.push(
    [p.ref, p.label, p.mpn, p.digikey || "", 1, note].map(escCsv).join(","),
  );
}
writeFileSync(join(root, "exports/bom.csv"), bomLines.join("\n") + "\n");
console.log("wrote exports/bom.csv (" + layout.parts.length + " parts)");
