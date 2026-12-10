# Eval results

Run on 2026-12-10, against the skill as of this commit. Each run was a fresh
subagent in its own empty folder holding only that scenario's CSV, with the
same Python environment. The skill arm was told to read a copy of `SKILL.md`
first. The baseline arm had the same prompt with the skill off limits. Both
arms of a scenario were launched together.

## Pass counts

Expectations are in `evals.json`. A pass means the final answer or the files
the run wrote meet the expectation as written.

| Scenario | Sonnet + skill | Sonnet baseline | Haiku + skill |
|---|---|---|---|
| 1 Nested box plot (6) | 6 | 2 | 6 |
| 2 Driver ranking (7), first run | 6 | 7 | 7 |
| 2 Driver ranking (7), after the fix below | 7 | — | — |
| 3 Excursion RCA (7), rerun | 6 | 5 | — |

Cost per run (subagent tokens, wall time): Sonnet + skill 74–87k, 37–69 s;
Sonnet baseline 60–61k, 30–45 s; Haiku + skill 80–126k, 73–131 s. The skill
adds about 15–25k tokens per Sonnet run.

Not run: Haiku baseline and any Opus arm.

## What each scenario showed

**1 Nested box plot: discriminating.** Without the skill, Sonnet drew one
box per chamber with PM age in a separate scatter. It had no nesting, no n
under the boxes, points drawn over the boxes in the same colour, and no
check of the line effect against chamber-to-chamber spread. Both skill runs
built the nested line › chamber › PM-bin chart with points under thin
boxes, a fixed category axis and a zoomable value axis. Both also judged the
line effect against chambers (a mixed model on Sonnet, and on Haiku a stated
caveat that two chambers per line cannot separate the two).

**2 Driver ranking: the skill made Sonnet worse, then better.** On the first
run, Sonnet with the skill missed the curved `flow` effect that the baseline
found. Its linear R² was 0.45, above the skill's R² < 0.4 trigger, so it
reported the linear ranking. It did so even though its own XGBoost model
reached 0.78 held-out R². The fix (`SKILL.md` rule and `feature-importance.md`
trigger table) added the gap between a quick tree model and the linear fit
as a trigger. It also says to check residual curvature against every
predictor and to rank a curved feature by SHAP or permutation importance.
On the rerun Sonnet ranked `flow` first with its shape. Expectations 1–5
(collinear pair, leakage column, missingness flag, row counts, second
method) passed in every arm, so they do not separate the arms. Tighten them,
for example by requiring the VIF value or n for each group.

**3 Excursion RCA: weakly discriminating.** With the first five expectations
every arm passed everything: Sonnet finds the date and E3 without help. Two
expectations taken from the skill's change-point and commonality rules were
added before the rerun: an uncertainty range on the change date, and
protection against chance hits across many tools. On the rerun the skill
arm fitted one interaction model across all tools but gave no date range.
The baseline stated the date only to "a couple of days", gave no lot counts,
and tested tools in a post-change-only regression. A harder version, where
the tool that looks guilty is a proxy for an upstream change, would test
the skill's upstream-tracing rule.

## Transcript notes

- Every skill run opened the right reference file for its task:
  `multi-vari-chart.md` (now `nested-box-plot.md`), `feature-importance.md`,
  `root-cause-analysis.md`.
- Long reference files were often read only in part, for example the first
  ~250 lines of `feature-importance.md` or the first 60 lines of
  `rca-commonality.md`. Rules that change the answer belong near the top of a
  file or in `SKILL.md`, which is where the fix above went.
- `scripts/premodel_audit.py` flagged the row identifier `lot_id` as leakage
  and as collinear in scenario 3, and two runs had to explain the false alarm
  away. Passing `--exclude` works; better would be for the probe to recognise
  all-unique ID columns itself. Open.
