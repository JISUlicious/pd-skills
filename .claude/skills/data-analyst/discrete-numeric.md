# Numeric Columns With Few Values — Factor, Number, or Both

A column can be numeric in dtype and still hold only a handful of repeated
values: a chamber number, a temperature set point, a defect grade, a
thickness read on a coarse gauge. pandas, the bundled probes and the
screens in this skill sort columns by dtype, so such a column is treated as
a number whether or not arithmetic on it means anything. Decide what the
values *are* first. Then read the column as a factor, as a number, or both,
and let one test say which reading the data supports.

## Contents

- Find them
- Decide what the values are
- Read it both ways in one model
- Draw both readings in one chart
- Feeding them to probes, screens and models
- Pitfalls

## Find them

Run this during Explore, next to the cardinality audit in
`data-exploration.md` (Step 8).

```python
import re

HINT = re.compile(r"(^|_)(id|code|no|nr|num|chamber|tool|eqp|recipe|step|slot|site|"
                  r"grade|bin|lot|shift)($|_)", re.I)

def discrete_numeric_profile(df, max_levels=20, decimals=6):
    """Numeric columns with few distinct values, with hints about what they are."""
    rows = []
    for col in df.select_dtypes(include="number").columns:
        s = df[col].dropna().round(decimals)          # 350.0 and 350.0000001 are one level
        levels = np.sort(s.unique())
        if not 2 <= len(levels) <= max_levels:
            continue
        gaps = np.diff(levels)
        rows.append({
            "column": col,
            "levels": len(levels),
            "values": levels[:8].tolist(),
            "min_n": int(s.value_counts().min()),
            "integer": bool(np.all(levels == np.round(levels))),
            "even_steps": bool(np.allclose(gaps, gaps[0])),
            "name_hint": bool(HINT.search(col)),
        })
    return pd.DataFrame(rows).sort_values("levels")

print(discrete_numeric_profile(df).to_string(index=False))
```

`max_levels=20` is a starting point, not a rule. The table only lists
candidates. The values, the units and the column name decide what each one
is, together with what the user says about the process.

## Decide what the values are

| What the values are | Examples | As a number | As a factor | Read it as |
|---|---|---|---|---|
| Codes or IDs | chamber 1–4, tool 101, recipe 7, bin code, wafer-map site number | Meaningless: order and spacing are arbitrary | Yes | Factor only |
| Set points and designed levels | temperature 350/375/400 °C, RF power, DOE −1/0/+1, PM count | Yes: a slope per unit | Yes: no shape assumed | Both, in one model |
| Positions in a sequence | wafer slot 1–25, process step index, run order in a lot | Yes: a trend along the position | Yes: one bad position | Both, in one model |
| Ordinal scores | grade 1–5, severity, Likert | Assumes equal steps; say so if you use it | Ordered factor | Ordered factor, rank-based trend test |
| Small counts | defects per wafer 0–3, rework count | Yes (a count model if it matters) | For display | Number |
| Binary 0/1 | pass/fail, a flag | Same fit as the factor (1 df) | Same | Either; keep it numeric |
| Quantized measurement | thickness read to 0.1 nm, temperature logged to 1 °C | Yes | No: the repeats are gauge steps | Number; check the gauge |
| Sentinel inside a measurement | 0 = not run, −1, 999 | Not with the sentinel in | — | Split: indicator + number |

- **Site numbers are codes.** The site's radius or (x, y) on the wafer is
  the number. Derive those (`rca-wafer-spatial.md`) instead of reading the
  site number as a position.
- **Few values in a measurement point at the gauge.** If a measured column
  shows a handful of values, the gauge may be too coarse for the spread
  between parts: ndc = 1.41 · σ_part / σ_gauge below 5 means it cannot
  separate them (`rca-qualitative.md`). The data stay numeric, but the
  ties affect rank tests, quantiles, KDEs and change-point methods, and
  points need jitter in plots.
- **A sentinel is missingness, not a level.** Split it into an indicator
  and a numeric column with NaN, then follow the null audit
  (`feature-importance.md` § 2).

## Read it both ways in one model

For a set point or position `x` with k levels, the factor reading
(`C(x)`, k − 1 df) contains the straight line (1 df): the line is the
factor model with the level means forced onto one line. Orthogonal
polynomial contrasts split the factor reading into a Linear component,
which is the numeric reading, and higher components (Quadratic, Cubic, …),
which are the departure from the line. Fit that one term on the original
column and both readings come out of one model, with no copy column:

- the overall F test is the factor reading, identical to `C(x)`;
- the Linear component tests the straight-line trend;
- the higher components, tested together, are the lack-of-fit test of the
  line.

```python
import statsmodels.formula.api as smf
from patsy.contrasts import Poly

x, y = "temp", "thickness"
d = df[[x, y]].dropna()
levels = sorted(d[x].unique().tolist())
k = len(levels)
assert k >= 3 and d.groupby(x).size().min() >= 2, "needs 3+ levels, each with replicates"
term = f"C({x}, Poly(scores={levels}))"         # scores keep the real spacing; without them Poly assumes even steps
m = smf.ols(f"{y} ~ {term}", d).fit()
lin, *rest = [n for n in m.params.index if n != "Intercept"]      # Linear, Quadratic, Cubic, ...
codes = Poly(scores=levels).code_without_intercept(levels).matrix
per_unit = (codes[1, 0] - codes[0, 0]) / (levels[1] - levels[0])  # Linear column per unit of x
slope = m.params[lin] * per_unit
lo, hi = sorted(m.conf_int().loc[lin] * per_unit)
dev_p = float(m.f_test(np.eye(len(m.params))[[m.params.index.get_loc(n) for n in rest]]).pvalue)

print(f"{x}: k={k} levels, n={len(d)}; factor F p={m.f_pvalue:.3g}")
print(f"line: {slope:.4g} per unit (95% CI {lo:.4g} to {hi:.4g}), p={m.pvalues[lin]:.3g}")
print(f"departure from the line (lack of fit): p={dev_p:.3g}")

t = d.groupby(x)[y].agg(n="size", mean="mean", sd="std")
t["line"] = m.params["Intercept"] + m.params[lin] * codes[:, 0]
t["off_line"] = t["mean"] - t["line"]                              # where the line misses
print(t.round(3))
```

| Linear component | Departure from the line | Read it as | Report |
|---|---|---|---|
| significant | not significant | number | The slope per unit with its CI. It spends 1 df, so it has more power than the factor, and it answers for set points between the tested ones |
| any | significant | factor, or a curve | The level table: n, mean and `off_line` show where the line misses. If the Quadratic component carries the departure, a smooth curve fits. A slope alone misstates the effect |
| not significant | not significant | no effect shown | Say so. With few levels and few replicates the departure test has little power |

- With k = 2 there is only a Linear component, and the two readings are
  one fit. With k = 3, Linear plus Quadratic is the factor model. The
  departure test needs k ≥ 3 and replicates at the levels.
- The three numbers come from one fit, so report them together. Decide
  before fitting which reading you expect (the table above). The
  departure test picks the summary, not the smaller p.
- With unequal n per level the Linear component weighs every level
  equally, so its slope can differ a little from `y ~ x`, which weighs
  every row.
- Check the unit first. If the rows are wafers from a few lots per level,
  the F tests overstate n (`nested-box-plot.md` § Prepare the table).
- **Ordinal scores** have an order but no trusted spacing. Kruskal–Wallis
  ignores the order. Kendall's τ-b between the score and the response
  tests a monotone trend and corrects for the ties; Jonckheere–Terpstra is
  the classic ordered-groups test for the same question.

```python
from scipy import stats

g = df[["grade", y]].dropna()
tau, p = stats.kendalltau(g["grade"], g[y])     # τ-b by default
print(f"Kendall τ-b {tau:.3f}, p={p:.3g}, n={len(g)}")
```

## Draw both readings in one chart

Put a box at each level's numeric position, so uneven spacing stays
visible, and draw the fitted line over the boxes. The boxes are the factor
reading and the line is the numeric one. Where they part, the line does not
fit.

```python
import plotly.graph_objects as go

lv = d.groupby(x)[y].size()
gap = np.diff(lv.index.to_numpy()).min()
box = dict(x=d[x], y=d[y], width=0.6 * gap, fillcolor="rgba(0,0,0,0)")
fig = go.Figure([
    go.Box(**box, boxpoints="all", jitter=0.5, pointpos=0, line_width=0,    # points, box hidden
           marker=dict(size=5, opacity=0.45, color="#0072B2")),
    go.Box(**box, boxpoints="outliers", marker_opacity=0,                    # box on top
           line=dict(color="#262626", width=1.1)),
])
xs = np.linspace(lv.index.min(), lv.index.max(), 50)
fig.add_trace(go.Scatter(x=xs, y=m.params["Intercept"] + slope * (xs - np.mean(levels)),
                         mode="lines", line=dict(color="#D55E00", width=2, dash="dash")))
fig.update_xaxes(tickvals=lv.index, ticktext=[f"{v:g}<br>n={n}" for v, n in lv.items()],
                 title_text=x)
fig.update_layout(template="plotly_white", boxmode="overlay", showlegend=False,
                  yaxis_title=y,
                  title=f"Boxes: each level · dashed: straight line · departure p={dev_p:.3g}")
fig.write_html("levels_vs_line.html", include_plotlyjs=True)
```

- Codes get a categorical axis (`d["chamber"].astype(str)`) ordered by
  something meaningful, such as the median, and no line.
- A set point can be a level of a nested box plot as it is, without
  binning. Use the values, sorted as numbers, with the unit in the leaf
  label (`nested-box-plot.md`).

## Feeding them to probes, screens and models

The bundled probes (`scripts/`) and the Kruskal–Wallis screen in
`statistical-analysis.md` pick columns by dtype. Cast the codes; leave
everything else as it is.

```python
codes = ["chamber", "tool", "recipe"]            # decided from the table above, not the dtype
df[codes] = df[codes].astype("category")
```

```bash
python scripts/premodel_audit.py data.csv --target thickness --categorical chamber tool recipe
```

- **Codes become categories**, in memory with `astype` and in the probes
  with `--categorical`. The probes reload the file, and a CSV brings the
  codes back as numbers; so does Parquet when the categories are numbers.
  As categories they are scored with √η² and Cramér's V instead of
  Spearman and VIF, and the screen includes them.
- **Set points stay one numeric column everywhere.** Formulas group them
  with `C(x)` or the Poly term, `groupby(x)` groups them as they are, and
  the Kruskal–Wallis screen takes them in its `extra` list. In the probes
  they are scored as numbers, and Spearman sees only a monotone trend: a
  peak at a middle level scores low, so run the Poly model on the set
  points that matter.
- **Never write `y ~ x + C(x)`.** The number is an exact linear
  combination of its level dummies, so the design is rank-deficient and
  the VIF infinite. The Poly term already holds the line as its Linear
  component.
- **Linear models** take codes as `C(x)`, and set points as the Poly
  term, or as `x` alone once the departure test says the line fits.
- **Tree models** use only the order of a numeric feature, not its
  spacing. A numeric set point already gives a tree both readings: splits
  between levels can form any step pattern. Set points, positions, scores
  and counts go in as numbers.
  Codes go in one-hot or as native categoricals; a numeric code makes the
  trees split on an order that does not exist (`importance-methods.md`
  § Categorical encoding before XGBoost).
- **Importance.** A feature with k levels offers only k − 1 split points,
  so gain and impurity importance understate it next to continuous
  features. Rank with permutation importance or SHAP
  (`feature-importance.md`). Its SHAP dependence plot is a set of vertical
  stripes, one per level; read it as a box per level.
- **Correlation.** Pearson r with a code is meaningless. With a set point
  it measures the straight-line trend only. Rank correlations meet many
  ties; use Kendall's τ-b. Leave codes out of the correlation matrix in
  `data-exploration.md` Step 6.

## Pitfalls

| Pitfall | Symptom | Fix |
|---|---|---|
| Code read as a number | `describe()` gives a mean chamber; Pearson r and VIF on IDs; a "trend" across tool numbers | Cast codes to category right after loading |
| Set point read only as a factor | k − 1 df spent on what is a straight line; less power; nothing to say between levels | Poly model; report the slope when the line fits |
| Set point read only as a number | A peak or a step at one level averaged into a flat slope | Poly model; the boxes and `off_line` show the shape |
| Reporting the reading with the smaller p | An effect seen in one reading only, reported as found | Report the Linear component and the departure test from one fit |
| `x` and `C(x)` in one model | Infinite VIF, NaN or huge coefficients | The Poly term holds both |
| Levels sorted as text | Axis order `10, 125, 25`; wrong ordered categories | Sort the numbers, then make the labels |
| Float noise splits a level | `350.0` and `350.0000001` counted as two levels | Round to the recorded resolution before counting or grouping |
| Sparse levels | A level with 1–2 rows drives the factor fit | Report n per level; merge only adjacent levels of an ordered kind, and say so |
| Extrapolating the line | A slope applied beyond the tested set points | State the tested range |
| Gauge steps read as categories | Levels that are only resolution; ties distort rank tests and change points | Keep it numeric; check ndc; jitter in plots |
