# Nested Box Plots Across a Factor Hierarchy

One response, split by a hierarchy of categorical factors (outer → inner),
one box per leaf (the innermost combination of factor levels), with the
levels written as a stacked header above the plot. In general statistics
this is a **nested** or **grouped box plot**. Its job is to show *which
level of the hierarchy carries the variation*: between lines, between
chambers within a line, or inside one chamber across a range of a
continuous condition. You draw it before fitting any model.

It is not a classic multi-vari chart. That chart (Minitab: *Stat > Quality
Tools > Multi-Vari Chart*) plots the mean of each level, usually joined
by lines, with the raw points optional. This recipe draws every
point and a box per leaf instead. The closest JMP view is the
**Variability Chart** with *Show Box Plots* turned on.

It is a look, not a test. The boxes suggest where the variation lives, and
the confirmation steps at the end decide whether it is real.

## Contents

- When to use it
- Drawing rules — points always
- Prepare the table (unit, joins, nested vs. crossed, binning, leaf counts)
- Leaf statistics — the numbers you report
- Header layout — leaf order and spans
- Plotly — default recipe
- Static — matplotlib
- Custom HTML — typed ranges and editable cut points
- Stacking a second response
- Confirm what the chart suggests (variance components, nested models, leaf comparisons, time order)
- Pitfalls
- Tool mapping — JMP and Python

## When to use it

| Situation | What to do |
|---|---|
| 2–4 categorical factors (one may be a binned continuous one) and the question is *where* the variation lives | Nested box plot |
| Dozens of candidate factors and no idea which matter | Screen first (`rca-commonality.md`, or the Kruskal-Wallis screen in `statistical-analysis.md`), then draw the survivors |
| Response vs. one continuous condition, with no grouping question | Scatter with a trend line (`visualization.md`) |
| More than ~40 leaves | Merge or drop a level, or split the outermost factor into separate figures |
| The shift could be a time effect | Plot it over time first: a nested box plot hides time order |

Every different split you look at is another comparison. Fix the hierarchy
and the bin edges before drawing, and count the splits you tried.

## Drawing rules — points always

Every recipe below follows five rules.

- **Draw every data point with its box.** A box alone hides n, gaps,
  clusters and a second mode, and a box drawn from 6 points looks as solid
  as one drawn from 600. Jitter the points sideways within the box width.
- **Make the points big enough to see.** About 5 px across (radius 2.5–3 in
  SVG) at opacity ~0.45, not the dust-sized defaults.
- **Highlight the points beyond the whiskers** (outside Q1 − 1.5·IQR to
  Q3 + 1.5·IQR) in one accent colour, a little larger and opaque. Every
  other point shares one base colour.
- **Draw the boxes on top of the points, in a contrasting colour.** Points
  go down first and boxes last. Use a neutral ink for the boxes (dark on a
  light background, light on a dark one), so they differ from both the
  point colour and the accent. Leave the box unfilled, or give it only a
  faint fill. Keep the lines thin, about 1 px, with the median a little
  heavier. Put a halo in the background colour, about 2 px wider, under
  every box line, so the box stays readable over dense points.
- **Write the hierarchy as a stacked header above the plot.** One row per
  factor, outermost on top, with the factor names in a left column. Each
  cell spans exactly its children. The leaf row gives the bin range
  (`0-200h`, not "range 1") with n under it. Tick labels under the plot
  hold two levels at most, and facet titles make the reader piece the path
  together.

Flag those points with the same quantile rule the tool draws its boxes
with. Otherwise an accent point can sit inside a whisker.

| Boxes drawn by | Quantile rule | numpy `method=` |
|---|---|---|
| JMP, the reported table, a custom HTML page | (n+1)p, Hyndman–Fan type 6 | `"weibull"` |
| Plotly (default `quartilemethod="linear"`) | np + ½, type 5 | `"hazen"` |
| matplotlib, seaborn | 1 + (n−1)p, type 7 | `"linear"` |

The Plotly row was checked against the quartiles plotly.js computed for
samples of n = 7, 12, 16 and 23.

## Prepare the table

### 1. Fix the unit of analysis

One row per measured unit: lot, wafer or single measurement, and say which.
Duplicated units inflate n and narrow the boxes.

```python
import numpy as np
import pandas as pd

n_in = len(df)
df = df.drop_duplicates(subset="lot")
print(f"rows in {n_in} -> out {len(df)}")
```

### 2. Join the factors onto the units

Use long format: one column per response, one per factor. Factors that live
in another system (MES history, material lots) are joined on the unit key
with `validate="many_to_one"`, so a join cannot duplicate units
(`merging-joining.md`). In a re-entrant flow the factor is *tool × step*,
not tool.

### 3. Check nested vs. crossed, don't assume it

```python
ct = pd.crosstab(df["chamber"], df["line"])
per_inner = (ct > 0).sum(axis=1)           # outer levels each inner level appears in
structure = ("nested" if (per_inner == 1).all()
             else "crossed" if (ct > 0).all().all()
             else "partially crossed")
print(ct, structure, sep="\n")
```

- **Nested.** "Chamber 1" under line L1 and "chamber 1" under L2 are
  different chambers. Give the inner factor a globally unique ID
  (`line + "_" + chamber`) first, because the models below rely on it.
- **Crossed.** The same chamber serves every line. The chart is still drawn
  nested, but one chamber now appears under several outer levels, so say so
  in the caption. Model it as crossed: `C(line) * C(chamber)`, not "chamber
  within line".
- **Partially crossed.** Confirm that the empty combinations are real and
  not a failed join.

### 4. Bin a continuous factor with edges fixed before looking

```python
edges = [-np.inf, 200, 400, np.inf]        # from process knowledge: PM interval, spec, recipe change
labels = ["0-200h", "200-400h", ">400h"]
df["pm_bin"] = pd.cut(df["hours_since_pm"], edges, labels=labels, right=True)
```

Where the edges come from, in order of preference: process knowledge (spec
limits, PM interval, a recipe change), then quantiles (`pd.qcut`, equal n),
then equal width. State the edges and the closed side in the caption.
Moving an edge until a difference appears is a hidden multiple comparison.
The continuous-factor test under *Confirm* has no edges, so use it to check
any binned pattern.

### 5. Count every leaf, including empty ones

```python
responses = ["thickness", "uniformity"]
factors = ["line", "chamber", "pm_bin"]
used = df.dropna(subset=responses)         # same rows in every stacked panel
print(f"rows with every response: {len(used)} of {len(df)}")

counts = used.groupby(factors, observed=True).size().rename("n")
pairs = used[["line", "chamber"]].drop_duplicates()      # nesting-aware grid
bins = pd.DataFrame({"pm_bin": pd.Categorical(labels, categories=labels, ordered=True)})
grid = (pairs.merge(bins, how="cross")
             .merge(counts.reset_index(), on=factors, how="left")
             .fillna({"n": 0}))
print(grid.query("n < 5"))                 # draw these as points only, or merge bins
```

Don't build the grid with `groupby(..., observed=False)` across nested
factors. It crosses every line with every chamber and reports impossible
leaves (L1 × C21) as empty.

## Leaf statistics — the numbers you report

JMP places quantiles at position (n+1)p, which is Hyndman–Fan type 6. NumPy's
`method="weibull"` uses the same rule. That match is inferred from the
formula; JMP's documentation doesn't name numpy. pandas `.quantile()`,
matplotlib/seaborn and Plotly use other rules by default. The difference
only shows at small n, but there it makes a reported Q1 disagree with JMP's.
Compute the reported table yourself:

```python
def box_stats(s):
    v = s.dropna().to_numpy()
    q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75], method="weibull")  # JMP's (n+1)p rule
    iqr = q3 - q1
    inside = v[(v >= q1 - 1.5 * iqr) & (v <= q3 + 1.5 * iqr)]
    return pd.Series({"n": len(v), "q1": q1, "median": med, "q3": q3,
                      "mean": v.mean(), "whisker_lo": inside.min(),
                      "whisker_hi": inside.max(), "n_outside": len(v) - len(inside)})

long = used.melt(id_vars=factors, value_vars=responses,
                 var_name="response", value_name="value")
stats = (long.groupby(["response", *factors], observed=True)["value"]
             .apply(box_stats).unstack())
```

This table is the source for every number in the text, and it doubles as the
chart's table view. The Plotly recipe lets Plotly compute its boxes from the
raw values (type 5), so at small n its boxes can differ slightly from this
table.

To flag the points beyond the whiskers, pass the rule of whatever draws the
boxes:

```python
def beyond_whiskers(s, method):
    q1, q3 = np.quantile(s, [0.25, 0.75], method=method)
    iqr = q3 - q1
    return (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
```

## Header layout — leaf order and spans

Every output draws the same header, so fix the leaf order and the header
cells once:

```python
names = {"line": "Line", "chamber": "Chamber", "pm_bin": "Hours since PM"}   # header row titles

# One x position per leaf, in hierarchy order. The header and the boxes both use it.
leaves = (used.groupby(factors, observed=True).size().rename("n").reset_index()
              .sort_values(factors).reset_index(drop=True))
leaves["path"] = leaves[factors].astype(str).agg(" › ".join, axis=1)
plot_df = used.merge(leaves, on=factors, validate="many_to_one")   # adds path and n to every row
order = list(leaves["path"])

def spans(depth):
    """One header cell per run of adjacent leaves that share levels 0..depth."""
    key = leaves[factors[: depth + 1]].astype(str).agg("|".join, axis=1)
    run = (key != key.shift()).cumsum()
    return (leaves.reset_index().groupby(run)
                  .agg(x0=("index", "min"), x1=("index", "max"), label=(factors[depth], "first")))

nf, leaf_h = len(factors), 1.6          # header rows in data units; the leaf row holds range and n
top = nf - 1 + leaf_h

def header_rows():
    """(depth, y0, height) per factor, outermost on top."""
    return [(d, 0, leaf_h) if d == nf - 1 else (d, top - d - 1, 1) for d in range(nf)]
```

- `leaves` fixes the x order once, sorted by the hierarchy. Every drawing
  below puts leaf *i* at x = *i*. An ordered categorical bin sorts by its
  category order, not alphabetically.
- A leaf with no rows gets no position. If an empty leaf must show (a
  chamber that never ran past 400 h), add it from the step-5 grid with
  n = 0.
- `spans(d)` gives one cell per run of adjacent leaves that share the first
  d + 1 levels. A crossed factor therefore gets one cell per (outer, inner)
  pair, never one merged cell.
- Header rows are in data units: 1 per outer factor and 1.6 for the leaf
  row, which holds the range over n.

## Plotly — default recipe

The layout:
- **Header → row 1**, an empty subplot. Its cells are shapes and annotations in that subplot's data units, so they stay on their leaves at any width.
- **Leaves → one category each** on a shared x-axis, in header order. The header carries the labels, so the tick labels are off.
- **Responses → rows 2 and below**, each with its own y-axis.

```python
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE, ACCENT, INK = "#0072B2", "#E69F00", "#262626"    # Okabe-Ito blue / orange; neutral ink
fig = make_subplots(rows=1 + len(responses), cols=1, shared_xaxes=True, vertical_spacing=0.02,
                    row_heights=[32 * top] + [300] * len(responses))
leaf_notes, name_notes = [], []        # annotation indices, for the narrow-screen labels
for d, y0, h in header_rows():         # row 1: the header, drawn in that subplot's data units
    leaf, f = d == nf - 1, factors[d]
    for s in spans(d).itertuples():
        fig.add_shape(type="rect", xref="x", yref="y", line_width=0, layer="below",
                      x0=s.x0 - 0.47, x1=s.x1 + 0.47, y0=y0 + 0.05, y1=y0 + h - 0.05,
                      fillcolor="#e4e4e4" if d == 0 else "#f0f0f0")
        text = str(s.label)
        if leaf:
            text += f"<br><span style='font-size:10px;color:#666'>n={leaves['n'][s.x0]}</span>"
            leaf_notes.append(len(fig.layout.annotations))
        fig.add_annotation(xref="x", yref="y", x=(s.x0 + s.x1) / 2, y=y0 + h / 2, text=text,
                           showarrow=False, font=dict(size=12, color="#1a1a1a"))
    name_notes.append(len(fig.layout.annotations))
    fig.add_annotation(xref="paper", yref="y", x=0, y=y0 + h / 2, xanchor="right", xshift=-8,
                       text=names[f], showarrow=False, font=dict(size=12, color="#666"))
fig.update_yaxes(range=[0, top], visible=False, fixedrange=True, row=1, col=1)

bounds = {d: spans(d)["x1"].to_numpy()[:-1] + 0.5 for d in range(nf - 1)}
for r, resp in enumerate(responses, start=2):                    # rows 2…: one per response
    flag = plot_df.groupby("path")[resp].transform(beyond_whiskers, method="hazen")  # Plotly's rule
    fig.add_trace(go.Box(                                        # 1. every point, box hidden
        x=plot_df["path"], y=plot_df[resp], showlegend=False, hoveron="points",
        boxpoints="all", jitter=0.6, pointpos=0, line=dict(width=0), fillcolor="rgba(0,0,0,0)",
        selectedpoints=np.flatnonzero(flag.to_numpy()),
        selected=dict(marker=dict(color=ACCENT, size=8, opacity=0.95)),
        unselected=dict(marker=dict(color=BASE, size=5, opacity=0.45))), row=r, col=1)
    boxed = plot_df[plot_df["n"] >= 5]                           # below 5, points only
    for color, width in [("rgba(255,255,255,0.9)", 3), (INK, 1.1)]:   # 2. halo, 3. box on top
        fig.add_trace(go.Box(
            x=boxed["path"], y=boxed[resp], showlegend=False, hoveron="boxes",
            boxpoints="outliers", marker=dict(opacity=0), line=dict(color=color, width=width),
            fillcolor="rgba(0,0,0,0)", hoverinfo="skip" if color != INK else None), row=r, col=1)
    for d, xs in bounds.items():                                 # strong outer, faint inner dividers
        for b in xs:
            fig.add_shape(type="line", xref="x", yref=f"y{r} domain", x0=b, x1=b, y0=0, y1=1,
                          layer="below", line=dict(color="#a8a8a8" if d == 0 else "#e0e0e0",
                                                   width=1.5 if d == 0 else 1))
    fig.update_yaxes(title_text=resp, row=r, col=1)

fig.update_xaxes(type="category", categoryorder="array", categoryarray=order,
                 range=[-0.5, len(order) - 0.5], fixedrange=True,   # a drag rescales y only
                 showticklabels=False, showgrid=False)
note = "dark box over the points · orange = beyond the 1.5×IQR whiskers"
fig.update_layout(template="plotly_white", boxmode="overlay",
                  height=32 * top + 300 * len(responses) + 110, margin=dict(l=110, r=10, t=70, b=20),
                  title=dict(text=f"{' / '.join(responses)} by {' › '.join(factors)}<br><sup>{note}</sup>",
                             yref="container", y=1, yanchor="top", pad=dict(t=10)))

# Narrow screens (< 560 px): leaf cells are too small for the ranges, so show 1, 2, 3 with n
# below and spell the ranges out in the title; wrap the title and the factor names.
idx = leaf_notes + name_notes
wide = [fig.layout.annotations[i].text for i in idx]
narrow = ([f"{labels.index(str(leaves[factors[-1]][i])) + 1}<br>"
           f"<span style='font-size:10px;color:#666'>{leaves['n'][i]}</span>" for i in range(len(order))]
          + [names[f].replace(" ", "<br>", 1) for f in factors])
legend = " · ".join(f"{k + 1} = {lab}" for k, lab in enumerate(labels))
titles = [fig.layout.title.text,
          f"{' / '.join(responses)}<br>by {' › '.join(factors)}"
          f"<br><sup>{note.replace(' · ', '<br>')}<br>{names[factors[-1]]}: {legend}</sup>"]
post = f"""
const gd = document.getElementById('{{plot_id}}'), idx = {idx}, text = [{wide!r}, {narrow!r}];
const titles = {titles!r};
let mode = -1;
function fit() {{
  const m = gd.clientWidth < 560 ? 1 : 0;
  if (m === mode) return;
  mode = m;
  const u = {{'title.text': titles[m], 'title.font.size': m ? 14 : 17,
             'margin.l': m ? 72 : 110, 'margin.t': m ? 112 : 70}};
  idx.forEach((k, i) => u[`annotations[${{k}}].text`] = text[m][i]);
  Plotly.relayout(gd, u);
}}
fit(); window.addEventListener('resize', fit);
"""
html = fig.to_html(include_plotlyjs=True, post_script=post,       # plotly.js inside the file
                   config={"responsive": True, "displaylogo": False})
viewport = ('<meta name="viewport" content="width=device-width, initial-scale=1">'
            "<style>@media (max-width: 560px) {.modebar-container {display: none}}</style>")
with open("nested_box.html", "w", encoding="utf-8") as fh:   # without the tag a phone shrinks the page
    fh.write(html.replace("<head>", "<head>" + viewport, 1))
```

- On a category axis, category *i* sits at x = *i*. A cell over leaves
  x0..x1 runs from x0 − 0.5 to x1 + 0.5, drawn slightly inside to leave a
  gap.
- n sits in each leaf cell, under the range, so it is visible without
  hovering. Hovering a box shows the leaf path and Plotly's own quartiles;
  see the note above about matching the table.
- Each response row has three traces, and later traces draw on top. The
  first carries the points with its box hidden. The second is a wide white
  box, the halo. The third is the ink box. Leaves with n < 5 get points
  only.
- The box traces keep `boxpoints="outliers"` with invisible markers. With
  `boxpoints=False`, Plotly stretches the whiskers to the minimum and
  maximum.
- `selectedpoints` is how the point trace gives the flagged points their
  own colour and size. The flags use Plotly's rule (`"hazen"`), so an accent
  point never sits inside a whisker.
- Zoom stays on for the value axis. `fixedrange=True` on x makes a drag
  rescale y only, so the header never drifts from the boxes, and the header
  row is fixed both ways. A double-click or double-tap returns to the
  starting range.
- If a few extreme values flatten a panel, set that row's starting y range
  from robust quantiles (`fig.update_yaxes(range=[lo, hi], row=r)`) and say
  in the caption how many points fall outside it. Plotly drops points
  outside the current range without a trace, so the reader zooms out to
  see them.
- **One file, no network needed.** `include_plotlyjs=True` puts plotly.js
  (~4.8 MB) inside the file. With `"cdn"` the file is ~200 KB but fetches
  plotly.js when opened. A viewer that blocks outside scripts (many chat and
  file-preview apps) or a machine with no network then shows a blank page or
  "Script error". Use `"cdn"` only for a page served from a web host and
  opened in a normal browser.
- **Large-file previews.** Some previewers, phone apps especially, show a
  multi-MB HTML file as source text instead of drawing it. Send the PNG for a
  first look, and host the HTML where the reader's browser opens it for the
  interactive version.
- **Phones.** The viewport tag stops a phone from shrinking the whole page.
  Below 560 px, `post_script` swaps the leaf labels for 1, 2, 3 with n
  under them and spells the ranges out in the title. It also wraps the
  title and the factor names. The toolbar is hidden there because it would
  cover the title.
- For a crossed inner factor the recipe is the same. The same chamber name
  then appears under every line; say so in the caption.

## Static — matplotlib

Use this only when the deliverable has to be a static image. It reuses
`leaves`, `spans()` and `header_rows()` from the header layout above.

```python
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle

BASE, ACCENT = "#0072B2", "#E69F00"
halo = [pe.withStroke(linewidth=2.8, foreground="white")]
ink = dict(color="0.15", linewidth=1.0, path_effects=halo)
rng = np.random.default_rng(0)                       # fixed jitter, so reruns match

fig, axes = plt.subplots(1 + len(responses), 1, sharex=True,
                         figsize=(max(6, 0.7 * len(order) + 1.6), 0.3 * top + 2.6 * len(responses)),
                         gridspec_kw=dict(height_ratios=[0.3 * top] + [2.6] * len(responses), hspace=0.05))
hax = axes[0]                                        # the header: its own axes, sharing x
hax.set(xlim=(-0.5, len(order) - 0.5), ylim=(0, top))
hax.axis("off")
for d, y0, h in header_rows():
    leaf = d == nf - 1
    for s in spans(d).itertuples():
        hax.add_patch(Rectangle((s.x0 - 0.47, y0 + 0.05), s.x1 - s.x0 + 0.94, h - 0.1,
                                facecolor="0.89" if d == 0 else "0.94", edgecolor="none"))
        mid = (s.x0 + s.x1) / 2
        hax.text(mid, y0 + h / 2 + (0.22 if leaf else 0), str(s.label),
                 ha="center", va="center", fontsize=9)
        if leaf:
            hax.text(mid, y0 + h / 2 - 0.38, f"n={leaves['n'][s.x0]}",
                     ha="center", va="center", fontsize=7.5, color="0.4")
    hax.annotate(names[factors[d]], (-0.5, y0 + h / 2), xytext=(-6, 0), textcoords="offset points",
                 ha="right", va="center", fontsize=9, color="0.4", annotation_clip=False)

boxed = list(leaves.index[leaves["n"] >= 5])         # below 5, points only
for ax, resp in zip(axes[1:], responses):
    vals = [plot_df.loc[plot_df["path"] == p, resp].to_numpy() for p in order]
    for x, v in enumerate(vals):                     # 1. every point; accent beyond the whiskers
        out = beyond_whiskers(v, method="linear")    # matplotlib's quantile rule
        jx = x + rng.uniform(-0.22, 0.22, len(v))
        ax.scatter(jx[~out], v[~out], s=14, color=BASE, alpha=0.45, linewidths=0, zorder=1)
        ax.scatter(jx[out], v[out], s=26, color=ACCENT, alpha=0.95, linewidths=0, zorder=2)
    ax.boxplot([vals[x] for x in boxed], positions=boxed, widths=0.55, showfliers=False,
               manage_ticks=False, boxprops=ink, whiskerprops=ink, capprops=ink,
               medianprops={**ink, "linewidth": 1.8}, zorder=3)   # 2. box on top, with a halo
    for d in range(nf - 1):                          # strong outer, faint inner dividers
        for b in spans(d)["x1"].to_numpy()[:-1] + 0.5:
            ax.axvline(b, color="0.66" if d == 0 else "0.88", linewidth=1.2 if d == 0 else 0.8, zorder=0)
    ax.set_ylabel(resp)
    ax.tick_params(axis="x", bottom=False, labelbottom=False)
    ax.grid(axis="y", color="0.93", zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
hax.set_title(f"{' / '.join(responses)} by {' › '.join(factors)}", loc="left", fontsize=11, pad=4)
fig.align_ylabels(axes[1:])
fig.savefig("nested_box.png", dpi=200, bbox_inches="tight")
```

- The header is its own axes on top, sharing x with the panels, so its cells
  line up with the boxes at any figure size. The figure is sized at
  ~0.7 in per leaf so the range labels don't touch.
- The points go down first (`zorder` 1 and 2) and the boxes go on top
  (`zorder=3`). The white `path_effects` stroke is the halo.
- `showfliers=False` hides matplotlib's own outlier markers, because the
  scatter already draws every point. The accent uses matplotlib's rule
  (`"linear"`).
- `manage_ticks=False` stops `boxplot` from relabelling the x-axis; the
  header carries the labels.
- A PNG can't be rescaled. If a few extreme values flatten a panel, set that
  row's range yourself (`ax.set_ylim` from robust quantiles) and give the
  number of points outside it in the caption. When the reader needs to
  rescale, ship the Plotly or HTML version as well.
- The boxes use matplotlib's quantile rule. Report numbers from the `stats`
  table, not from the picture.

## Custom HTML — typed ranges and editable cut points

The Plotly recipe already gives the stacked header, value-axis zoom and a
phone layout. Build a custom page only when readers need something it can't
do:
- type an exact y range or step the zoom with buttons, with off-scale points
  pinned at the panel edge and counted;
- change the cut points themselves;
- a dark theme that follows the system setting.

In those cases generate a self-contained HTML page for the task (house style
in `rca-reporting.md` § 7b) and don't bundle a template. The layout contract:

- **Header.** The same header as the library recipes (header layout above):
  one row per factor, outermost first, factor names in a left label column.
  Each header label spans its children exactly, and leaf width = plot
  width ÷ number of leaves. The leaf row shows the bin range (`≤ 200`,
  `200–400`, `> 400`), not just "range 1".
- **Points, then boxes.** Draw every raw point first, jittered across the
  box width, at radius ~3 (~2.5 on phones) and opacity ~0.45 in the base
  colour. Points beyond the whiskers use the accent at radius ~3.5, opaque.
  Then draw each leaf's box on top, from the reported `stats` table so it
  uses the same quantile rule. Use a thin neutral ink stroke (~1 px, the
  median ~1.8 px) over a background-coloured halo ~2 px wider, with at most
  a faint background-coloured fill. Leaves with n < 5 show points only.
- **Axis range and scaling.** Start each panel's y range from robust
  quantiles (e.g. 0.5–99.5 %) widened to cover every whisker, so a few
  extreme values can't flatten it. Then let the reader rescale it. Give each
  response min/max inputs and zoom-in, zoom-out, auto and full-range
  buttons. Dragging the y-axis strip pans, a wheel or pinch on it zooms, and
  a double-tap returns to auto. Rescaling changes the view only, never the
  statistics. Clip the boxes to the panel. Mark the points beyond the
  current range at the panel edge with one accent triangle per leaf and
  side, plus the count, and give their values in the tooltip. The
  categorical axis stays fixed.
- **Labels and dividers.** n goes under every leaf. Draw strong separators
  at outer boundaries and faint ones at inner boundaries.
- **Stacked responses.** One panel per response, each with its own y-axis,
  all under the shared header.
- **Editable cut points.** Two number inputs. Validate that both are
  numeric, inside the observed range, and that edge 1 < edge 2. Keep the
  last valid chart on error, and restate the closed side in a line above
  the chart. Editable edges show *sensitivity*; the report still quotes the
  edges fixed before looking.
- **Interaction.** A tooltip on hover and on tap showing the leaf path, n,
  median, mean and Q1–Q3. Add a collapsible table of every leaf as the
  table view.
- **Narrow screens.** Below ~560 px, shorten leaf labels to "1·2·3" and move
  the ranges into the line above the chart.

## Stacking a second response

- **Same leaves, separate y-axes.** One panel per response, never a second
  y-axis on one panel. With twin axes the scale choice manufactures
  agreement or disagreement.
- **Same rows.** Drop rows missing any stacked response together and report
  rows in vs. out. Then n is one number per leaf. If rows missing one
  response must stay, show n per panel.
- **Colour.** The y-axis title names each response, so every panel can
  share one base colour. That keeps the accent free for points beyond the
  whiskers.
- **What stacking shows** is whether the responses fail in the same leaves.
  The same leaf suggests a shared mechanism to check. Different leaves
  suggest separate problems. If the responses are strongly correlated
  (check Spearman ρ first), a shift in both is one finding, not two.
- **Comparisons multiply.** Each response multiplies the comparisons, so
  apply BH-FDR across responses × leaves (`rca-commonality.md`).

## Confirm what the chart suggests

### Variance components — which level carries the variation

```python
import statsmodels.formula.api as smf

# Outer factor with few levels (< ~5): fixed. Inner factor (unique IDs): random.
m = smf.mixedlm("thickness ~ C(line)", used, groups=used["chamber"]).fit(reml=True)
vc = pd.Series({"chamber within line": float(m.cov_re.iloc[0, 0]),
                "within leaf": float(m.scale)})
print((100 * vc / vc.sum()).round(1))
print(m.summary().tables[1])   # line effect, judged against chamber-to-chamber spread

# Many outer levels: both random (with 2–3 outer levels this fails to converge)
m2 = smf.mixedlm("thickness ~ 1", used, groups=used["line"], re_formula="1",
                 vc_formula={"chamber": "0 + C(chamber)"}).fit(reml=True)
# outer: m2.cov_re   inner within outer: m2.vcomp   residual: m2.scale
```

Judge the outer factor against the variation *between inner units*, not
against the within-leaf residual. Testing it against the residual is
pseudo-replication: lots are not independent replicates of a line, chambers
are. Take simulated data with two chambers per line: an ordinary ANOVA put
the line effect at p < 0.001, while the mixed model gave p ≈ 0.3. Two
chambers per line cannot separate a line effect from chamber-to-chamber
spread, and the report should say so. With fewer than ~5 inner units per
outer level, the variance components themselves are rough; quote them as
descriptive.

### Nested models — keep the continuous factor continuous

```python
from statsmodels.stats.anova import anova_lm

steps = {
    "line":                       "thickness ~ C(line)",
    "+ chamber within line":      "thickness ~ C(chamber)",   # unique IDs already contain line
    "+ hours_since_pm":           "thickness ~ C(chamber) + hours_since_pm",
    "+ slope per chamber":        "thickness ~ C(chamber) * hours_since_pm",
}
fits = [smf.ols(f, used).fit() for f in steps.values()]
table = anova_lm(*fits)
table.index = list(steps)
print(table.round(4))
```

- Each row tests one step against the previous one, with the right degrees
  of freedom for the nesting. Writing `C(line) + C(chamber)` in one formula
  is rank-deficient and miscounts them.
- The last step, a per-chamber slope on the raw continuous factor, is the
  bin-free version of what the chart's ranges showed. If it is not
  significant, the binned pattern came from the edges.
- These F tests are fine for within-line effects. For the line effect
  itself, use the mixed model above.

### Leaf comparisons

```python
from statsmodels.stats.multicomp import pairwise_tukeyhsd

leaf = used[["line", "chamber", "pm_bin"]].astype(str).agg(" › ".join, axis=1)
tk = pairwise_tukeyhsd(used["thickness"], leaf, alpha=0.05)
res = pd.DataFrame(tk.summary().data[1:], columns=tk.summary().data[0])
print(res[res["reject"]].sort_values("p-adj").head(10).to_string(index=False))
```

- **Which test.** Tukey HSD assumes roughly normal leaves with similar
  spread. For skewed or clipped responses, use Steel-Dwass instead
  (`scikit_posthocs.posthoc_dscf`).
- **More splits.** If you looked at several responses or splits, apply
  BH-FDR across all of them.

### Time order

A leaf difference can be a period difference, such as a chamber that ran
mostly in one month. Plot the response over time, coloured by the suspect
leaf, before you call it a factor effect:

```python
import plotly.express as px

suspect = (used["chamber"] == "C22") & (used["pm_bin"] == ">400h")
px.scatter(used.assign(group=np.where(suspect, "C22 > 400h", "other")),
           x="date", y="thickness", color="group", opacity=0.6).show()
```

Then confirm on held-out lots or with a designed experiment before acting
(`rca-causal-analysis.md`, `rca-d5-verification.md`).

## Pitfalls

| Pitfall | What goes wrong | Guard |
|---|---|---|
| Bin edges tuned after looking | A hidden multiple comparison passes as a finding | Edges from process knowledge; continuous-factor test |
| Crossed factor drawn as nested | One chamber split across columns reads as different units | Crosstab check (step 3) |
| Duplicate units | Inflated n, narrow boxes | Dedupe on the unit key; report rows in vs. out |
| Box drawn without its points | n, gaps, clusters and a second mode disappear | Draw every point (Drawing rules) |
| Levels only as tick labels or facet titles | The reader pieces each box's path together; a third level has nowhere to go | Stacked header above the plot (header layout) |
| Header cells placed separately from the boxes | A label sits over the wrong box after a sort or a dropped leaf | One `leaves` table drives both |
| Points drawn over a box of the same colour | The box and median vanish into dense points | Points first, then the box on top in a contrasting ink with a halo |
| Value axis fixed in an interactive chart | A dense leaf or the tails can't be read without redrawing | Keep the value axis zoomable; fix only the categorical axis |
| Accent flagged with a different quantile rule from the box | Highlighted points sit inside a whisker | Flag with the drawing tool's rule (Drawing rules table) |
| One extreme value sets the axis | Every other box is flattened | Robust y range; pin off-scale points at the edge |
| Tiny leaves | A box from 3 points looks as solid as one from 300 | n under every box; points only below 5 |
| Outer effect tested against within-leaf residual | Pseudo-replication, p far too small | Mixed model with the inner factor random |
| `observed=False` across nested factors | Impossible leaves reported as empty | Nesting-aware grid (step 5) |
| Two responses on twin y-axes | The scale choice manufactures agreement | One panel per response |
| More than ~40 leaves | Nothing is readable | Screen first; merge levels; split the outer factor |
| Default quantile rule | Q1/Q3 differ from JMP at small n | `method="weibull"` table |

## Tool mapping — JMP and Python

| Step | JMP | Python |
|---|---|---|
| Join factors | Tables > Join, or Virtual Join | `pd.merge(..., validate="many_to_one")` |
| Nested vs. crossed | Tabulate | `pd.crosstab` |
| Bin a continuous factor | Cols > Utilities > Make Binning Formula | `pd.cut`, `pd.qcut` |
| Draw | Variability / Attribute Gauge Chart (Show Box Plots); Graph Builder with Group X | Plotly or matplotlib recipe above (stacked header) |
| Variance components | Variability Chart > Variance Components | `smf.mixedlm` |
| Tests | Fit Model; Fit Y by X > Compare Means | `smf.ols` + `anova_lm`, `pairwise_tukeyhsd` |
