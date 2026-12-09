# Multi-Vari Chart — Nested Box Plots Across a Factor Hierarchy

One response, split by a hierarchy of categorical factors (outer → inner),
one box per leaf (the innermost combination of factor levels), with the
levels written as stacked labels. Quality engineering calls this a **multi-vari chart** (Minitab:
*Stat > Quality Tools > Multi-Vari Chart*). JMP's version is the
**Variability Chart**, with box plots turned on through *Show Box Plots*. In
general statistics it is a **nested** or **grouped box plot**. Its job is to
show *which level of the hierarchy carries the variation*: between lines,
between chambers within a line, or inside one chamber across a range of a
continuous condition. You draw it before fitting any model.

It is a look, not a test. The boxes suggest where the variation lives, and
the confirmation steps at the end decide whether it is real.

## Contents

- When to use it
- Drawing rules — points always
- Prepare the table (unit, joins, nested vs. crossed, binning, leaf counts)
- Leaf statistics — the numbers you report
- Plotly — default recipe
- Static — seaborn
- Stacked-header HTML — when the layout itself matters
- Stacking a second response
- Confirm what the chart suggests (variance components, nested models, leaf comparisons, time order)
- Pitfalls
- Tool mapping — JMP and Python

## When to use it

| Situation | What to do |
|---|---|
| 2–4 categorical factors (one may be a binned continuous one) and the question is *where* the variation lives | Multi-vari chart |
| Dozens of candidate factors and no idea which matter | Screen first (`rca-commonality.md`, or the Kruskal-Wallis screen in `statistical-analysis.md`), then draw the survivors |
| Response vs. one continuous condition, with no grouping question | Scatter with a trend line (`visualization.md`) |
| More than ~40 leaves | Merge or drop a level, or split the outermost factor into separate figures |
| The shift could be a time effect | Plot it over time first: a multi-vari chart hides time order |

Every different split you look at is another comparison. Fix the hierarchy
and the bin edges before drawing, and count the splits you tried.

## Drawing rules — points always

Every recipe below follows four rules.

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
chart's table view. Plotly computes its own boxes (type 5) and can't take
precomputed boxes on a two-level axis, so at small n its boxes can differ
slightly from this table.

To flag the points beyond the whiskers, pass the rule of whatever draws the
boxes:

```python
def beyond_whiskers(s, method):
    q1, q3 = np.quantile(s, [0.25, 0.75], method=method)
    iqr = q3 - q1
    return (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
```

## Plotly — default recipe

The mapping:
- **Outer factor → subplot columns.** Their titles sit on top.
- **Inner factor and bin → a two-level `multicategory` x-axis.** Its labels stack under the plot, the way JMP draws them.
- **Responses → rows.**

Plotly's multicategory axis holds exactly two levels, so a third level has
to go to columns.

```python
import plotly.graph_objects as go
from plotly.subplots import make_subplots

outer, inner, binned = "line", "chamber", "pm_bin"
plot_df = used.sort_values([outer, inner, binned]).copy()   # axis order = first appearance
n_leaf = plot_df.groupby([outer, inner, binned], observed=True)[outer].transform("size")
plot_df["leaf"] = plot_df[binned].astype(str) + "<br>n=" + n_leaf.astype(str)

outer_levels = list(plot_df[outer].unique())
BASE, ACCENT, INK = "#0072B2", "#E69F00", "#262626"   # Okabe-Ito blue / orange; neutral ink
fig = make_subplots(rows=len(responses), cols=len(outer_levels),
                    shared_yaxes=True, shared_xaxes=True,
                    column_titles=[f"{outer} = {lvl}" for lvl in outer_levels],
                    horizontal_spacing=0.02, vertical_spacing=0.06)
for r, resp in enumerate(responses, start=1):
    flag = (plot_df.groupby([outer, inner, binned], observed=True)[resp]
                   .transform(beyond_whiskers, method="hazen"))   # Plotly's own rule
    for c, lvl in enumerate(outer_levels, start=1):
        in_col = (plot_df[outer] == lvl).to_numpy()
        sub = plot_df[in_col]
        x = [sub[inner].astype(str), sub["leaf"]]             # two-level axis
        fig.add_trace(go.Box(                                  # 1. every point, box hidden
            x=x, y=sub[resp], showlegend=False, hoveron="points",
            boxpoints="all", jitter=0.6, pointpos=0,
            line=dict(width=0), fillcolor="rgba(0,0,0,0)",
            selectedpoints=np.flatnonzero(flag[in_col].to_numpy()),
            selected=dict(marker=dict(color=ACCENT, size=8, opacity=0.95)),
            unselected=dict(marker=dict(color=BASE, size=5, opacity=0.45)),
        ), row=r, col=c)
        for color, width in [("rgba(255,255,255,0.9)", 3), (INK, 1.1)]:   # 2. halo, 3. box on top
            fig.add_trace(go.Box(
                x=x, y=sub[resp], showlegend=False, hoveron="boxes",
                boxpoints="outliers", marker=dict(opacity=0),  # whiskers stop at 1.5×IQR
                line=dict(color=color, width=width), fillcolor="rgba(0,0,0,0)",
                hoverinfo="skip" if color != INK else None,
            ), row=r, col=c)
    fig.update_yaxes(title_text=resp, row=r, col=1)          # the axis title names the response
fig.update_xaxes(type="multicategory", fixedrange=True)   # a drag rescales y only
fig.update_layout(template="plotly_white", height=320 * len(responses) + 80,
                  boxmode="overlay",
                  title=f"{' / '.join(responses)} by {outer} › {inner} › {binned}"
                        "<br><sup>dark box over the points · orange = beyond the 1.5×IQR whiskers</sup>")
fig.write_html("multi_vari.html", include_plotlyjs="cdn")
```

- `shared_yaxes=True` shares y within a response row, so each response keeps
  its own scale. `shared_xaxes=True` prints the leaf labels once, under the
  bottom row.
- n goes in the leaf label so it is visible without hovering. Hover shows
  Plotly's own quartiles; see the note above about matching the table.
- Each panel has three traces, and later traces draw on top. The first
  carries the points with its box hidden. The second is a wide white box,
  the halo. The third is the ink box.
- The box traces keep `boxpoints="outliers"` with invisible markers. With
  `boxpoints=False`, Plotly stretches the whiskers to the minimum and
  maximum.
- `selectedpoints` is how the point trace gives the flagged points their
  own colour and size. Plotly can't take precomputed boxes on a
  multicategory axis, which is why the flags use its rule (`"hazen"`)
  rather than the table's.
- Zoom stays on for the value axis. `fixedrange=True` on the categorical
  x-axis makes a drag rescale y only, and `shared_yaxes` carries the zoom
  across the row. Double-click returns to the starting range.
- If a few extreme values flatten a panel, set that row's starting y range
  from robust quantiles (`fig.update_yaxes(range=[lo, hi], row=r)`) and say
  in the caption how many points fall outside it. Plotly drops points
  outside the current range without a trace, so the reader zooms out to
  see them.
- For a crossed inner factor the recipe is the same. Mention in the caption
  that the same chamber appears in every column.

## Static — seaborn

Use this only when the deliverable has to be a static image.

```python
import seaborn as sns

import matplotlib.pyplot as plt
import matplotlib.patheffects as pe

BASE, ACCENT = "#0072B2", "#E69F00"
long = long.sort_values(["line", "chamber", "pm_bin"])   # facet and axis order
long["leaf"] = long["chamber"].astype(str) + "\n" + long["pm_bin"].astype(str)
long["outside"] = (long.groupby(["response", *factors], observed=True)["value"]
                       .transform(beyond_whiskers, method="linear"))  # matplotlib's rule
halo = [pe.withStroke(linewidth=2.8, foreground="white")]
ink = dict(color="0.15", linewidth=1.0, path_effects=halo)

def layers(data, **kw):                    # points first, then the box on top
    ax, order = plt.gca(), list(data["leaf"].unique())
    for outside, color, size, alpha, z in [(False, BASE, 4, 0.45, 1), (True, ACCENT, 6, 0.95, 2)]:
        sns.stripplot(data=data[data["outside"] == outside], x="leaf", y="value",
                      order=order, color=color, size=size, alpha=alpha,
                      jitter=0.25, zorder=z, ax=ax)
    sns.boxplot(data=data, x="leaf", y="value", order=order, width=0.55, fill=False,
                showfliers=False, boxprops=ink, whiskerprops=ink, capprops=ink,
                medianprops={**ink, "linewidth": 1.8}, zorder=3, ax=ax)

g = sns.FacetGrid(long, row="response", col="line",
                  sharex=False, sharey="row",          # each line shows only its own chambers
                  height=3.2, aspect=1.4)
g.map_dataframe(layers)
g.set_titles("{row_name} | {col_var} = {col_name}")
g.set_axis_labels("", "value")
g.savefig("multi_vari.png", dpi=300, bbox_inches="tight")
```

- `sharex=False` keeps nested chambers inside their own line. Use
  `sharex=True` for a crossed factor.
- Each leaf gets its own x position, labelled chamber over bin. The boxes
  need no hue colour, so colour stays free for the points and the accent.
- `zorder=3` puts the box lines above the points. The white `path_effects`
  stroke is the halo that keeps them readable.
- `showfliers=False` hides matplotlib's own outlier markers, because the
  strip layers already draw every point.
- Pass the `order` explicitly: if a facet has no outliers for one leaf, an
  unordered second `stripplot` would shift its points onto the wrong box.
- A PNG can't be rescaled. If a few extreme values flatten a panel, set that
  row's range yourself (`ax.set_ylim` from robust quantiles) and give the
  number of points outside it in the caption. When the reader needs to
  rescale, ship the Plotly or HTML version as well.
- The boxes use matplotlib's quantile rule. Report numbers from the `stats`
  table, not from the picture.

## Stacked-header HTML — when the layout itself matters

Some layouts need a custom page instead of Plotly:
- the hierarchy must read top-down above the plot (JMP Graph Builder's Group X layout, or a layout sketched on a whiteboard);
- more than two label levels have to sit in one strip;
- readers need to change the cut points themselves;
- the page must work on a phone.

In those cases generate a self-contained HTML page for the task (house style
in `rca-reporting.md` § 7b) and don't bundle a template. The layout contract:

- **Header.** One row per factor above the plot, outermost first, with the
  factor name in a left label column. Each header label spans its children
  exactly, and leaf width = plot width ÷ number of leaves. The leaf row
  shows the bin range (`≤ 200`, `200–400`, `> 400`), not just "range 1".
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
| Draw | Variability / Attribute Gauge Chart (Show Box Plots); Graph Builder with Group X | Plotly recipe above |
| Variance components | Variability Chart > Variance Components | `smf.mixedlm` |
| Tests | Fit Model; Fit Y by X > Compare Means | `smf.ols` + `anova_lm`, `pairwise_tukeyhsd` |
