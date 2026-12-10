# pd-skills — Expert data-analyst skill for AI agents

A pandas >= 2.3 expert data-analyst skill for Claude Code (and any agent
that consumes the [Anthropic Agent Skills format](https://docs.anthropic.com/en/docs/claude-code/skills)).
The skill itself is English. A Korean translation of its documents lives in
[`translations/ko/`](translations/ko/README.md) for reading; it is not a skill
and is never installed.

## Install

Via the [vercel-labs/skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add JISUlicious/pd-skills
```

For Claude Code users without the CLI:

```bash
git clone https://github.com/JISUlicious/pd-skills.git
cp -r pd-skills/.claude/skills/data-analyst ~/.claude/skills/   # or project-local
```

The skill answers in the user's language, so Korean users install the same
English skill.

## What's inside

A `SKILL.md` router plus topic-by-topic reference files covering the full
data-analysis workflow, with two complementary entry points: feature
importance (associational) and root-cause analysis (causal). Highlights:

- **EDA workflow** — structured 9-step exploration with point-mass guard,
  Spearman correlations, derived-column / target-leakage check, and
  mandatory **VIF + mixed-type collinearity audit** (numeric, design-matrix
  with one-hot dummies, plus η² / Cramér's V for cross-type bindings).
- **Pre-modeling diagnostics** — null-handling decision tree (with dtype-
  aware association measure), target-skew check, cluster-representative
  selector with priority-ordered rules, log-transform recipe.
- **Feature-importance pipeline** — XGBoost + permutation importance + SHAP
  with cross-method agreement check, three-lens rank table, anti-pattern
  catalog including the rating-tautology trap.
- **Root-cause analysis** — change-point detection (PELT, CUSUM), SPC
  (Shewhart, EWMA, Cp/Cpk), commonality with Fisher exact + lift +
  Bonferroni, causal-inference primer (DAG, DiD, propensity matching,
  dowhy refutation), DOE/ANOVA with effect sizes, occurrence vs. escape
  cause.
- **Qualitative and manufacturing RCA** — MSA gauge check, Pareto,
  Is/Is-Not, Fishbone, 5-Why with statistical falsification, wafer-map
  spatial patterns (KDE, Ripley's K), D5 verification with power
  analysis, and an 8D-framed Tier 2 report with self-contained HTML
  output.
- **Runnable diagnostic probes** — `scripts/` ships the Pre-Modeling
  Diagnostics (collinearity, null audit, leakage, cluster representative,
  plus a combined audit) as CLI probes on pandas/numpy/scipy only, with a
  0 / 1 / 2 exit-code contract and `--json` output for agents and CI.
- **Numeric columns with few values** — codes, set points, grades and
  gauge steps told apart; set points read as a factor and as a number in
  one model (orthogonal polynomial contrasts); probes take `--categorical`
  for codes.
- **Interactive charts, Plotly by default** — every chart lets the reader
  hover for exact values and zoom the value axis, in one self-contained
  file that opens offline. Plotly is the default; any other library or
  language, or a small hand-built HTML/SVG page, is fine when it meets the
  same contract. matplotlib/seaborn only for static deliverables. Includes
  a nested box plot recipe (one box per leaf of a factor hierarchy under a
  stacked level header in every tool, long labels cut with the full text
  on hover, JMP-matching quantiles, variance components).
- **pandas 3.0 compliant** — no `inplace=True`, CoW-safe, lowercase
  frequency aliases, dtype-aware nullable types.

## Skills shipped

| Skill name | Path | Language |
|---|---|---|
| `data-analyst` | `.claude/skills/data-analyst/` | English |

### Korean translation (reference only)

`translations/ko/data-analyst/` is a Korean translation of every document in
the skill, kept 1:1 with the English files so it can be synced by diff. Code
blocks match the English ones; only `# comments` are translated. It is for
reading, not installing:

- It sits outside `.claude/skills/` and is not listed in
  `.claude-plugin/marketplace.json`.
- Its main file is `SKILL.ko.md`, not `SKILL.md`. The skills CLI searches
  subfolders for `SKILL.md`, so this name keeps it out of every install.
- The runnable probes are not copied; only `scripts/README.md` is
  translated.

Installing two language variants side by side made them compete for the
same requests, and the Korean folder name did not match its `name`. See
[`translations/ko/README.md`](translations/ko/README.md) for the sync workflow.

## Verification artifacts

The `analysis/` directory contains scripts that exercised the skill
end-to-end on real public datasets and were used to surface and verify
each diagnostic capability:

- `stress_factors.py` / `stress_factors_ml.py` — synthetic student-stress
  dataset, linear vs. ML cross-check
- `null_collinearity_probe.py` / `skill_diagnostics_check.py` — VIF +
  null-audit verification
- `ames_drivers.py` — Ames Housing end-to-end (rating-tautology check,
  log-transform, fair linear vs. ML comparison)
- `secom_rca.py` — SECOM semiconductor manufacturing RCA (CPD +
  commonality + DiD; demonstrates the SHAP-vs-RCA divergence)
- `vif_mixed_type_probe.py` / `mixed_type_vif_test.py` — mixed-type VIF
  and cross-type binding (η² / Cramér's V)
- `cluster_selector_test.py` — cluster-representative selector (5
  priority rules)

The skill also ships A/B evaluation scenarios in
[`.claude/skills/data-analyst/evals/`](.claude/skills/data-analyst/evals/README.md):
three tasks on seeded synthetic data, each run with and without the skill,
with the latest pass rates in `results.md` there.

These also serve as worked examples of how to apply the skill to a fresh
dataset. The probes under `scripts/` are calibrated against the same Ames
dataset; their expected findings are listed in
[`scripts/README.md`](.claude/skills/data-analyst/scripts/README.md).

## Layout

```
.
├── .claude/
│   └── skills/
│       └── data-analyst/         ← the skill (Anthropic Agent Skills spec)
│           ├── scripts/          ← runnable Pre-Modeling Diagnostic probes
│           └── evals/            ← evaluation scenarios (not loaded at run time)
├── .claude-plugin/
│   └── marketplace.json          ← explicit manifest for the skills CLI
├── translations/
│   └── ko/                       ← Korean translation, reference only (not installed)
│       ├── README.md             ← translation maintenance guide
│       └── data-analyst/         ← SKILL.ko.md + translated reference files
└── analysis/                     ← worked examples / verification scripts
```

## Compatibility

**Portability grade: P0 (portable).** The frontmatter stays within the six
fields of the open Agent Skills spec (it uses `name`, `description`,
`license`, `compatibility` and `metadata`), every `metadata` value is a
string, and the body is plain markdown plus bundled scripts. No
Claude Code–only features (dynamic context injection, `$ARGUMENTS`,
`context: fork`) are used, so the skill loads unchanged in Claude Code,
claude.ai, the API, and other agents that read Agent Skills.

- **Claude Code** — auto-discovered from `.claude/skills/`
- **vercel-labs/skills CLI** — auto-discovered + explicit manifest
- **Cursor / other agents** — copy `.claude/skills/data-analyst/` to the
  agent-specific path (e.g. `.cursor/skills/`)
- **Runtime** — needs Python with pandas 2.3+ and the packages listed in
  the `compatibility` field of `SKILL.md`. Surfaces without network access
  (for example, API code execution) can only use what is preinstalled.

## License & attribution

[MIT](LICENSE). The skill folder carries its own copy as
`.claude/skills/data-analyst/LICENSE.txt`, so the license travels with any
install.

Skill methodology authored by jisu (@JISUlicious). Empirical validation
on public datasets:
[Ames Housing](https://jse.amstat.org/v19n3/decock.pdf) by Dean De Cock,
[SECOM](https://archive.ics.uci.edu/dataset/179/secom) from UCI.
