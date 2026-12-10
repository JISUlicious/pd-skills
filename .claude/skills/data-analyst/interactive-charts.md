# Interactive Charts in Any Tool

Charts in this skill are interactive. The reader hovers for exact values,
zooms the value axis and resets it. That is the requirement; the tool is a
choice. Plotly is the default, because in Python it does most of this out
of the box (`visualization.md`). When the situation calls for another
library, another language or a page written by hand, use it, as long as the
result meets the contract below. A static image is the exception, for a
deliverable that has to be static.

## Contents

- Choosing the tool
- The contract — what every interactive chart does
- Chart rules go with the chart, not the tool
- How common tools meet the contract
- Check before handing it over
- When the deliverable has to be static

## Choosing the tool

| Situation | Tool |
|---|---|
| Analysis in Python, nothing special | Plotly (`visualization.md`) |
| Plotly can't be installed, or the file must stay small | Hand-built HTML, JS and SVG (`html-svg-charts.md`), or another library that is installed |
| The work already lives in another library or language: Bokeh or Altair in Python, R, a JavaScript app (D3, ECharts, Vega-Lite), a BI dashboard | That tool, so the chart fits where it will be used |
| The chart needs something the current tool can't do: typed ranges, editable cut points, linked views, a custom layout | A tool that can, or a hand-built page |
| The user names a tool | That tool |

File size depends on the library's JavaScript, which goes inside the file.
For one small scatter: Plotly ~4.8 MB, Bokeh ~1.4 MB, Altair ~0.9 MB, a
hand-built page ~15 KB plus the data. Some previewers, phone apps
especially, show a multi-MB HTML file as source text. Use one library per
deliverable, because a report that mixes libraries carries each one's
JavaScript.

## The contract — what every interactive chart does

Whatever draws it, an interactive chart does all of these:

1. **Hover and tap show exact values.** A mark's tooltip gives what it is
   (series, category path) and its values, with n for a group. On a touch
   screen a tap shows the same tooltip.
2. **The value axis zooms, pans and resets.** The category axis stays
   fixed, so labels stay on their marks. Zooming changes the view only,
   never the statistics. Points outside the view are marked at the edge
   with a count, or the caption says to zoom out to see them.
3. **One self-contained file.** The library's JavaScript and the data go
   inside the file: no CDN, no `<script src>`, no fonts fetched from
   anywhere. It opens offline and in viewers that block outside scripts.
4. **It fits the screen.** A viewport tag, a width that follows the window,
   and a relayout on resize. On a phone, no toolbar or legend covers the
   title or the data.
5. **Long labels fit their space.** Text wider than its slot ends in "…",
   and the tooltip gives it in full.
6. **Its numbers match the report.** Compute statistics (quantiles,
   flags, fitted lines) once in the analysis code and pass them to the
   chart, or confirm that the tool computes them with the same rule.
   Quantile rules differ between tools (table in `nested-box-plot.md`).
7. **The numbers behind it can be reached.** Hover covers single values; a
   table in the report or under the chart covers the full set.

## Chart rules go with the chart, not the tool

The chart rules in the other references describe what is drawn, not which
library draws it. Box plots carry every point with the box on top
(`visualization.md` § Visualization Best Practices). A nested box plot keeps
its stacked header above the plot, built from `leaves` and `spans()`
(`nested-box-plot.md`). When a tool lacks something a rule needs, such as a
header panel or a colour per point, draw it from rectangles, text and lines
in the plot's own coordinates. Don't drop the rule.

## How common tools meet the contract

Checked with Plotly 7.2, Bokeh 3.10 and Altair 6.4 (Vega-Lite) by opening
each file in a browser.

| Contract item | Plotly | Bokeh | Altair / Vega-Lite | Hand-built SVG |
|---|---|---|---|---|
| Tooltip | `hover_data`, `hovertemplate` | `HoverTool(tooltips=[...])` | `tooltip=[...]` in `encode` | your own pointer handlers (`html-svg-charts.md`) |
| Zoom the value axis only | zoom is on; `fixedrange=True` on the category axis | `WheelZoomTool` and `PanTool` with `dimensions="height"`, made the toolbar's active scroll and drag | `.interactive(bind_x=False)` | your own wheel and drag handlers |
| Reset | double-click | `ResetTool` in the toolbar | double-click | double-click and an auto button |
| One self-contained file | `fig.write_html(path, include_plotlyjs=True)` | `file_html(p, INLINE, title)` (`bokeh.embed`, `bokeh.resources`) | `chart.save(path, inline=True)`, which needs `vl-convert-python` | inline by construction |

None of them does contract items 5 to 7 by itself. Cut long labels before
passing them in and put the full text in the tooltip; pass precomputed
statistics; add the table.

In R or JavaScript the same contract applies. Find each item in the
library's documentation, then check the result as below.

## Check before handing it over

- Search the file for `<script src=` and `https://`. The library's code and
  the data must be inside. A library may carry a URL that it fetches only
  for an optional feature (Bokeh has one for MathJax, used by LaTeX
  labels), so confirm in the browser's network panel that opening the
  chart fetches nothing.
- Open it at a desktop width and at ~375 px. Hover, tap, zoom, reset.
- Compare a few hovered values with the report's table.
- The browser console shows no errors.

## When the deliverable has to be static

A print, a slide deck that can't embed HTML, an email client that strips
scripts. Draw it with matplotlib (`visualization.md` § Static Figures), then
make up for what is lost. Choose the value range deliberately and say how
many points fall outside it. Give cut labels in full under the figure. Send
the interactive file alongside whenever the reader can open it.
