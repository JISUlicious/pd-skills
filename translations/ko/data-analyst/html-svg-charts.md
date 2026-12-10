# Plotly 없는 인터랙티브 차트 — HTML, JS, SVG

기본은 Plotly입니다(`visualization.md`). Plotly를 쓸 수 없으면, 약간의 일반
JavaScript로 SVG를 그리는 HTML 페이지 하나로 인터랙티브 차트를 만듭니다. 정적
PNG로 물러서지 않습니다. 읽는 사람은 여전히 호버, 확대·축소되는 값 축, 표 보기를
얻습니다. 중첩 박스플롯은 이 경로에서도 `nested-box-plot.md`에서 설명한 계층
헤더를 그대로 유지합니다.

## 목차

- 언제 쓰는가
- 페이지 규칙
- 중첩 박스플롯 — HTML, JS, SVG
- 같은 부품으로 만드는 다른 차트
- 넘기기 전에 확인할 것

## 언제 쓰는가

- Plotly가 설치돼 있지 않고 설치할 수도 없을 때(네트워크 없음, 잠긴 환경).
- 파일이 작아야 할 때. Plotly 파일에는 plotly.js ~4.8 MB가 들어가고, 일부
  미리보기, 특히 휴대폰 앱은 수 MB짜리 HTML 파일을 소스 코드로 보여 줍니다. 이
  페이지는 수십 KB입니다.
- 뷰어가 외부 스크립트를 막아서, CDN의 plotly.js를 쓰면 빈 페이지가 될 때.
- 읽는 사람에게 Plotly로 안 되는 기능이 필요할 때(범위 직접 입력, 구간 경계
  편집; `nested-box-plot.md` § Plotly 없이). 이 레시피를 확장해서 만듭니다.

## 페이지 규칙

- **자체 완결형 파일 하나.** CSS와 JS는 인라인, 데이터는 JSON으로 넣고,
  `<script src>`도, 어디서 가져오는 글꼴이나 이미지도 없습니다.
- **데이터는 넣고, 그리기는 브라우저에서.** 모든 숫자(분위수, 강조 표시, 헤더
  칸)는 Python이 계산해 JSON으로 씁니다. 페이지는 그리기만 하므로 숫자가 보고용
  표와 일치합니다.
- **JSON 이스케이프.** `.replace("</", "<\\/")`로 이스케이프해서 `</script>`가 든
  라벨이 스크립트를 일찍 끝내지 못하게 합니다. 페이지에 글자를 넣을 때는
  `innerHTML`이 아니라 `textContent`를 씁니다.
- **viewport 태그**로 휴대폰이 페이지를 축소하지 않게 하고, 크기가 바뀌면 다시
  그려 어떤 폭에도 맞춥니다.
- **상호작용.** 마우스는 호버, 터치 화면은 탭으로 툴팁을 띄웁니다. 값 축은
  확대·축소·이동하고 되돌릴 수 있으며, 범주 축은 고정합니다. 차트 아래에 표
  보기를 둡니다.
- **긴 라벨**은 칸에 맞게 "…"로 줄이고, 툴팁에 전체를 보여 줍니다.

## 중첩 박스플롯 — HTML, JS, SVG

`nested-box-plot.md`의 `plot_df`, `order`, `leaves`, `spans()`, `nf`, `names`,
`factors`, `responses`, `box_stats()`, `beyond_whiskers()`를 그대로 씁니다. 박스는
`box_stats()`로 계산하므로 보고용 표와 같은 분위수 규칙을 쓰고, 강조할 점도 같은
규칙으로 고릅니다.

페이지는 템플릿 문자열 하나(`PAGE`)이고, 그 뒤의 Python이 데이터를 채웁니다.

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

function autoRange(p) {                 // 점의 0.5–99.5 %, 모든 수염이 들어가게 넓힘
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
function fitText(t, full, maxW) {      // maxW px에 맞게 "…"로 줄임; 줄였으면 true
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
function hoverTip(node, text) {        // 마우스는 호버, 터치 화면은 탭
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
  const numbered = leafCells.some(c => widthOf(c.label) > lw - 8);   // 너무 좁음: 1, 2, 3과 범례
  document.getElementById("legend").textContent = numbered
    ? `${D.factors[NF - 1]}: ` + keys.map((k, i) => `${i + 1} = ${k}`).join(" · ") : "";

  let y = 0;                            // 헤더: 인자마다 한 줄, 가장 바깥이 맨 위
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

  const bounds = [];                    // 바깥 칸 사이는 진한 선, 안쪽 칸 사이는 옅은 선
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
    p.points.forEach(([i, v, out], j) => {      // 1. 모든 점; 수염 밖은 강조색
      if (v < lo || v > hi) return;
      const c = el("circle", {cx: X(i) + jit[k][j] * Math.min(lw * 0.44, 48), cy: Y(v), r: out ? 3.5 : narrow ? 2.5 : 3,
                              fill: out ? ACCENT : BASE, "fill-opacity": out ? 0.95 : 0.45}, marks);
      hoverTip(c, () => `${D.paths[i]}\n${p.name} = ${fmt(v)}`);
    });
    p.boxes.forEach((b, i) => {                 // 2. 맨 위에 박스, 헤일로 먼저; n < 5는 점만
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
    const off = {};                             // 화면 밖 점: 삼각형과 개수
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

    const zoom = (f, cy) => {                   // f < 1이면 값 cy를 중심으로 확대
      const [a, z] = view[k], c = cy ?? (a + z) / 2;
      view[k] = [c - (c - a) * f, c + (z - c) * f]; redraw();
    };
    const valueAt = e => lo + (top + PH - (e.clientY - svg.getBoundingClientRect().top)) / PH * (hi - lo);
    const strip = el("rect", {x: 0, y: top, width: ML, height: PH, fill: "transparent", class: "strip"}, g);
    strip.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(e.deltaY * 0.002), valueAt(e)); },
                           {passive: false});
    g.addEventListener("wheel", e => {          // ctrl/cmd + 스크롤은 그림 위에서도 확대·축소
      if (!(e.ctrlKey || e.metaKey)) return;
      e.preventDefault(); zoom(Math.exp(e.deltaY * 0.004), valueAt(e));
    }, {passive: false});
    strip.addEventListener("pointerdown", e => { // 축 영역을 끌면 이동
      e.preventDefault(); e.stopPropagation();
      const y0 = e.clientY, r0 = view[k].slice();
      const move = ev => { const dv = (ev.clientY - y0) / PH * (r0[1] - r0[0]); view[k] = [r0[0] + dv, r0[1] + dv]; redraw(); };
      const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
      addEventListener("pointermove", move); addEventListener("pointerup", up);
    });
    g.addEventListener("dblclick", () => { view[k] = auto[k].slice(); redraw(); });
    [["+", () => zoom(0.8)], ["−", () => zoom(1.25)], ["auto", () => { view[k] = auto[k].slice(); redraw(); }]]
      .forEach(([label, act], j) => {           // 터치 화면용 버튼
        const bx = ML + pw - (3 - j) * 34, b = el("g", {class: "btn"}, g);   // 패널 위 틈에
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

- **헤더.** 인자마다 한 줄, 가장 바깥 인자가 맨 위, 인자 이름은 왼쪽 열에 두고,
  각 칸은 자기 칸들의 폭을 정확히 덮습니다. `spans()`가 돌려주는 줄 그대로라서,
  헤더 구조가 Plotly·matplotlib 버전과 같습니다.
- **긴 라벨.** `fitText`가 칸보다 긴 라벨을 "…"로 줄입니다. 그 칸에 마우스를
  올리거나 탭하면 전체 라벨이 보이고, 칸 줄 셀은 경로 전체와 n을 보여 줍니다.
  인자 이름과 응답 제목도 같은 방식으로 줄입니다. 칸 라벨조차 들어가지 않으면
  (휴대폰, 칸이 많을 때) 칸 줄이 1, 2, 3과 그 아래 n으로 바뀌고, 차트 위 범례
  한 줄이 번호의 뜻을 풀어 씁니다.
- **값 축.** 각 패널 왼쪽의 축 영역에서 스크롤하거나 끌면 확대·축소하거나
  이동합니다. 그림 위에서는 ctrl/cmd + 스크롤로 확대·축소하고, 더블클릭하면 처음
  범위로 돌아가며, 휴대폰에서는 +, −, auto 버튼이 같은 일을 합니다. 화면 밖 점은
  가장자리의 삼각형과 개수가 되고, 그 툴팁에 값이 나옵니다. 범주는 움직이지
  않으므로 헤더가 박스 위에 머뭅니다.
- **크기.** 데이터를 빼면 15 KB 안팎입니다. 값을 소수 여섯째 자리로 반올림하면
  JSON이 작아집니다. 점이 ~20,000개를 넘으면 점은 표본만 그리고 메모에 밝히되,
  박스는 전체 데이터로 계산합니다.

## 같은 부품으로 만드는 다른 차트

위의 `el`, `fitText`, `showTip`/`hoverTip`, `ticks`, `autoRange`와 확대·축소
코드는 다른 차트에도 그대로 씁니다. 페이지 규칙은 지키고, `draw()`가 SVG에 넣는
것만 바꿉니다.

| 차트 | 표시 | 호버 | 값 축 확대·축소 |
|---|---|---|---|
| 선 / 시계열 | 계열마다 `path` 하나, 2 px | 가장 가까운 x의 십자선과 모든 계열의 값 | 위와 같이 y; x 확대는 읽는 사람이 기간을 골라 봐야 할 때만 |
| 산점도 | `circle` r ≈ 3, 불투명도 ~0.45 | 점의 라벨과 두 값 | 두 축 모두, 축마다 영역 하나 |
| 막대 | 기준선에서 시작하는 `rect` | 막대의 범주와 값 | 없음: 막대는 0에서 시작 |
| 히스토그램 | 구간마다 `rect` | 구간 경계와 개수 | 없음; 대신 구간 폭 입력칸 |

`visualization.md` § 시각화 모범 사례의 색, 라벨, 범례 규칙은 그대로 적용합니다.

## 넘기기 전에 확인할 것

- 데스크톱 폭과 ~375 px 폭의 브라우저에서 파일을 엽니다. 겹친 라벨, 박스에서
  어긋난 헤더 칸, 툴팁 없이 줄어든 라벨이 없는지 봅니다.
- 박스에 호버해 중앙값과 Q1–Q3를 `stats` 표와 비교합니다.
- 값 축을 스크롤한 뒤 더블클릭하면 처음 화면으로 돌아오는지 봅니다.
- 브라우저 콘솔에 오류가 없어야 합니다.
