# RCA Causal Inference and Designed Experiments

The distinction between correlation and causation for RCA. Contains both
the observational / retrospective toolkit (DAG, upstream tracing, DiD,
propensity matching, dowhy) and the designed-experiment toolkit (ANOVA /
Tukey / effect size).

## Contents

- Reject: reverse causation / common cause / selection / temporal mismatch
- Build a minimal DAG
- Tracing upstream — when the surfaced factor has its own driver (mediator vs. proxy, tiered causal discovery)
- Diff-in-Differences (DiD)
- Propensity score matching
- `dowhy` — principled causal inference with explicit assumptions
- **§ 4.5: Occurrence cause vs escape cause** (two-question protocol)
- DOE / ANOVA — designed experiments
- Effect size: statistical vs. practical significance

Read this file when working on: "did X *cause* Y to shift", "estimating
the counterfactual", "should we roll back the recipe change", "what
drives the factor we found", or "we ran a DOE, what mattered". Pairs with
`root-cause-analysis.md` § 1 (CPD provides the pre/post window) and
`rca-commonality.md` (surfaces the candidate cause to feed into DiD /
dowhy).

## Reject before believing

The headline rule: **prediction is not causation.** Before claiming X
caused Y, rule out:

1. **Reverse causation** — did Y change first and X follow?
2. **Common cause** — is there an upstream Z that drives both X and Y?
3. **Selection bias** — is X over-represented in the population at risk?
4. **Temporal mismatch** — did X's change actually precede Y's shift?

## Build a minimal DAG (Directed Acyclic Graph)

For every candidate cause X surfaced by SHAP/commonality, draw the
minimal DAG by hand:
```
   recipe_change ──→ chamber_pressure ──→ defect_rate
        │                  │
        ▼                  ▼
   tool_uptime ←──────→ wafer_temp
```
Then identify backdoor paths: any path from X to Y through an unblocked
common ancestor is a confounder. The fix is to either (a) condition on
the confounder, (b) find an instrument, or (c) acknowledge the limitation
in the report.

## Tracing upstream — when the surfaced factor has its own driver

Commonality, SHAP and CPD often surface a **proximate** factor `a`
(chamber pressure, sintering shrinkage) while the actionable cause is an
upstream `b` that drives it (a recipe set point, a powder lot). "Pressure
was high" is not a root cause until you know why. Work through the steps
in order; most cases resolve by step 3.

**0. Ask why only `a` surfaced.** Each reason has its own fix:

| Why `b` was missed | Fix |
|---|---|
| `b` lives in another system (material lot, an upstream step) and was never joined | Extend the lot-genealogy join upstream (`merging-joining.md`) |
| `b` was dropped as a member of `a`'s collinear cluster | Pick representatives by process order (`rca-commonality.md`) |
| `b` is lot-level or categorical, or moved days before `a` | Aggregate both to the same unit; widen the pre/post window by the process lead time |
| `a` is a controlled variable | Look at the manipulated variable (heater power, valve position) — a control loop holds `a` steady and moves the actuator instead |

**1. List `a`'s possible parents from structure, not from the data.**
Only variables measured at earlier process steps (routing / MES) can
drive `a`; drop everything downstream. FMEA cause chains and
process → structure → property links add candidates. Time order is the
strongest constraint you have, and it costs nothing.

**2. Recurse — make `a` the target.** Re-run the same pipeline with `a`
as the outcome and only its upstream candidates as features: CPD on `a`
(`root-cause-analysis.md` § 1), then commonality. A driver's onset must
precede `a`'s, so compare the CUSUM start times. This is 5-Why with
data, one level per pass (`rca-qualitative.md` § 5-Why with statistical
falsification).

**3. Mediator or proxy?** With a candidate `b` in hand, test what `a`
is. The answer changes the corrective action:

| Holding the other fixed… | Structure | What it means for D6 / D7 |
|---|---|---|
| `a` stops predicting the outcome once `b` is held | `b → a`, `b → outcome` — `a` is a **proxy** | Controlling `a` does nothing; act on `b` |
| `b` stops predicting the outcome once `a` is held | `b → a → outcome` — `a` is a **mediator** | Controlling `a` contains the defect (D3 / D6); `b` is the root for D7 |
| Both still predict | Partial mediation | Both paths need an action |
| `b` and `a` too collinear to separate (\|r\| ≥ 0.95) | Inseparable by observation | Go to step 6 — intervene |

```python
import numpy as np
import pandas as pd
from scipy import stats


def partial_corr(x, y, z):
    """Pearson r(x, y | z) and its p-value (df = n - 3)."""
    x, y, z = (np.asarray(v, dtype=float) for v in (x, y, z))
    Z = np.column_stack([np.ones_like(z), z])
    ex = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]
    ey = y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0]
    r = float(np.corrcoef(ex, ey)[0, 1])
    dof = len(x) - 3
    t = r * np.sqrt(dof / max(1e-12, 1.0 - r * r))
    return r, float(2 * stats.t.sf(abs(t), dof))


def mediator_or_proxy(df, upstream, proximate, outcome, *,
                      alpha=0.05, inseparable_r=0.95):
    """Is `proximate` (what the analysis surfaced) a mediator of `upstream`,
    or only its proxy? `upstream` must sit at an earlier process step: the
    test is symmetric and cannot supply the direction itself."""
    d = df[[upstream, proximate, outcome]].dropna()
    r_link, p_link = stats.pearsonr(d[upstream], d[proximate])
    out = {"n": len(d), "r(upstream, proximate)": round(float(r_link), 3)}
    if p_link >= alpha:
        return "unrelated", out          # upstream does not drive proximate
    if abs(r_link) >= inseparable_r:
        return "inseparable", out        # only an intervention can split them
    r_p, p_p = partial_corr(d[proximate], d[outcome], d[upstream])
    r_u, p_u = partial_corr(d[upstream], d[outcome], d[proximate])
    out |= {"r(proximate, outcome | upstream)": round(r_p, 3), "p_proximate": p_p,
            "r(upstream, outcome | proximate)": round(r_u, 3), "p_upstream": p_u}
    verdict = {
        (True, False): "mediator",       # upstream → proximate → outcome
        (False, True): "proxy",          # upstream → proximate, upstream → outcome
        (True, True): "partial",         # both paths carry the effect
        (False, False): "undetermined",  # too little data to tell
    }[(p_p < alpha, p_u < alpha)]
    return verdict, out


verdict, detail = mediator_or_proxy(lots, "powder_d50", "shrinkage", "ir_fail_rate")
```

Read it with three cautions:
- **Direction comes from step 1.** `b → a → y` and `a → b → y` leave
  the same footprint, so the function trusts you that `upstream` really
  is upstream.
- **"Not significant" is not "zero".** On a few dozen lots, read the
  partial r values, not only the verdict.
- **It is linear.** Log-transform skewed variables first. Use Pearson,
  not ranks: partial correlation on ranks inflated the false
  "upstream still matters" rate to 7–8 % at α = 0.05 in simulation;
  Pearson held 5 %.

For the size of the direct and indirect effects rather than a verdict,
use a formal mediation model (`statsmodels.stats.mediation.Mediation`).

**4. Many candidates, thin process knowledge — causal discovery with
tiers.** The PC algorithm (`causal-learn`) learns a graph from
conditional independences. Fed the process order as tiers, it cannot
draw a later → earlier edge. Without tiers, a chain `b – a – y` comes
out undirected, because the data alone cannot orient it:

```python
from causallearn.search.ConstraintBased.PC import pc
from causallearn.utils.PCUtils.BackgroundKnowledge import BackgroundKnowledge
from causallearn.graph.GraphNode import GraphNode

# step index per variable from the routing; the outcome goes last
tiers = {"powder_d50": 0, "binder_ratio": 0, "press_density": 1,
         "shrinkage": 2, "ir_fail_rate": 3}
bk = BackgroundKnowledge()
for name, tier in tiers.items():
    bk.add_node_to_tier(GraphNode(name), tier)    # forbids later → earlier edges
cg = pc(lots[list(tiers)].dropna().to_numpy(), alpha=0.05, indep_test="fisherz",
        node_names=list(tiers), background_knowledge=bk, show_progress=False)
print([str(e) for e in cg.G.get_graph_edges()])    # e.g. 'powder_d50 --> shrinkage'
```

Manufacturing samples are small, and PC adds and drops edges easily. In
a simulation with 500 lots it oriented every true edge but also added a
false one. So run it on the shortlist from steps 1–2 (about 15
variables at most), re-run on bootstrap resamples, and keep only edges
found in most of them. FCI, in the same library, also marks pairs that
may share an **unmeasured** common cause — useful when `b` was never
collected.

**5. Sensor time series — does `b` lead `a`?** A lagged cross-correlation
or a Granger test asks whether `b`'s past improves the prediction of `a`.
PCMCI (`tigramite`) does the same for many series while handling
autocorrelation:

```python
from statsmodels.tsa.stattools import grangercausalitytests

# second column → first: does b help predict a? Difference first —
# a shared trend (tool ageing, season) fakes a lead.
res = grangercausalitytests(ts[["a", "b"]].diff().dropna(), maxlag=6)
pvals = {lag: r[0]["ssr_ftest"][1] for lag, r in res.items()}
```

**6. Confirm by intervention.** Move `b` and watch `a` and the outcome:
run a DOE on `b`, or use a natural experiment. A material-lot switch or
a recipe change on `b` is a ready-made treatment for DiD (next section).
A mediator or proxy verdict from step 3 is a hypothesis until this step
or a DiD backs it.

## Diff-in-Differences (DiD) — workhorse for pre/post-change excursions

When a known process change happened at time T and you want to estimate
its causal effect on Y, compare:
- Δ(post − pre) for the affected group (treated)
- Δ(post − pre) for an unaffected group (control)

```python
def diff_in_diff(df, time_col, group_col, outcome, change_time,
                 treated_value, control_value):
    """Closed-form DiD via OLS interaction."""
    df = df.copy()
    df["post"]    = (df[time_col] >= change_time).astype(int)
    df["treated"] = (df[group_col] == treated_value).astype(int)
    # Cluster SEs by group: repeated per-unit observations are serially
    # correlated, so plain OLS SEs understate variance and inflate
    # significance (Bertrand-Duflo-Mullainathan 2004). Cluster on the
    # unit that the treatment varies at.
    model = smf.ols(f"{outcome} ~ post + treated + post:treated", data=df).fit(
        cov_type="cluster", cov_kwds={"groups": df[group_col]})
    did_estimate = model.params["post:treated"]
    print(model.summary().tables[1])
    print(f"\nDiD estimate: {did_estimate:+.4f}  (95% CI: "
          f"[{model.conf_int().loc['post:treated',0]:.4f}, "
          f"{model.conf_int().loc['post:treated',1]:.4f}])")
    return model
```

DiD assumes **parallel trends** in the pre-period — the treated and
control groups would have moved together absent the change. Plotting
the pre-period is the eyeball check; the formal test is a **placebo /
pre-trend regression** — interact `treated` with per-period time dummies
*before* the change and confirm none are significant. If pre-period
interactions are significant, the trends already diverged and DiD is
invalid.

**Few-clusters caveat:** clustered SEs are asymptotic in the *number of
clusters*. With fewer than ~40 groups they are unreliable — use a
wild-cluster bootstrap (`wildboottest`) instead of the closed-form CI.

## Propensity Score Matching — for non-randomized observational comparisons

When you can't use DiD (no clean pre/post), match treated units to
similar control units on observed covariates:

```python
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors

def propensity_match(df, treatment_col, outcome_col, covariates, caliper=0.2):
    """1:1 nearest-neighbour matching on the LOGIT of the propensity score.
    Returns the ATT (effect on the treated) — 1:1 matching keeps treated
    units and finds controls that look like them, so it does NOT estimate
    the population ATE. `caliper` is in units of SD of the logit-PS
    (Austin 2011 recommends 0.2)."""
    X = df[covariates].fillna(df[covariates].median())
    t = df[treatment_col].astype(int)
    ps = LogisticRegression(max_iter=1000).fit(X, t).predict_proba(X)[:, 1]
    # Match on the logit scale — raw probabilities are compressed near 0/1,
    # so a fixed probability caliper is too loose in the tails.
    logit_ps = np.log(ps / (1 - ps))
    df = df.assign(logit_ps=logit_ps)
    cal = caliper * logit_ps.std()
    treated = df[df[treatment_col] == 1].copy()
    control = df[df[treatment_col] == 0].copy()
    nn = NearestNeighbors(n_neighbors=1).fit(control[["logit_ps"]].values)
    dist, idx = nn.kneighbors(treated[["logit_ps"]].values)
    keep = dist.ravel() < cal
    matched = pd.concat([treated.iloc[keep],
                         control.iloc[idx.ravel()[keep]]])
    att = (matched.loc[matched[treatment_col]==1, outcome_col].mean()
         - matched.loc[matched[treatment_col]==0, outcome_col].mean())

    # Balance check — the credibility gate. Post-match |SMD| < 0.1 per
    # covariate means the groups are comparable; otherwise the estimate
    # is still confounded.
    mt = matched[matched[treatment_col]==1]; mc = matched[matched[treatment_col]==0]
    smd = ((mt[covariates].mean() - mc[covariates].mean()).abs()
           / df[covariates].std())
    print(f"Matched n: {keep.sum()} pairs (of {len(treated)} treated units)")
    print(f"ATT estimate: {att:+.4f}")
    print(f"Max post-match |SMD|: {smd.max():.3f}  (want < 0.10)")
    return matched, att, smd
```

## `dowhy` — for principled causal inference with explicit assumptions

When the DAG is non-trivial (multiple confounders, instruments,
mediators), use `dowhy` — it forces you to write the assumptions down,
estimates the effect under each, and runs refutation tests:

```python
from dowhy import CausalModel

model = CausalModel(
    data=df,
    treatment="recipe_change",                  # the suspected cause
    outcome="defect_rate",                      # the metric
    common_causes=["tool_uptime", "wafer_lot_age", "operator_shift"],
    # Optional: instruments, effect_modifiers, ...
)
model.view_model()                              # renders the DAG

# Identify the causal estimand (closed-form expression)
identified = model.identify_effect(proceed_when_unidentifiable=False)
print(identified)

# Estimate via backdoor adjustment + propensity score
estimate = model.estimate_effect(
    identified,
    method_name="backdoor.propensity_score_matching",
    target_units="ate",
)
print(f"Causal effect estimate: {estimate.value:+.4f}")

# Refutation: would the estimate survive these challenges?
# NOTE: each refuter has a DIFFERENT pass target — don't apply one rule to all.
refute_random  = model.refute_estimate(identified, estimate, "random_common_cause")
refute_placebo = model.refute_estimate(identified, estimate, "placebo_treatment_refuter")
refute_subset  = model.refute_estimate(identified, estimate, "data_subset_refuter")
est = estimate.value
print("Refutation summary (new_effect vs. its pass target):")
print(f"  Random common cause:  new = {refute_random.new_effect:+.4f}   (robust ≈ {est:+.4f})")
print(f"  Placebo treatment:    new = {refute_placebo.new_effect:+.4f}   (robust ≈  0.0000)")
print(f"  Data subset:          new = {refute_subset.new_effect:+.4f}   (robust ≈ {est:+.4f})")
```

A robust causal estimate behaves differently under each refuter, so a
single "stays the same" rule is wrong:

- **Random common cause** and **data subset** should leave `new_effect`
  ≈ the original estimate — adding an irrelevant confounder or dropping
  a random subset shouldn't move a real effect.
- **Placebo treatment** replaces the treatment with a random variable,
  so `new_effect` should collapse to ≈ **0** — a fake cause has no
  effect. If the placebo *reproduces* the original effect, the estimate
  is capturing noise or confounding, not causation, and is **suspect**.

Each refuter reports a `p_value` for its own null; use that rather than
eyeballing the deltas when the estimates are noisy.

## § 4.5: Occurrence cause vs escape cause

Every defect has **two causes** and the D7 preventive-action step needs
both.

- **Occurrence cause** — *why did it happen?* The physical / process
  chain that produced the defect. Reversing it is the D6 corrective
  action.
- **Escape cause** — *why didn't detection catch it before impact?* The
  monitoring / SPC / audit gap that let the defect slip through. In
  canonical 8D the escape point is *identified* in D4; its specific fix
  can land in D6, and D7 is the broader systemic prevention — control-plan
  / FMEA update plus **read-across** to sister lines and products.

**Reporting only the occurrence cause** — the most common D4 failure —
leaves the escape open, so the same class of defect recurs the next
time the occurrence mechanism triggers. This is why the same excursion
often recurs quarterly even after "resolution".

**Two-question protocol:** for every occurrence candidate you verify
statistically, ask a second question:

> "And what monitor / SPC rule / audit *should* have flagged this before
> impact — and why didn't it?"

The answer is the escape cause. It might be:
- No monitor existed on this signal (add SPC on the shifted sensor)
- A monitor existed but wasn't sensitive enough (Shewhart X-bar missed
  a sub-3σ drift → switch to EWMA — see `root-cause-analysis.md` § 2)
- Monitor existed but alarm threshold was wrong (recalibrate)
- Manual audit was skipped (make it automated)

**Worked example (SECOM style):**
- Occurrence: recipe v3.2 deploy on 2008-08-21 shifted the s406 cluster
  by +4.5σ → defect rate rose from 4.8% to 14.0%. D6 action: roll back
  recipe.
- Escape: pre-existing SPC on s406 was Shewhart X-bar, which is
  insensitive to sub-3σ persistent drifts of the kind recipe v3.2
  induced. D7 action: switch s406 chart to EWMA with λ=0.2, alarm on
  h=3.5σ.

**Reporting integration.** The Tier 2 report (`rca-reporting.md` § 7)
must have separate **Occurrence evidence** and **Escape evidence**
columns in the Candidate causes table. A candidate that has occurrence
evidence but no escape column signals the D7 gap wasn't analyzed — send
it back to D4.

**Close the loop into FMEA.** The occurrence/escape split *is* the input
to a pFMEA update — don't leave the analysis stranded in the report. The
verified occurrence cause updates the **Occurrence (O)** ranking for that
failure mode; the escape cause updates the **Detection (D)** ranking
(better if you added an EWMA chart, worse if you found none existed).
Recompute **RPN = S × O × D** (Severity unchanged) and confirm it dropped
after the D6/D7 actions — a corrective action that doesn't move the RPN
didn't address the risk. This is the D7 artifact auditors look for and it
falls out of work you've already done.

## DOE / ANOVA — for designed experiments

When the team ran a real experiment (2k full-factorial, fractional
factorial, Plackett-Burman), use ANOVA with `statsmodels`:

```python
import statsmodels.formula.api as smf
import statsmodels.api as sm
from statsmodels.stats.multicomp import pairwise_tukeyhsd

# Two-way ANOVA with interaction
model = smf.ols("yield ~ C(tool) * C(recipe)", data=df).fit()
print(sm.stats.anova_lm(model, typ=2))      # Type-II SS

# Effect size: η² (eta-squared) and ω² (omega-squared, less biased)
ss = sm.stats.anova_lm(model, typ=2)
ss["eta_sq"]   = ss["sum_sq"] / ss["sum_sq"].sum()
ss["omega_sq"] = ((ss["sum_sq"] - ss["df"] * model.mse_resid) /
                  (ss["sum_sq"].sum() + model.mse_resid))
print(ss.round(4))

# Tukey HSD post-hoc: which level pairs differ?
tukey = pairwise_tukeyhsd(df["yield"], df["tool"], alpha=0.05)
print(tukey.summary())
```

**Statistical significance ≠ practical significance.** η² < 0.01 means
"this factor explains < 1% of the variance" — even if p < 0.0001, the
effect may be irrelevant. Always report effect size alongside p-values.
