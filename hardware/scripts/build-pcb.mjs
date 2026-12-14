// Builds & renders circuit/iepe-supply-pcb.circuit.tsx -> renders/pcb-fab.svg & .png
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { runTscircuitCode } from "@tscircuit/eval";
import sharp from "sharp";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const code = readFileSync(join(root, "circuit/iepe-supply-pcb.circuit.tsx"), "utf8");
mkdirSync(join(root, "renders"), { recursive: true });

const cj = await runTscircuitCode(code);
writeFileSync(join(root, "renders/pcb-fab.circuit.json"), JSON.stringify(cj, null, 1));

const errs = cj.filter((e) => String(e.type).includes("error"));
console.log("PCB elements:", cj.length, "| errors:", errs.length);
for (const e of errs) console.log(" -", e.type, ":", String(e.message).slice(0, 140));

const { convertCircuitJsonToPcbSvg } = await import("circuit-to-svg");
const svg = convertCircuitJsonToPcbSvg(cj, { drawPaddingOutsideBoard: true });
writeFileSync(join(root, "renders/pcb-fab.svg"), svg);
await sharp(Buffer.from(svg), { density: 180 }).resize({ width: 1500 }).png().toFile(join(root, "renders/pcb-fab.png"));
console.log("wrote renders/pcb-fab.svg and renders/pcb-fab.png");
