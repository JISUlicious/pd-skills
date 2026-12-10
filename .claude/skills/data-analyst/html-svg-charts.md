# Interactive Charts Without Plotly — HTML, JS and SVG

Plotly is the default (`visualization.md`). When it can't be used, build
the interactive chart as one HTML page that draws SVG with a little plain
JavaScript. Don't fall back to a static PNG: the reader still gets hover,
a zoomable value axis and a table view. The nested box plot keeps the
stacked header described in `nested-box-plot.md` in this route too.

## Contents

- When to use it
- Page rules
- Nested box plot — HTML, JS and SVG
- Other charts with the same pieces
- Check before handing it over

## When to use it

- Plotly isn't installed and can't be (no network, a locked environment).
- The file has to stay small. A Plotly file carries ~4.8 MB of plotly.js,
  and some previewers, phone apps especially, show a multi-MB HTML file as
  source text. This page is tens of KB.
- The viewer blocks outside scripts, so a CDN copy of plotly.js would leave
  a blank page.
- The reader needs something Plotly can't do (typed ranges, editable cut
  points; `nested-box-plot.md` § Without Plotly). Extend this recipe for it.

## Page rules

- **One self-contained file.** Inline CSS and JS, data embedded as JSON, no
  `<script src>`, no fonts or images fetched from anywhere.
- **Data in, drawing in the browser.** Python computes every number
  (quantiles, flags, header cells) and writes it as JSON. The page only
  draws, so its numbers match the reported table.
- **Escape the JSON** with `.replace("</", "<\\/")`, so a label containing
  `</script>` can't end the script early. Put text into the page with
  `textContent`, never `innerHTML`.
- **Viewport tag**, so a phone doesn't shrink the page, and a redraw on
  resize, so the chart fits any width.
- **Interaction.** A tooltip on hover with a mouse and on tap on a touch
  screen. The value axis can be zoomed, panned and reset; the category axis
  stays fixed. A table view under the chart.
- **Long labels** are cut with "…" to fit their cell, and the tooltip
  shows them in full.

## Nested box plot — HTML, JS and SVG

This reuses `plot_df`, `order`, `leaves`, `spans()`, `nf`, `names`,
`factors`, `responses`, `box_stats()` and `beyond_whiskers()` from
`nested-box-plot.md`. The boxes come from `box_stats()`, so they use the
same quantile rule as the reported table, and the accent points are
flagged with that rule too.

The page is one template string, `PAGE`. The Python after it fills in
the data.

```python
PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
body{font:13px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;margin:12px;color:#1a1a1a;background:#fff}
h1{font-size:16px;margin:0} #note,.note{color:#666;font-size:12px;margin:2px 0 6px}
svg{display:block;user-select:none} svg text{font-size:12px;fill:#1a1a1a}
.small{font-size:10.5px;fill:#666} .name{fill:#666} .grid{stroke:#eee} .strip{cursor:ns-resize;touch-action:none}
.btn rect{fill:#fff;stroke:#ccc} .btn{cursor:pointer}
#tip{position:fixed;display:none;pointer-events:none;white-space:pre-line;background:#fff;border:1px solid #bbb;
     border-radius:4px;padding:4px 7px;font-size:12px;max-width:300px;box-shadow:0 1px 4px #0002}
table{border-collapse:collapse;font-size:12px;margin-top:6px} td,th{padding:2px 8px;border-bottom:1px solid #eee;text-align:right}
td:first-child,th:first-child{text-align:left}
</style></head><body>
<h1 id="title"></h1><div id="note"></div><div id="legend" class="note"></div><div id="chart"></div>
<details><summary>Table view</summary><div id="table"></div></details>
<div id="tip"></div>
<script>
const D = __DATA__;
const NS = "http://www.w3.org/2000/svg", BASE = "#0072B2", ACCENT = "#E69F00", INK = "#262626";
const chart = document.getElementById("chart"), tip = document.getElementById("tip");
const NL = D.paths.length, NF = D.factors.length;
const fmt = v => String(Number(v.toPrecision(4)));
const auto = D.panels.map(autoRange), view = auto.map(r => r.slice());
const jit = D.panels.map(p => p.points.map((_, j) => ((Math.sin(j * 12.9898) * 43758.5453 % 1) + 1) % 1 - 0.5));

function autoRange(p) {                 // 0.5–99.5 % of the points, widened to every whisker
  const v = p.points.map(q => q[1]).sort((a, b) => a - b), q = f => v[Math.round(f * (v.length - 1))];
  let lo = q(0.005), hi = q(0.995);
  p.boxes.forEach(b => { if (b.n >= 5) { lo = Math.min(lo, b.whisker_lo); hi = Math.max(hi, b.whisker_hi); } });
  const pad = (hi - lo) * 0.05 || 1;
  return [lo - pad, hi + pad];
}
function ticks(lo, hi, n) {
  const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), m = raw / p;
  const step = p * (m < 1.5 ? 1 : m < 3 ? 2 : m < 7 ? 5 : 10), out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) out.push(Math.round(v / step) * step);
  return out;
}
function el(tag, attrs, parent, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text != null) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
function fitText(t, full, maxW) {      // cut with "…" to fit maxW px; true if cut
  t.textContent = full;
  if (t.getComputedTextLength() <= maxW) return false;
  let lo = 0, hi = full.length;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    t.textContent = full.slice(0, mid).trimEnd() + "…";
    if (t.getComputedTextLength() <= maxW) lo = mid; else hi = mid - 1;
  }
  t.textContent = full.slice(0, lo).trimEnd() + "…";
  return true;
}
function showTip(e, text) {
  tip.textContent = text; tip.style.display = "block";
  tip.style.left = Math.max(4, Math.min(e.clientX + 12, innerWidth - tip.offsetWidth - 4)) + "px";
  tip.style.top = Math.max(4, e.clientY - tip.offsetHeight - 10) + "px";
}
function hoverTip(node, text) {        // hover with a mouse, tap on a touch screen
  node.addEventListener("pointermove", e => showTip(e, text()));
  node.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") tip.style.display = "none"; });
  node.addEventListener("pointerdown", e => { e.stopPropagation(); showTip(e, text()); });
}
document.addEventListener("pointerdown", () => { tip.style.display = "none"; });
let raf = 0;
const redraw = () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(draw); };
addEventListener("resize", redraw);

function draw() {
  const W = chart.clientWidth, narrow = W < 560;
  const ML = narrow ? 66 : 108, MR = 8, pw = W - ML - MR, lw = pw / NL;
  const rowH = d => d === NF - 1 ? 38 : 26;
  const HH = D.factors.reduce((s, _, d) => s + rowH(d), 0), PH = narrow ? 230 : 280, GAP = 30;
  const H = HH + D.panels.length * (PH + GAP) + 4;
  chart.replaceChildren(); tip.style.display = "none";
  const svg = el("svg", {width: W, height: H}, chart);
  const X = i => ML + (i + 0.5) * lw;
  const widthOf = s => { const t = el("text", {}, svg, s), w = t.getComputedTextLength(); t.remove(); return w; };
  const leafCells = D.cells.filter(c => c.row === NF - 1), keys = [...new Set(leafCells.map(c => c.label))];
  const numbered = leafCells.some(c => widthOf(c.label) > lw - 8);   // too narrow: 1, 2, 3 and a legend
  document.getElementById("legend").textContent = numbered
    ? `${D.factors[NF - 1]}: ` + keys.map((k, i) => `${i + 1} = ${k}`).join(" · ") : "";

  let y = 0;                            // the header: one row per factor, outermost on top
  D.factors.forEach((name, d) => {
    const h = rowH(d), leaf = d === NF - 1;
    D.cells.filter(c => c.row === d).forEach(c => {
      const x0 = ML + c.x0 * lw, w = (c.x1 - c.x0 + 1) * lw, g = el("g", {}, svg);
      el("rect", {x: x0 + 1.5, y: y + 1.5, width: Math.max(0, w - 3), height: h - 3, rx: 2,
                  fill: d === 0 ? "#e4e4e4" : "#f0f0f0"}, g);
      const t = el("text", {x: x0 + w / 2, y: y + (leaf ? 16 : h / 2 + 4), "text-anchor": "middle"}, g);
      const cut = fitText(t, leaf && numbered ? String(keys.indexOf(c.label) + 1) : c.label, w - 8);
      if (leaf) {
        fitText(el("text", {x: x0 + w / 2, y: y + 31, "text-anchor": "middle", class: "small"}, g),
                numbered ? String(D.n[c.x0]) : `n=${D.n[c.x0]}`, w - 4);
        hoverTip(g, () => `${D.paths[c.x0]}\nn=${D.n[c.x0]}`);
      } else if (cut) hoverTip(g, () => c.label);
    });
    const t = el("text", {x: ML - 6, y: y + h / 2 + 4, "text-anchor": "end", class: "name"}, svg);
    if (fitText(t, name, ML - 10)) hoverTip(t, () => name);
    y += h;
  });

  const bounds = [];                    // strong lines between outer cells, faint between inner ones
  for (let d = 0; d < NF - 1; d++)
    D.cells.filter(c => c.row === d && c.x1 < NL - 1).forEach(c => bounds.push([ML + (c.x1 + 1) * lw, d === 0]));

  D.panels.forEach((p, k) => {
    const top = HH + GAP + k * (PH + GAP), [lo, hi] = view[k];
    const Y = v => top + PH - (v - lo) / (hi - lo) * PH;
    const g = el("g", {}, svg);
    el("rect", {x: ML, y: top, width: pw, height: PH, fill: "transparent"}, g);
    ticks(lo, hi, 5).forEach(v => {
      el("line", {x1: ML, x2: ML + pw, y1: Y(v), y2: Y(v), class: "grid"}, g);
      el("text", {x: ML - 6, y: Y(v) + 4, "text-anchor": "end", class: "small"}, g, fmt(v));
    });
    bounds.forEach(([bx, strong]) => el("line", {x1: bx, x2: bx, y1: top, y2: top + PH,
      stroke: strong ? "#a8a8a8" : "#e0e0e0", "stroke-width": strong ? 1.5 : 1}, g));
    const yt = el("text", {transform: `translate(13,${top + PH / 2}) rotate(-90)`, "text-anchor": "middle"}, g);
    if (fitText(yt, p.name, PH - 10)) hoverTip(yt, () => p.name);

    const clip = el("clipPath", {id: `clip${k}`}, svg);
    el("rect", {x: ML, y: top, width: pw, height: PH}, clip);
    const marks = el("g", {"clip-path": `url(#clip${k})`}, g);
    p.points.forEach(([i, v, out], j) => {      // 1. every point; accent beyond the whiskers
      if (v < lo || v > hi) return;
      const c = el("circle", {cx: X(i) + jit[k][j] * Math.min(lw * 0.44, 48), cy: Y(v), r: out ? 3.5 : narrow ? 2.5 : 3,
                              fill: out ? ACCENT : BASE, "fill-opacity": out ? 0.95 : 0.45}, marks);
      hoverTip(c, () => `${D.paths[i]}\n${p.name} = ${fmt(v)}`);
    });
    p.boxes.forEach((b, i) => {                 // 2. the box on top, halo first; n < 5 gets points only
      if (b.n < 5) return;
      const x = X(i), bw = Math.min(lw * 0.55, 60), c = bw / 4;
      const body = `M${x - bw / 2},${Y(b.q1)}H${x + bw / 2}V${Y(b.q3)}H${x - bw / 2}Z` +
        `M${x},${Y(b.q3)}V${Y(b.whisker_hi)}M${x},${Y(b.q1)}V${Y(b.whisker_lo)}` +
        `M${x - c},${Y(b.whisker_hi)}H${x + c}M${x - c},${Y(b.whisker_lo)}H${x + c}`;
      const med = `M${x - bw / 2},${Y(b.median)}H${x + bw / 2}`;
      el("path", {d: body, fill: "none", stroke: "#fff", "stroke-width": 3}, marks);
      el("path", {d: med, stroke: "#fff", "stroke-width": 3.8}, marks);
      el("path", {d: body, fill: "none", stroke: INK, "stroke-width": 1}, marks);
      el("path", {d: med, stroke: INK, "stroke-width": 1.8}, marks);
      const hit = el("rect", {x: x - bw / 2, y: Y(b.q3), width: bw, height: Math.max(4, Y(b.q1) - Y(b.q3)),
                              fill: "transparent"}, marks);
      hoverTip(hit, () => `${D.paths[i]}\nn=${b.n}\nmedian ${fmt(b.median)} · mean ${fmt(b.mean)}` +
                          `\nQ1–Q3 ${fmt(b.q1)}–${fmt(b.q3)}`);
    });
    const off = {};                             // points outside the view: a triangle and a count
    p.points.forEach(([i, v]) => {
      if (v < lo || v > hi) ((off[i] ??= {above: [], below: []})[v > hi ? "above" : "below"]).push(v);
    });
    Object.entries(off).forEach(([i, o]) => ["above", "below"].forEach(side => {
      const vs = o[side];
      if (!vs.length) return;
      const x = X(+i), up = side === "above", e = up ? top + 2 : top + PH - 2, b = up ? e + 8 : e - 8;
      const m = el("g", {}, g);
      el("path", {d: `M${x - 5},${b}L${x + 5},${b}L${x},${e}Z`, fill: ACCENT}, m);
      el("text", {x: x + 7, y: up ? b : b + 4, class: "small"}, m, vs.length);
      hoverTip(m, () => `${D.paths[i]}\n${vs.length} ${side} the view: ` +
                        vs.slice(0, 10).map(fmt).join(", ") + (vs.length > 10 ? " …" : ""));
    }));

    const zoom = (f, cy) => {                   // f < 1 zooms in around value cy
      const [a, z] = view[k], c = cy ?? (a + z) / 2;
      view[k] = [c - (c - a) * f, c + (z - c) * f]; redraw();
    };
    const valueAt = e => lo + (top + PH - (e.clientY - svg.getBoundingClientRect().top)) / PH * (hi - lo);
    const strip = el("rect", {x: 0, y: top, width: ML, height: PH, fill: "transparent", class: "strip"}, g);
    strip.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(e.deltaY * 0.002), valueAt(e)); },
                           {passive: false});
    g.addEventListener("wheel", e => {          // ctrl/cmd + scroll zooms over the plot as well
      if (!(e.ctrlKey || e.metaKey)) return;
      e.preventDefault(); zoom(Math.exp(e.deltaY * 0.004), valueAt(e));
    }, {passive: false});
    strip.addEventListener("pointerdown", e => { // drag the axis strip to pan
      e.preventDefault(); e.stopPropagation();
      const y0 = e.clientY, r0 = view[k].slice();
      const move = ev => { const dv = (ev.clientY - y0) / PH * (r0[1] - r0[0]); view[k] = [r0[0] + dv, r0[1] + dv]; redraw(); };
      const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
      addEventListener("pointermove", move); addEventListener("pointerup", up);
    });
    g.addEventListener("dblclick", () => { view[k] = auto[k].slice(); redraw(); });
    [["+", () => zoom(0.8)], ["−", () => zoom(1.25)], ["auto", () => { view[k] = auto[k].slice(); redraw(); }]]
      .forEach(([label, act], j) => {           // buttons for touch screens
        const bx = ML + pw - (3 - j) * 34, b = el("g", {class: "btn"}, g);   // in the gap above the panel
        el("rect", {x: bx, y: top - 25, width: 31, height: 20, rx: 3}, b);
        el("text", {x: bx + 15.5, y: top - 11, "text-anchor": "middle", class: "small"}, b, label);
        b.addEventListener("pointerdown", e => e.stopPropagation());
        b.addEventListener("click", act);
      });
  });
}

function table() {
  const t = document.createElement("table"), row = cells => {
    const r = t.insertRow(); cells.forEach(v => { r.insertCell().textContent = v; });
  };
  row(["leaf", ...D.panels.flatMap(p => [`${p.name} n`, `${p.name} median`, `${p.name} Q1–Q3`])]);
  D.paths.forEach((path, i) => row([path, ...D.panels.flatMap(p => {
    const b = p.boxes[i];
    return [b.n, fmt(b.median), `${fmt(b.q1)}–${fmt(b.q3)}`];
  })]));
  document.getElementById("table").append(t);
}
document.getElementById("title").textContent = D.title;
document.getElementById("note").textContent = D.note;
table(); draw();
</script></body></html>"""
```

```python
import html, json

def panel(resp):
    """One response: box stats per leaf and every point as [leaf, value, beyond whiskers]."""
    st = plot_df.groupby("path")[resp].apply(box_stats).unstack().reindex(order)
    flag = plot_df.groupby("path")[resp].transform(beyond_whiskers, method="weibull")
    pos = plot_df["path"].map({p: i for i, p in enumerate(order)})
    keys = ["n", "q1", "median", "q3", "mean", "whisker_lo", "whisker_hi"]
    return {"name": resp,
            "boxes": [{k: round(float(b[k]), 6) for k in keys} for b in st.to_dict("records")],
            "points": [[int(i), round(float(v), 6), int(f)]
                       for i, v, f in zip(pos, plot_df[resp], flag)]}

payload = {
    "title": f"{' / '.join(responses)} by {' › '.join(factors)}",
    "note": "dark box over the points · orange = beyond the 1.5×IQR whiskers · "
            "drag or scroll the value axis to pan or zoom, double-click to reset",
    "factors": [names[f] for f in factors],
    "paths": order,
    "n": leaves["n"].astype(int).tolist(),
    "cells": [{"row": d, "x0": int(s.x0), "x1": int(s.x1), "label": str(s.label)}
              for d in range(nf) for s in spans(d).itertuples()],
    "panels": [panel(r) for r in responses],
}
data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
page = PAGE.replace("__TITLE__", html.escape(payload["title"])).replace("__DATA__", data)
with open("nested_box_svg.html", "w", encoding="utf-8") as fh:
    fh.write(page)
```

- **Header.** One row per factor, outermost on top, factor names in the left
  column, each cell spanning exactly its leaves. These are the rows that
  `spans()` returns, so the header has the same structure as the Plotly and
  matplotlib versions.
- **Long labels.** `fitText` cuts a label that is wider than its cell
  with "…". Hovering or tapping the cell shows the full label; a leaf
  cell shows its whole path and n. The factor names and the response
  titles are cut the same way. When even the leaf labels don't fit (a
  phone, many leaves), the leaf row switches to 1, 2, 3 with n under them,
  and a legend line above the chart spells the numbers out.
- **Value axis.** Scroll or drag the axis strip left of each panel to zoom
  or pan it. Ctrl/cmd + scroll zooms over the plot, a double-click returns
  to the starting range, and the +, − and auto buttons do the same on a
  phone. Points outside the view become a triangle at the edge with a
  count; its tooltip lists their values. The categories never move, so the
  header stays on its boxes.
- **Size.** About 15 KB plus the data. Rounding values to six decimals
  keeps the JSON small; past ~20,000 points, draw a sample of the
  points and say so in the note, and keep the boxes from the full data.

## Other charts with the same pieces

`el`, `fitText`, `showTip`/`hoverTip`, `ticks`, `autoRange` and the zoom
code above carry over to other charts. Keep the page rules and change what
`draw()` puts in the SVG.

| Chart | Marks | Hover | Value-axis zoom |
|---|---|---|---|
| Line / time series | one `path` per series, 2 px | a crosshair at the nearest x with every series' value | y, as above; x zoom only if the reader needs a time window |
| Scatter | `circle` r ≈ 3, opacity ~0.45 | the point's label and both values | both axes, one strip per axis |
| Bar | `rect` from the baseline | the bar's category and value | none: bars start at zero |
| Histogram | `rect` per bin | the bin edges and count | none; offer a bin-width input instead |

The colour, label and legend rules in `visualization.md` § Visualization
Best Practices apply unchanged.

## Check before handing it over

- Open the file in a browser at a desktop width and at ~375 px. Look for
  overlapping labels, a header cell off its boxes, or a cut label without
  its tooltip.
- Hover a box and compare its median and Q1–Q3 with the `stats` table.
- Scroll the value axis, then double-click; the view returns to the start.
- The browser console shows no errors.
