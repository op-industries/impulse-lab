// Idempotent fix for a published-version skew in the tscircuit npm tree:
// circuit-to-svg@0.0.47x imports `simulation_return_current_image_asset` from
// 'circuit-json', but circuit-json@0.0.569 (npm latest) does not export it.
// The symbol is only used for simulation return-current image assets, so a
// passthrough stub is sufficient. Run via `npm run postinstall`.
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const require = createRequire(import.meta.url);
const root = dirname(dirname(fileURLToPath(import.meta.url)));
const cjPath = require.resolve("circuit-json", { paths: [root] });
// require.resolve on an ESM-only pkg may fail; fall back to path join
let file;
try {
  file = cjPath;
} catch {
  file = join(root, "node_modules/circuit-json/dist/index.mjs");
}
const src = readFileSync(file, "utf8");
if (!src.includes("simulation_return_current_image_asset")) {
  writeFileSync(
    file,
    src +
      "\n// shim added by scripts/patch-deps.mjs (circuit-json <-> circuit-to-svg version skew)\n" +
      "export const simulation_return_current_image_asset = { parse: (v) => v, safeParse: (v) => ({ success: true, data: v }) };\n",
  );
  console.log("patched", file);
} else {
  console.log("already patched");
}