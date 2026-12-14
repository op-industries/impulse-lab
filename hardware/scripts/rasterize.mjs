// Rasterizes all SVGs in renders/ to PNG (sharp).
import { readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dir = join(root, "renders");
for (const f of readdirSync(dir).filter((f) => f.endsWith(".svg"))) {
  const out = join(dir, f.replace(/\.svg$/, ".png"));
  await sharp(join(dir, f), { density: 150 }).resize({ width: 1500 }).png().toFile(out);
  console.log("wrote", out);
}