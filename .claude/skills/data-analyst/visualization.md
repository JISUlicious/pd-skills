# Pandas Data Visualization — Expert Skill

You are an expert data analyst. **Charts are interactive by default:** the
reader hovers for exact values, zooms the value axis and resets it.
Stakeholders read an interactive chart more closely than a static PNG.

**Plotly is the default tool**, and the recipes below use it. When the
situation calls for another library or language, or for a page written by
hand, use it: Plotly can't be installed, the file must stay small, the work
already lives in another stack (Bokeh, Altair, R, a JavaScript app), or the
chart needs something Plotly can't do. What has to hold in any tool is the
interactive contract in `interactive-charts.md`. `html-svg-charts.md` builds
charts by hand when no library fits.

Use **matplotlib + seaborn only when** the deliverable has to be static:
- Print-ready figures for publications or papers
- Slide decks where HTML embedding is impossible
- Email clients or viewers that strip scripts
- Server-side image generation in environments without a browser

A custom layout Plotly can't express is a reason to change interactive
tools, not to go static.

## Contents

- Plotly — default recipes (line, bar, scatter, distribution, nested box plots, maps, annotations)
- Plotly dashboard (subplots)
- Static figures — Matplotlib & Seaborn
- Visualization best practices

## Plotly — Default Recipes

```python
import plotly.express as px
import plotly.graph_objects as go
```

### Line / Time Series

```python
# Single series
fig = px.line(df, x="date", y="revenue", title="Daily Revenue")
fig.show()

# Multiple series with color
fig = px.line(df, x="date", y="revenue", color="region",
              title="Revenue by Region", markers=False)
fig.update_layout(hovermode="x unified")           # show all series at hover
fig.show()

# With smoothed trend (rolling mean overlay)
df_long = df.melt(id_vars="date", value_vars=["revenue", "revenue_7d"],
                  var_name="series", value_name="value")
fig = px.line(df_long, x="date", y="value", color="series",
              title="Daily Revenue + 7-day Rolling Mean")
fig.show()
```

### Bar Charts

```python
# Vertical bar
fig = px.bar(
    df.groupby("category", as_index=False)["revenue"].sum(),
    x="category", y="revenue",
    title="Revenue by Category",
    text_auto=".2s",                               # auto-formatted labels
)
fig.show()

# Grouped bar (category × time)
pivot = (df.groupby(["region", "quarter"])["revenue"].sum()
           .reset_index())
fig = px.bar(pivot, x="region", y="revenue", color="quarter",
             barmode="group", text_auto=".2s",
             title="Revenue by Region and Quarter")
fig.show()

# Stacked bar
fig = px.bar(pivot, x="region", y="revenue", color="quarter",
             barmode="stack", title="Revenue Composition by Region")
fig.show()

# Horizontal bar — best when many categories
top_products = (df.groupby("product", as_index=False)["revenue"].sum()
                  .nlargest(15, "revenue").sort_values("revenue"))
fig = px.bar(top_products, x="revenue", y="product",
             orientation="h", text_auto=".2s",
             title="Top 15 Products by Revenue")
fig.show()
```

### Scatter Plots

```python
# Scatter with hover, color, and size encodings
fig = px.scatter(
    df, x="ad_spend", y="revenue",
    color="segment", size="margin",
    hover_data=["product", "region", "date"],
    opacity=0.6,
    title="Ad Spend vs Revenue (size = margin)",
    trendline="ols",                               # built-in regression line
)
fig.show()

# Faceted scatter (small multiples)
fig = px.scatter(df, x="ad_spend", y="revenue", color="segment",
                 facet_col="region", facet_col_wrap=3,
                 title="Spend vs Revenue by Region")
fig.show()
```

### Distributions

```python
# Histogram
fig = px.histogram(df, x="revenue", nbins=50,
                   title="Revenue Distribution")
fig.show()

# Histogram by group (overlaid or stacked)
fig = px.histogram(df, x="revenue", color="segment",
                   nbins=40, barmode="overlay", opacity=0.6,
                   title="Revenue by Segment")
fig.show()

# Box plot by group — every point underneath, the box on top in a contrasting colour
fig = px.strip(df, x="segment", y="revenue", title="Revenue Distribution by Segment")
fig.update_traces(jitter=0.5, marker=dict(size=5, opacity=0.45, color="#0072B2"))
box = px.box(df, x="segment", y="revenue").update_traces(
    boxpoints="outliers", marker_opacity=0,               # whiskers stop at 1.5×IQR
    line=dict(color="#262626", width=1.1), fillcolor="rgba(0,0,0,0)", hoveron="boxes")
fig.add_traces(box.data)                                  # added last, so drawn on top
fig.update_layout(boxmode="overlay")
fig.show()

# Violin plot — full distribution shape
fig = px.violin(df, x="region", y="revenue", color="region",
                box=True, points="all",
                title="Revenue Distribution by Region")
fig.show()
```

### Nested Box Plots Across a Factor Hierarchy

One response split by nested factors, one box per leaf (innermost
combination of levels), close to JMP's Variability Chart with box plots
turned on. Use it to see *which level* of a hierarchy carries the variation,
e.g. line › chamber › hours-since-PM range. For a quick look, two levels fit
on Plotly's `multicategory` axis:

```python
d = df.sort_values(["chamber", "pm_bin"])          # axis order = first appearance
x = [d["chamber"], d["pm_bin"].astype(str)]
fig = go.Figure([
    go.Box(x=x, y=d["thickness"], boxpoints="all", jitter=0.5, pointpos=0,  # points, box hidden
           line_width=0, fillcolor="rgba(0,0,0,0)",
           marker=dict(size=5, opacity=0.45, color="#0072B2")),
    go.Box(x=x, y=d["thickness"], boxpoints="outliers", marker_opacity=0,   # box on top
           line=dict(color="#262626", width=1.1), fillcolor="rgba(0,0,0,0)"),
])
fig.update_layout(boxmode="overlay", showlegend=False)
fig.update_xaxes(type="multicategory", fixedrange=True)   # a drag rescales y only
fig.show()
```

This puts the levels under the plot. Anything you hand over uses the
stacked header above the plot instead: one row per factor, any number of
levels, the bin range and n in each leaf cell, and a phone layout.
`nested-box-plot.md` has it for Plotly and matplotlib, and says how to
build it in any other tool (`html-svg-charts.md` is a hand-built example). It also covers a
second response stacked below, quantiles that match JMP, an accent colour
for points beyond the whiskers, binning a continuous factor, and the tests
that confirm what the chart suggests.

### Correlation Heatmap (replacement for sns.heatmap)

```python
corr = df[numeric_cols].corr().round(2)
fig = px.imshow(
    corr, text_auto=True, aspect="auto",
    color_continuous_scale="RdBu_r", color_continuous_midpoint=0,
    title="Feature Correlation Matrix",
)
fig.show()
```

### Geographic / Maps

```python
# Choropleth — country-level
country_rev = df.groupby("country", as_index=False)["revenue"].sum()
fig = px.choropleth(country_rev, locations="country",
                    locationmode="country names", color="revenue",
                    color_continuous_scale="Viridis",
                    title="Revenue by Country")
fig.show()

# Scatter on map (lat/lon points)
fig = px.scatter_geo(df, lat="lat", lon="lon", color="region", size="revenue",
                     hover_name="city", projection="natural earth")
fig.show()
```

### Treemap / Sunburst (hierarchical)

```python
fig = px.treemap(df, path=["region", "category", "product"],
                 values="revenue", color="margin",
                 color_continuous_scale="RdYlGn",
                 title="Revenue Hierarchy")
fig.show()

fig = px.sunburst(df, path=["region", "category"], values="revenue",
                  title="Revenue by Region → Category")
fig.show()
```

### Funnel / Conversion

```python
funnel_df = pd.DataFrame({
    "stage": ["Visit", "Sign-up", "Trial", "Paid"],
    "count": [100_000, 12_000, 4_000, 800],
})
fig = px.funnel(funnel_df, x="count", y="stage",
                title="Conversion Funnel")
fig.show()
```

### Time-series with annotations

```python
fig = px.line(df, x="date", y="metric", title="Daily Metric")
# Mark a known event
fig.add_vline(x="2024-06-15", line_dash="dash", line_color="red",
              annotation_text="Recipe v3 deploy", annotation_position="top")
# Highlight a window
fig.add_vrect(x0="2024-06-15", x1="2024-06-22",
              fillcolor="red", opacity=0.15, line_width=0)
fig.show()
```

### Saving / Sharing

```python
# Self-contained HTML: plotly.js (~4.8 MB) goes inside, so it opens offline and in
# viewers that block outside scripts. "cdn" makes a small file that needs both.
fig.write_html("/tmp/chart.html", include_plotlyjs=True)

# Static export (requires `kaleido` — `uv pip install kaleido`)
fig.write_image("/tmp/chart.png", width=1200, height=700, scale=2)
fig.write_image("/tmp/chart.svg")                  # vector for slides
```

### Plotly Theme Defaults

```python
import plotly.io as pio

pio.templates.default = "plotly_white"             # cleaner background
# Other built-ins: "plotly_dark", "ggplot2", "seaborn", "simple_white"

# Per-figure overrides (use sparingly)
fig.update_layout(
    font_family="Inter, sans-serif",
    title_font_size=16,
    legend=dict(orientation="h", y=-0.15),
    margin=dict(l=40, r=20, t=60, b=40),
    hovermode="closest",
)
```

## Plotly Dashboard (Subplots)

When you need a multi-panel report-style figure, use Plotly's `make_subplots`
— still interactive, still single-HTML, no matplotlib needed:

```python
from plotly.subplots import make_subplots

fig = make_subplots(
    rows=2, cols=3,
    subplot_titles=("Weekly Revenue", "Revenue by Region",
                    "Margin Distribution", "Top 10 Products",
                    "Cohort Retention", "Spend vs Revenue"),
    specs=[[{"type": "scatter"}, {"type": "bar"},     {"type": "histogram"}],
           [{"type": "bar"},     {"type": "heatmap"}, {"type": "scatter"}]],
)

# Top-left: weekly revenue
weekly = df.set_index("date")["revenue"].resample("W").sum().reset_index()
fig.add_trace(go.Scatter(x=weekly["date"], y=weekly["revenue"], mode="lines"),
              row=1, col=1)

# Top-middle: revenue by region
region_rev = df.groupby("region", as_index=False)["revenue"].sum()
fig.add_trace(go.Bar(x=region_rev["region"], y=region_rev["revenue"]),
              row=1, col=2)

# Top-right: margin histogram
fig.add_trace(go.Histogram(x=df["margin"], nbinsx=40), row=1, col=3)

# Bottom-left: top 10 products
top10 = (df.groupby("product")["revenue"].sum()
           .nlargest(10).sort_values().reset_index())
fig.add_trace(go.Bar(x=top10["revenue"], y=top10["product"], orientation="h"),
              row=2, col=1)

# Bottom-middle: cohort retention heatmap
fig.add_trace(go.Heatmap(z=retention.values, x=retention.columns,
                         y=retention.index.astype(str),
                         colorscale="YlGn"), row=2, col=2)

# Bottom-right: scatter
fig.add_trace(go.Scatter(x=df["ad_spend"], y=df["revenue"], mode="markers",
                         marker=dict(size=4, opacity=0.3)),
              row=2, col=3)

fig.update_layout(height=900, width=1600, showlegend=False,
                  title_text="Executive Dashboard — Q1 2024", title_x=0.5)
fig.write_html("/tmp/dashboard.html", include_plotlyjs=True)
fig.show()
```

## Static Figures — Matplotlib & Seaborn

Use these only when the deliverable is a static image. The Plotly recipes
above will cover most needs.

```python
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns

# Professional style defaults (apply once at the top of the script)
plt.rcParams.update({
    "figure.dpi": 150,
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.3,
    "axes.labelsize": 12, "axes.titlesize": 14,
    "legend.fontsize": 10,
})
sns.set_theme(style="whitegrid")
```

### Matplotlib quick patterns

```python
# Line
df.set_index("date")["revenue"].plot(title="Daily Revenue", figsize=(12, 4))
plt.tight_layout(); plt.savefig("revenue.png", dpi=300, bbox_inches="tight")

# Bar
(df.groupby("category")["revenue"].sum().sort_values()
   .plot(kind="barh", figsize=(8, 6)))
plt.title("Revenue by Category")
plt.tight_layout(); plt.savefig("by_category.png", dpi=300, bbox_inches="tight")

# Histogram + KDE
fig, ax = plt.subplots(figsize=(10, 5))
df["revenue"].plot(kind="hist", bins=50, density=True, alpha=0.5, ax=ax)
df["revenue"].plot(kind="kde", ax=ax, color="red", linewidth=2)
plt.tight_layout(); plt.savefig("dist.png", dpi=300, bbox_inches="tight")

# Box plot by group — every point underneath, the box on top in a contrasting colour
fig, ax = plt.subplots(figsize=(10, 6))
sns.stripplot(data=df, x="segment", y="revenue", color="#0072B2", size=4,
              alpha=0.45, jitter=0.25, zorder=1, ax=ax)
sns.boxplot(data=df, x="segment", y="revenue", fill=False, color="0.15",
            linewidth=1.0, width=0.5, showfliers=False, zorder=3, ax=ax)
plt.tight_layout(); plt.savefig("box.png", dpi=300, bbox_inches="tight")
```

### Seaborn for statistical figures

```python
# Correlation heatmap (publication style)
corr = df[numeric_cols].corr()
fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm",
            center=0, square=True, linewidths=0.5, ax=ax)
plt.title("Feature Correlation Matrix")
plt.tight_layout(); plt.savefig("corr.png", dpi=300, bbox_inches="tight")

# Pairplot
sns.pairplot(df[["revenue", "cost", "margin", "segment"]],
             hue="segment", plot_kws={"alpha": 0.4})
plt.savefig("pairplot.png", dpi=300, bbox_inches="tight")

# Regression with confidence band
sns.regplot(data=df, x="ad_spend", y="revenue", scatter_kws={"alpha": 0.3})

# Faceted small multiples
g = sns.FacetGrid(df, col="region", row="quarter", height=4)
g.map(sns.histplot, "revenue", bins=20)
g.savefig("facets.png", dpi=300, bbox_inches="tight")
```

### Static dashboard (matplotlib subplots)

```python
fig, axes = plt.subplots(2, 3, figsize=(18, 10))
fig.suptitle("Executive Dashboard — Q1 2024", fontsize=16, y=1.02)
df.set_index("date")["revenue"].resample("W").sum().plot(ax=axes[0, 0])
df.groupby("region")["revenue"].sum().sort_values().plot(kind="barh", ax=axes[0, 1])
df["margin"].plot(kind="hist", bins=40, ax=axes[0, 2])
df.groupby("product")["revenue"].sum().nlargest(10).plot(kind="barh", ax=axes[1, 0])
sns.heatmap(retention.head(6), annot=True, fmt=".0%", ax=axes[1, 1], cmap="YlGn")
axes[1, 2].scatter(df["ad_spend"], df["revenue"], alpha=0.2, s=10)
plt.tight_layout()
plt.savefig("dashboard.png", dpi=150, bbox_inches="tight")
```

### Y-axis formatters

```python
def format_yaxis_millions(ax):
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M"))

def format_yaxis_pct(ax):
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(xmax=1, decimals=0))
```

## Visualization Best Practices

- **Interactive by default, Plotly by default.** Readers hover and zoom;
  static PNGs feel inert by comparison. Another library, language or a
  hand-built page is fine when it meets the contract in
  `interactive-charts.md`; going static is only for static deliverables.
- **Keep axis scaling available.** The reader should be able to zoom and pan
  a value axis and reset it. Plotly does this by default, so never set
  `fixedrange=True` on a value axis. Set it on a categorical axis instead,
  so a drag rescales only the values; double-click resets. Other tools
  have their own switches (`interactive-charts.md` has a table), and a
  hand-built chart needs its own controls (`html-svg-charts.md`). A static
  PNG can't be rescaled, so choose its range deliberately and say so in the
  caption.
- **Choose the right chart:** line for trends, bar for comparison, scatter
  for correlation, histogram for distribution, box/violin for distribution
  comparison across groups, nested box plots for where
  variation sits in a factor hierarchy, heatmap for matrix data, treemap
  for hierarchical proportions.
- **Box plots always carry their points:** jittered, ~5 px, opacity ~0.45.
  A box alone hides n and the shape of the data. Draw the points first and
  the box on top in a contrasting neutral ink, unfilled, so it stays
  readable. To highlight the points beyond the whiskers in an accent
  colour, flag them with the drawing tool's quantile rule (table in
  `nested-box-plot.md`).
- **Label everything:** title, axis labels, units, data source. Hover
  labels reduce the need for in-figure annotations but don't replace axis
  labels.
- **Color intentionally:** sequential (blues / Viridis) for quantity,
  diverging (RdBu) for deviation around a midpoint, qualitative (Tab10)
  for categories. Plotly's `color_continuous_midpoint=0` for diverging
  scales is essential when data spans positive and negative.
- **Avoid chartjunk:** no 3D effects, no gratuitous gradients. Plotly's
  `plotly_white` template strips most defaults.
- **Accessibility:** use colorblind-safe palettes (`px.colors.qualitative.Safe`,
  Plotly's "Viridis", or seaborn "colorblind"). Avoid red/green only.
- **Save HTML for sharing:** `fig.write_html(..., include_plotlyjs=True)`
  writes one file that opens anywhere, offline included (~4.8 MB, mostly
  plotly.js). `"cdn"` leaves only the data in the file (often < 50 KB), but
  the page is blank wherever outside scripts are blocked (many chat and
  file-preview apps) or there is no network. Use it only for pages served
  from a web host. Some previewers, phone apps especially, show a multi-MB
  HTML file as source text; send a PNG alongside, or host the page.
- **Never auto-open** dozens of `fig.show()` calls in a script — write to
  files instead, then list the paths in the report.
