// Renders renders/protoboard.svg — exact hole-for-hole & wire-for-wire
// top view of the 14x20 perfboard from layout/iepe-board.json.
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const L = JSON.parse(readFileSync(join(root, "layout/iepe-board.json"), "utf8"));
const { cols, rows, pitch, margin } = L.meta;
const W = (cols - 1) * pitch;
const H = (rows - 1) * pitch;
const bw = W + 2 * margin;
const bh = H + 2 * margin;

const S = 16; // px per mm
const PAD = 160;
const TITLE = 38;
const X = (x) => PAD + (x + W / 2) * S;
const Y = (y) => PAD + (y + H / 2) * S;
// 0-indexed (col 0..13, row 0..19)
const mm = (col, row) => [col * pitch - W / 2, row * pitch - H / 2];

const out = [];
out.push(
  `<svg xmlns="http://www.w3.org/2000/svg" width="${Math.round(bw * S + 2 * PAD)}" height="${Math.round(bh * S + 2 * PAD + TITLE)}" viewBox="0 0 ${Math.round(bw * S + 2 * PAD)} ${Math.round(bh * S + 2 * PAD + TITLE)}" font-family="Helvetica, Arial, sans-serif">`,
);
out.push(`<rect width="100%" height="100%" fill="#ffffff"/>`);

// Perfboard body
out.push(
  `<rect x="${X(-bw / 2)}" y="${Y(-bh / 2)}" width="${bw * S}" height="${bh * S}" rx="3" fill="#d9ba8c" stroke="#b98d4f" stroke-width="1.5"/>`,
);

// Hole grid (0-indexed cols 0..13, rows 0..19)
for (let c = 0; c < cols; c++) {
  for (let r = 0; r < rows; r++) {
    const [x, y] = mm(c, r);
    out.push(`<circle cx="${X(x)}" cy="${Y(y)}" r="${0.92 * S}" fill="#ffffff" stroke="#c9a05a" stroke-width="1"/>`);
  }
}

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const labelsToDraw = [];

for (const p of L.parts) {
  const pts = p.pins.map((q) => mm(q.col, q.row));
  const cx = pts.reduce((a, q) => a + q[0], 0) / pts.length;
  const cy = pts.reduce((a, q) => a + q[1], 0) / pts.length;
  const horiz = pts.length >= 2 && Math.abs(pts[0][1] - pts[1][1]) < 0.01;
  const lead = (i) =>
    `<line x1="${X(pts[i][0])}" y1="${Y(pts[i][1])}" x2="${X(cx)}" y2="${Y(cy)}" stroke="#9a9a9a" stroke-width="${0.75 * S}"/>`;

  switch (p.kind) {
    case "resistor": {
      const len = Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]);
      const bwid = Math.max(len - 2.2, 3.2);
      out.push(lead(0) + lead(1));
      if (horiz)
        out.push(`<rect x="${X(cx - bwid / 2)}" y="${Y(cy - 0.9)}" width="${bwid * S}" height="${1.8 * S}" rx="${0.5 * S}" fill="#7ec8b8" stroke="#3c6e63" stroke-width="1"/>`);
      else
        out.push(`<rect x="${X(cx - 0.9)}" y="${Y(cy - bwid / 2)}" width="${1.8 * S}" height="${bwid * S}" rx="${0.5 * S}" fill="#7ec8b8" stroke="#3c6e63" stroke-width="1"/>`);
      break;
    }
    case "diode": {
      const len = Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]);
      const bwid = Math.max(len - 2.2, 3.2);
      out.push(lead(0) + lead(1));
      const kIdx = p.pins.findIndex((q) => q.role === "K");
      const kPt = pts[kIdx >= 0 ? kIdx : 1];
      if (horiz) {
        out.push(`<rect x="${X(cx - bwid / 2)}" y="${Y(cy - 0.85)}" width="${bwid * S}" height="${1.7 * S}" rx="${0.35 * S}" fill="#1c1c1c" stroke="#000"/>`);
        const bx = kPt[0] < cx ? cx - bwid / 2 + 0.25 : cx + bwid / 2 - 0.85;
        out.push(`<rect x="${X(bx)}" y="${Y(cy - 0.85)}" width="${0.6 * S}" height="${1.7 * S}" fill="#c8c8c8"/>`);
      } else {
        out.push(`<rect x="${X(cx - 0.85)}" y="${Y(cy - bwid / 2)}" width="${1.7 * S}" height="${bwid * S}" rx="${0.35 * S}" fill="#1c1c1c" stroke="#000"/>`);
        const by = kPt[1] < cy ? cy - bwid / 2 + 0.25 : cy + bwid / 2 - 0.85;
        out.push(`<rect x="${X(cx - 0.85)}" y="${Y(by)}" width="${1.7 * S}" height="${0.6 * S}" fill="#c8c8c8"/>`);
      }
      if (p.ref === "D2") {
        const [tx1, ty1] = mm(1, 8);
        const [tx2, ty2] = mm(2, 5);
        out.push(`<line x1="${X(pts[0][0])}" y1="${Y(pts[0][1])}" x2="${X(tx1)}" y2="${Y(ty1)}" stroke="#d95f02" stroke-width="2" stroke-dasharray="5,4"/>`);
        out.push(`<line x1="${X(pts[1][0])}" y1="${Y(pts[1][1])}" x2="${X(tx2)}" y2="${Y(ty2)}" stroke="#d95f02" stroke-width="2" stroke-dasharray="5,4"/>`);
      }
      break;
    }
    case "cap-film": {
      out.push(lead(0) + lead(1));
      out.push(`<rect x="${X(cx - 8.2)}" y="${Y(cy - 3.6)}" width="${7.6 * S}" height="${7.2 * S}" rx="${0.9 * S}" fill="#e03131" stroke="#9b1c1c" stroke-width="1.2"/>`);
      break;
    }
    case "cap-electrolytic": {
      out.push(lead(0) + lead(1));
      out.push(`<circle cx="${X(cx)}" cy="${Y(cy)}" r="${2.4 * S}" fill="#1f3a6d" stroke="#0e1e3d" stroke-width="1.2"/>`);
      out.push(`<path d="M ${X(cx - 2.1)} ${Y(cy + 0.8)} A ${2.4 * S} ${2.4 * S} 0 0 0 ${X(cx + 2.1)} ${Y(cy + 0.8)}" fill="none" stroke="#dbe6f7" stroke-width="${0.65 * S}"/>`);
      out.push(`<text x="${X(cx)}" y="${Y(cy - 0.5)}" font-size="${1.4 * S}" fill="#dfe8f5" text-anchor="middle">+</text>`);
      break;
    }
    case "pot": {
      out.push(pts.map((_, i) => lead(i)).join(""));
      out.push(`<rect x="${X(cx - 2.6)}" y="${Y(cy - 2.6)}" width="${5.2 * S}" height="${5.2 * S}" rx="${0.5 * S}" fill="#495057" stroke="#212529"/>`);
      out.push(`<circle cx="${X(cx)}" cy="${Y(cy)}" r="${1.7 * S}" fill="#ced4da" stroke="#343a40"/>`);
      out.push(`<line x1="${X(cx - 1.1)}" y1="${Y(cy)}" x2="${X(cx + 1.1)}" y2="${Y(cy)}" stroke="#212529" stroke-width="${0.55 * S}"/>`);
      break;
    }
    case "to92": {
      out.push(pts.map((_, i) => lead(i)).join(""));
      out.push(`<rect x="${X(cx - 2.0)}" y="${Y(cy - 2.8)}" width="${4.0 * S}" height="${5.6 * S}" rx="${0.8 * S}" fill="#2b2d42" stroke="#000" stroke-width="1.2"/>`);
      out.push(`<text x="${X(cx)}" y="${Y(cy + 0.5)}" font-size="${1.15 * S}" fill="#f1f5f9" text-anchor="middle">LM234</text>`);
      break;
    }
    case "sip6": {
      out.push(pts.map((_, i) => lead(i)).join(""));
      out.push(`<rect x="${X(cx - 1.7)}" y="${Y(cy - 6.8)}" width="${3.4 * S}" height="${13.6 * S}" rx="${0.5 * S}" fill="#1b263b" stroke="#000" stroke-width="1.2"/>`);
      out.push(`<text x="${X(cx)}" y="${Y(cy + 0.4)}" font-size="${1.15 * S}" fill="#e0e7ff" text-anchor="middle" transform="rotate(-90 ${X(cx)} ${Y(cy)})">TMR 1-0515</text>`);
      break;
    }
    case "bnc": {
      const [a, b] = pts;
      const mx = (a[0] + b[0]) / 2;
      out.push(`<rect x="${X(mx - 3.6)}" y="${Y(a[1] - 5.2)}" width="${7.2 * S}" height="${6.8 * S}" rx="${0.6 * S}" fill="#ced4da" stroke="#495057" stroke-width="1.2"/>`);
      out.push(`<circle cx="${X(mx)}" cy="${Y(a[1] - 2.2)}" r="${2.2 * S}" fill="#e9ecef" stroke="#495057" stroke-width="1.2"/>`);
      out.push(`<circle cx="${X(mx)}" cy="${Y(a[1] - 2.2)}" r="${0.7 * S}" fill="#d4a017"/>`);
      out.push(lead(0) + lead(1));
      break;
    }
    case "header2": {
      const minX = Math.min(pts[0][0], pts[1][0]) - 1.2;
      const maxX = Math.max(pts[0][0], pts[1][0]) + 1.2;
      out.push(`<rect x="${X(minX)}" y="${Y(cy - 1.2)}" width="${(maxX - minX) * S}" height="${2.4 * S}" rx="${0.4 * S}" fill="#212529" stroke="#000" stroke-width="1"/>`);
      for (const q of p.pins) {
        const [px, py] = mm(q.col, q.row);
        const col = q.net === "5V" ? "#e03131" : q.net === "ADC" ? "#f59f00" : "#212529";
        out.push(`<circle cx="${X(px)}" cy="${Y(py)}" r="${1.15 * S}" fill="${col}" stroke="#fff" stroke-width="1.5"/>`);
      }
      break;
    }
  }

  if (p.lab) {
    const [ldx, ldy] = p.lab;
    labelsToDraw.push({ x: cx + ldx, y: cy + ldy, ref: p.ref, val: p.label });
  }
}

// EXACT blue jumper wires from IEPE-supply-board.fzz
for (const [[c0, r0], [c1, r1]] of L.wires) {
  const [x0, y0] = mm(c0, r0);
  const [x1, y1] = mm(c1, r1);
  out.push(
    `<line x1="${X(x0)}" y1="${Y(y0)}" x2="${X(x1)}" y2="${Y(y1)}" stroke="#228be6" stroke-width="${0.95 * S}" stroke-linecap="round" opacity="0.9"/>`,
  );
  out.push(`<circle cx="${X(x0)}" cy="${Y(y0)}" r="${0.48 * S}" fill="#1864ab"/>`);
  out.push(`<circle cx="${X(x1)}" cy="${Y(y1)}" r="${0.48 * S}" fill="#1864ab"/>`);
}

// Labels on top with crisp white halo
const halo = `paint-order="stroke" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"`;
for (const lb of labelsToDraw) {
  out.push(`<text x="${X(lb.x)}" y="${Y(lb.y)}" font-size="${1.7 * S}" fill="#111" text-anchor="middle" font-weight="bold" ${halo}>${esc(lb.ref)}</text>`);
  if (lb.val)
    out.push(`<text x="${X(lb.x)}" y="${Y(lb.y) + 1.65 * S}" font-size="${1.35 * S}" fill="#333" text-anchor="middle" ${halo}>${esc(lb.val)}</text>`);
}

// Title block
out.push(
  `<text x="${PAD}" y="${bh * S + 2 * PAD + 14}" font-size="15" fill="#222" font-weight="bold">${esc(L.meta.title)} — rev ${esc(L.meta.rev)}</text>`,
);
out.push(
  `<text x="${PAD}" y="${bh * S + 2 * PAD + 30}" font-size="12" fill="#444">14x20 perfboard @ 2.54mm (est. ${bw.toFixed(1)} x ${bh.toFixed(1)}mm) — exact hole &amp; wire match to IEPE-supply-board.fzz</text>`,
);
out.push("</svg>");

mkdirSync(join(root, "renders"), { recursive: true });
writeFileSync(join(root, "renders/protoboard.svg"), out.join("\n"));
console.log("wrote renders/protoboard.svg");