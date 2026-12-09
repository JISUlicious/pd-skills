# Evals

Three scenarios that check whether the skill changes what an agent does, not
just whether it triggers. Packaging drops this folder (`evals/` at the skill
root), so nothing here is loaded at run time.

| id | Scenario | File | Known answer hidden in the data |
|---|---|---|---|
| 1 | Multi-vari chart | `files/process.csv` | Chamber C22 runs ~2.5 thick once PM age passes 400 h |
| 2 | Driver ranking | `files/wafers.csv` | `temp_f` duplicates `temp_c`; `final_bin` is cut from the target; a missing `anneal_min` means the anneal was skipped (−3 yield); `flow` has a curved effect a linear fit misses |
| 3 | Excursion RCA | `files/lots.csv` | Defect density steps up on 2026-08-20, only on etch tool E3 (×2.5) |

`files/make_files.py` regenerates the CSVs from fixed seeds. The prompts,
expected outputs and pass/fail expectations are in `evals.json`.

## How to run

Compare the skill against no skill, each run in a fresh session or subagent
so nothing from writing the skill leaks in. Launch both arms at the same
time.

1. Copy the skill without `evals/` to a scratch folder, and give each run its
   own empty folder holding only that scenario's CSV.
2. With skill: tell the agent to read the copied `SKILL.md` first and follow
   it. Baseline: the same prompt, with the skill and this repository off
   limits.
3. Use the same Python environment for every run, with the packages listed in
   the `compatibility` field of `SKILL.md` already installed.
4. Grade each expectation pass or fail from the final answer and the files the
   run wrote. Read the transcripts too: a reference file that is never opened,
   or one opened again and again, says something about the structure.
5. Run the skill arm on at least two models (for example Sonnet and Haiku). A
   skill that is enough for a strong model may leave gaps for a smaller one.

Treat an expectation that passes in both arms as non-discriminating: it
measures nothing about the skill. Rewrite it or drop it.

## Results

See `results.md` for the latest run.
