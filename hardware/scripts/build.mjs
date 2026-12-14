// Evaluates circuit/iepe-supply.circuit.tsx with @tscircuit/eval and renders
// schematic + pcb SVGs and the circuit JSON into renders/.
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { runTscircuitCode } from "@tscircuit/eval";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const code = readFileSync(join(root, "circuit/iepe-supply.circuit.tsx"), "utf8");
mkdirSync(join(root, "renders"), { recursive: true });

const circuitJson = await runTscircuitCode(code);
writeFileSync(join(root, "renders/circuit.json"), JSON.stringify(circuitJson, null, 1));

const errs = circuitJson.filter((e) => String(e.type).includes("error"));
console.log("elements:", circuitJson.length);
if (errs.length) {
  console.log("ERRORS:");
  for (const e of errs) console.log(" -", e.type, ":", String(e.message).slice(0, 120));
} else {
  console.log("no errors");
}

const { convertCircuitJsonToSchematicSvg, convertCircuitJsonToPcbSvg } = await import("circuit-to-svg");

// Replace non-GND schematic_net_label fallback tags with clean orthogonal wires
// so every signal net is drawn as a real wire (only GND stays as ground tags).
const byLabel = new Map();
const cleaned = [];
for (const el of circuitJson) {
  if (el.type === "schematic_net_label" && el.text !== "GND") {
    const arr = byLabel.get(el.text) || [];
    arr.push(el);
    byLabel.set(el.text, arr);
    continue;
  }
  cleaned.push(el);
}
let synthId = 0;
for (const [text, items] of byLabel.entries()) {
  for (let i = 0; i < items.length - 1; i++) {
    const a = items[i].anchor_position;
    const b = items[i + 1].anchor_position;
    // Orthogonal L-route (horizontal then vertical, or vertical then horizontal)
    const mid = Math.abs(a.x - b.x) > Math.abs(a.y - b.y) ? { x: b.x, y: a.y } : { x: a.x, y: b.y };
    const edges = [];
    if (a.x !== mid.x || a.y !== mid.y) edges.push({ from: a, to: mid });
    if (mid.x !== b.x || mid.y !== b.y) edges.push({ from: mid, to: b });
    cleaned.push({
      type: "schematic_trace",
      schematic_trace_id: `synth_trace_${synthId++}_${text}`,
      source_trace_id: `synth_source_${synthId}`,
      edges,
      junctions: [a, b],
    });
  }
}

writeFileSync(join(root, "renders/schematic.svg"), convertCircuitJsonToSchematicSvg(cleaned));
console.log("wrote renders/schematic.svg");