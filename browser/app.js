"use strict";
const el = (id) => document.getElementById(id);
const letters = JSON.parse(el("letters").textContent);
const open = "《〈【（「“‘",
  close = "。．，、！：；？）》〉】」”’…";
const marks = {
  "\u0301": [
    [-2, 0],
    [2, 3],
  ],
  "\u0300": [
    [-2, 3],
    [2, 0],
  ],
  "\u0304": [
    [-3, 0],
    [3, 0],
  ],
  "\u030c": [
    [-3, 2],
    [0, 0],
    [3, 2],
  ],
};
let medians = {},
  seed = 12,
  state,
  active = 0;
function randomSource(initial) {
  let n = initial;
  return (a = 0, b = 1) => {
    n = (Math.imul(n, 1664525) + 1013904223) >>> 0;
    return a + ((b - a) * n) / 4294967296;
  };
}
const letter = (c) => /\p{L}/u.test(c);
function bounds(paths) {
  let lo = Infinity,
    hi = -Infinity;
  for (const { pts } of paths)
    for (const [x] of pts) {
      lo = Math.min(lo, x);
      hi = Math.max(hi, x);
    }
  return [lo, hi];
}
function cursive(token, r) {
  let paths = [],
    x = 0,
    base = 0,
    last,
    anchor,
    previous;
  const slant = r(0.54, 0.77),
    height = r(0.93, 1.07),
    load = r(0.9, 1.1);
  for (const c of token) {
    if (marks[c]) {
      if (!anchor) throw Error("Place a tone mark after a letter.");
      paths.push({
        pts: marks[c].map(([u, v]) => [anchor[0] + u, anchor[1] - v]),
        weight: load,
      });
      anchor = null;
      continue;
    }
    const variants = letters[c];
    let chosen = variants[Math.floor(r(0, variants.length))];
    if (previous === chosen && variants.length > 1)
      chosen = variants.find((f) => f !== previous);
    previous = chosen;
    const [advance, strokes, entry] = chosen;
    const caps = c === c.toUpperCase(),
      sy = height * r(0.9, 1.1),
      sx = r(0.89, 1.11);
    const lean =
      (slant + r(-0.08, 0.08)) * (letter(c) ? (caps ? 0.72 : 1) : 0.3);
    base = base * 0.6 + r(-0.53, 0.53);
    if (paths.length && !letter(c))
      x = Math.max(x, bounds(paths.slice(-4))[1] + 1.4);
    if (paths.length && "āáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜёйi".includes(c)) {
      for (const path of paths.slice(-4))
        for (const [a, b] of path.pts)
          if (b < -11)
            x = Math.max(
              x,
              a + 2.7 - sx * (advance * 0.48 - 3) - lean * sy * 9.5,
            );
    }
    anchor = letter(c)
      ? [x + sx * advance * 0.48 + lean * sy * 9, base - sy * (caps ? 21 : 14)]
      : null;
    const deep = r(0.82, 1.06);
    const drawn = strokes.map((line, i) => {
      const tick =
        i > 0 && line.every(([, v]) => v >= 13) && !"ТTПFZГБI".includes(c);
      return {
        weight: load,
        pts: line.map(([u, v]) => {
          v *= sy * (v < 0 ? deep : 1);
          return [
            x +
              sx * u +
              lean * (tick ? Math.min(v, sy * (caps ? 16 : 9.5)) : v) +
              r(-0.24, 0.24),
            base - v + r(-0.26, 0.26),
          ];
        }),
      };
    });
    const first = drawn[0].pts;
    if (last && entry !== null && r() < 0.96) {
      const target = first[entry],
        dx = target[0] - last[0],
        dy = target[1] - last[1];
      if (dx > -1.5 && dx < 16 && dy > -14 && dy < 5)
        paths.push({
          weight: 0.8 * load,
          pts: [
            last,
            [last[0] + 0.48 * dx, last[1] + 0.48 * dy + r(-0.25, 0.65)],
            target,
          ],
        });
    }
    last = letter(c) && first.at(-1)[1] > -6 ? first.at(-1) : null;
    paths.push(...drawn);
    x += sx * advance + r(-0.5, 0.5) + (caps ? 1.3 : 0);
  }
  const [lo, hi] = bounds(paths);
  return {
    width: hi - lo + 1,
    paths: paths.map(({ weight, pts }) => ({
      weight,
      pts: pts.map(([u, v]) => [u - lo, v]),
    })),
  };
}
function shape(c, r) {
  if (!medians[c]) return cursive(c, r);
  const factor = r(19.3, 20.6) / 1024,
    lean = r(0.07, 0.17),
    weight = Math.max(0.68, 1 - 0.014 * medians[c].length);
  const paths = medians[c].map((line) => ({
    weight,
    pts: line.map(([x, y]) => {
      const a = (x - 512) * factor,
        b = (y - 388) * factor;
      return [10 + a + lean * b + r(-0.09, 0.09), -8 - b + r(-0.1, 0.1)];
    }),
  }));
  return { width: 20, paths };
}
// Bind punctuation to its neighbour while allowing breaks between Hanzi.
function groups(line) {
  let parts = [],
    word = "",
    gap = false;
  const flush = () => {
    if (word) parts.push({ word, gap });
    word = "";
    gap = false;
  };
  for (const c of line) {
    if (/\s/u.test(c)) {
      flush();
      gap = true;
    } else if (
      medians[c] ||
      open.includes(c) ||
      close.includes(c) ||
      c === "〇"
    ) {
      const before = gap;
      flush();
      parts.push({ word: c, gap: before });
    } else word += c;
  }
  flush();
  const result = [];
  for (const item of parts) {
    const last = result.at(-1);
    if (last && (close.includes(item.word) || open.includes(last.parts.at(-1))))
      last.parts.push(item.word);
    else result.push({ gap: item.gap, parts: [item.word] });
  }
  return result;
}
function layout(text, paper) {
  const r = randomSource(seed),
    width = (paper[0] - 34) * 3.2;
  const bad = [
    ...new Set(
      [...text].filter(
        (c) => !(/\s/u.test(c) || marks[c] || letters[c] || medians[c]),
      ),
    ),
  ];
  if (bad.length) throw Error("Unsupported characters — " + bad.join(" "));
  const pages = [];
  let floor = new Map();
  let strokes = [],
    y = 80;
  for (const line of text.split(/\r\n?|\n/)) {
    let row = [],
      x = 0;
    function finish() {
      if (!row.length) {
        y += 32;
        return;
      }
      const left = r(48, 57),
        phase = r(0, 6.28);
      const placed = row.map(({ weight, pts }) => ({
        weight,
        pts: pts.map(([u, v]) => [
          u + left,
          v + 0.7 * Math.sin(phase + u / 47) + 0.32 * Math.sin(u / 12 + phase),
        ]),
      }));
      const bottom = new Map();
      let extra = 0;
      for (const path of placed) {
        for (let i = 1; i < path.pts.length; i++) {
          const [u, v] = path.pts[i - 1],
            [a, b] = path.pts[i];
          for (
            let col = Math.floor(Math.min(u, a) / 4);
            col <= Math.floor(Math.max(u, a) / 4);
            col++
          ) {
            if ((floor.get(col) || 0) + 2.5 > y + Math.min(v, b)) extra = 16;
            bottom.set(col, Math.max(bottom.get(col) || 0, b, v));
          }
        }
      }
      y += extra;
      if (y + Math.max(...bottom.values()) > (paper[1] - 12) * 3.2) {
        if (strokes.length) pages.push(strokes);
        strokes = [];
        floor.clear();
        y = 80;
      }
      for (const [col, low] of bottom) floor.set(col, y + low);
      for (const path of placed) {
        for (const pt of path.pts) pt[1] += y;
        strokes.push(path);
      }
      y += 32;
      x = 0;
      row = [];
    }
    for (const g of groups(line)) {
      const parts = g.parts.map((w) => shape(w, r)),
        w = parts.reduce((sum, p) => sum + p.width + 2, 0);
      if (w > width)
        throw Error(
          "Split this long word across lines — " +
            g.parts.join("").slice(0, 45),
        );
      if (row.length) x += g.gap ? r(12, 21) : 0;
      if (x + w > width) finish();
      for (const part of parts) {
        for (const { weight, pts } of part.paths)
          row.push({ weight, pts: pts.map(([a, b]) => [a + x, b]) });
        x += part.width + 2;
      }
    }
    finish();
  }
  if (strokes.length) pages.push(strokes);
  return pages;
}
// A page uses the same polylines for screen, PNG and vector PDF.
function smooth(points) {
  const out = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const [ax, ay] = points[i - 1],
      [x, y] = points[i],
      [bx, by] = points[i + 1];
    const f =
      (x - ax) * (bx - x) + (y - ay) * (by - y) <
      -0.68 * Math.hypot(x - ax, y - ay) * Math.hypot(bx - x, by - y)
        ? 0.09
        : 0.42;
    for (let j = 0; j <= 6; j++) {
      const u = f * (1 - j / 6) ** 2,
        v = f * (j / 6) ** 2;
      out.push([
        x + (ax - x) * u + (bx - x) * v,
        y + (ay - y) * u + (by - y) * v,
      ]);
    }
  }
  out.push(points.at(-1));
  return out;
}
function lines(index, draw) {
  const [w, h] = state.paper.map((n) => Math.floor(n / 5) * 16 - 32);
  if (state.grid) {
    for (let x = 32; x <= w; x += 16)
      draw(
        [
          [x, 32],
          [x, h],
        ],
        0.49,
        true,
      );
    for (let y = 32; y <= h; y += 16)
      draw(
        [
          [32, y],
          [w, y],
        ],
        0.49,
        true,
      );
  }
  for (const s of state.pages[index])
    draw(smooth(s.pts), s.weight * 0.84, false);
}
function preview() {
  const canvas = el("page"),
    ctx = canvas.getContext("2d");
  canvas.width = Math.round((state.paper[0] * 300) / 25.4);
  canvas.height = Math.round((state.paper[1] * 300) / 25.4);
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.scale(300 / 25.4 / 3.2, 300 / 25.4 / 3.2);
  ctx.lineCap = ctx.lineJoin = "round";
  lines(active, (pts, width, grid) => {
    ctx.strokeStyle = grid ? "#a6d0de" : "rgba(32,42,113,.86)";
    ctx.lineWidth = width;
    ctx.beginPath();
    for (const [x, y] of pts) ctx.lineTo(x, y);
    ctx.stroke();
  });
  const total = state.pages.length;
  el("counter").textContent = total
    ? "Page " + (active + 1) + " of " + total
    : "No pages";
  el("prev").disabled = !active;
  el("next").disabled = active + 1 >= total;
}
function update() {
  const paper = el("size").selectedIndex ? [215.9, 279.4] : [210, 297];
  state = {
    paper,
    grid: document.querySelector("input:checked").value === "grid",
    pages: [],
  };
  const text = el("note").value.normalize("NFC");
  el("error").textContent = "";
  try {
    if (text.trim()) state.pages = layout(text, paper);
  } catch (e) {
    el("error").textContent = e.message;
  }
  active = Math.min(active, Math.max(0, state.pages.length - 1));
  for (const id of ["pdf", "png", "vary"])
    el(id).disabled = !state.pages.length;
  if (!state.pages.length) state.pages.push([]);
  preview();
  if (el("pdf").disabled) el("counter").textContent = "No pages";
}
function pdf() {
  const [w, h] = state.paper.map((mm) => (mm * 72) / 25.4),
    scale = 72 / 25.4 / 3.2;
  const objects = ["<< /Type /Catalog /Pages 2 0 R >>", ""],
    kids = [];
  for (let i = 0; i < state.pages.length; i++) {
    const num = 3 + i * 2;
    kids.push(num + " 0 R");
    let stream = [scale, 0, 0, -scale, 0, h, "cm 1 J 1 j"].join(" ") + "\n";
    lines(i, (pts, width, grid) => {
      stream +=
        (grid ? "0.65 0.816 0.87" : "0.17 0.21 0.49") +
        " RG " +
        width.toFixed(3) +
        " w ";
      for (const [k, [x, y]] of pts.entries())
        stream += x.toFixed(2) + " " + y.toFixed(2) + (k ? " l " : " m ");
      stream += "S\n";
    });
    objects.push(
      "<< /Type /Page /Parent 2 0 R /Resources << >> /MediaBox [0 0 " +
        w +
        " " +
        h +
        "] /Contents " +
        (num + 1) +
        " 0 R >>",
      "<< /Length " + stream.length + " >>\nstream\n" + stream + "endstream",
    );
  }
  objects[1] =
    "<< /Type /Pages /Count " +
    kids.length +
    " /Kids [" +
    kids.join(" ") +
    "] >>";
  let out = "%PDF-1.4\n",
    offsets = "0000000000 65535 f \n";
  for (const [i, body] of objects.entries()) {
    offsets += String(out.length).padStart(10, "0") + " 00000 n \n";
    out += i + 1 + " 0 obj\n" + body + "\nendobj\n";
  }
  const start = out.length,
    count = objects.length + 1;
  out +=
    "xref\n0 " +
    count +
    "\n" +
    offsets +
    "trailer\n<< /Size " +
    count +
    " /Root 1 0 R >>\nstartxref\n" +
    start +
    "\n%%EOF\n";
  return new Blob([out], { type: "application/pdf" });
}
function download(blob, name) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}
// Set 300 dpi even in browsers that omit density or write a 96 dpi pHYs.
async function printPng(blob) {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  const view = new DataView(bytes.buffer);
  const density = new Uint8Array([
    0, 0, 0, 9, 112, 72, 89, 115, 0, 0, 46, 35, 0, 0, 46, 35, 1, 120, 165, 63,
    118,
  ]);
  const chunks = [bytes.slice(0, 8)];
  for (let offset = 8; offset < bytes.length;) {
    const end = offset + 12 + view.getUint32(offset);
    const name = String.fromCharCode(...bytes.slice(offset + 4, offset + 8));
    if (name !== "pHYs") chunks.push(bytes.subarray(offset, end));
    if (name === "IHDR") chunks.push(density);
    offset = end;
  }
  return new Blob(chunks, { type: "image/png" });
}
async function init() {
  const data = Uint8Array.from(atob(el("hanzi").textContent), (c) =>
    c.charCodeAt(0),
  );
  const stream = new Blob([data])
    .stream()
    .pipeThrough(new DecompressionStream("gzip"));
  medians = (await new Response(stream).json()).strokes;
  el("next").onclick = () => {
    active++;
    preview();
  };
  el("prev").onclick = () => {
    active--;
    preview();
  };
  el("vary").onclick = () => {
    seed++;
    update();
  };
  el("clear").onclick = () => {
    el("note").value = "";
    el("note").focus();
    update();
  };
  el("pdf").onclick = () => download(pdf(), "notebook.pdf");
  el("png").onclick = () => {
    const name = "page-" + (active + 1) + ".png";
    el("page").toBlob(async (b) => download(await printPng(b), name));
  };
  document
    .querySelectorAll("textarea,select,input")
    .forEach((control) => control.addEventListener("input", update));
  update();
}
init().catch(() => {
  el("counter").textContent = "";
  el("error").textContent =
    "Open this file in a current browser with gzip support.";
});
