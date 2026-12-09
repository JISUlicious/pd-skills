"""Regenerate the eval datasets. Run from anywhere: python make_files.py

Each dataset hides one known answer; evals.json checks for it.
- process.csv   chamber C22 runs thick once its PM age passes 400 h
- wafers.csv    collinear temperature pair, informative missingness,
                a column derived from the target, a curved flow effect
- lots.csv      defect density steps up on 2026-08-20, only on etch tool E3
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent


def process(rng):
    rows = []
    chambers = {"L1": ["C11", "C12"], "L2": ["C21", "C22"]}
    shift = {"C11": 0.0, "C12": 0.2, "C21": 0.3, "C22": 0.4}
    start = pd.Timestamp("2026-06-01")
    i = 0
    for line, chs in chambers.items():
        for ch in chs:
            for _ in range(100):
                pm = rng.uniform(0, 600)
                t = 100 + shift[ch] + rng.normal(0, 1.0)
                if ch == "C22" and pm > 400:
                    t += 2.5
                rows.append(dict(lot_id=f"LOT{i:04d}", date=start + pd.Timedelta(days=int(rng.integers(0, 90))),
                                 line=line, chamber=ch, pm_hours=round(pm, 1), thickness=round(t, 3)))
                i += 1
    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    df.to_csv(OUT / "process.csv", index=False)


def wafers(rng, n=600):
    temp_c = rng.normal(350, 5, n)
    temp_f = temp_c * 9 / 5 + 32 + rng.normal(0, 0.3, n)
    pressure = rng.normal(2.0, 0.1, n)
    flow = rng.normal(50, 4, n)
    skipped = rng.random(n) < 0.2
    anneal = np.where(skipped, np.nan, rng.normal(30, 3, n))
    y = (90 + 0.25 * (temp_c - 350) - 8 * (pressure - 2.0)
         - 0.08 * (flow - 50) ** 2 - 3.0 * skipped
         + 0.05 * np.nan_to_num(anneal - 30) + rng.normal(0, 1.0, n))
    final_bin = np.select([y >= 90, y >= 87], ["A", "B"], "C")
    df = pd.DataFrame(dict(wafer_id=[f"W{i:04d}" for i in range(n)], temp_c=temp_c.round(2),
                           temp_f=temp_f.round(2), pressure=pressure.round(3), flow=flow.round(2),
                           anneal_min=np.round(anneal, 1), final_bin=final_bin, yield_pct=y.round(2)))
    df.to_csv(OUT / "wafers.csv", index=False)


def lots(rng):
    rows = []
    start, change = pd.Timestamp("2026-06-01"), pd.Timestamp("2026-08-20")
    i = 0
    for day in range(120):
        date = start + pd.Timedelta(days=day)
        for _ in range(6):
            litho, etch, dep = (f"P{rng.integers(1, 4)}", f"E{rng.integers(1, 5)}", f"D{rng.integers(1, 4)}")
            d = rng.lognormal(np.log(0.10), 0.25)
            if etch == "E3" and date >= change:
                d *= 2.5
            rows.append(dict(lot_id=f"L{i:05d}", date=date.date(), litho_tool=litho, etch_tool=etch,
                             dep_tool=dep, defect_density=round(d, 4)))
            i += 1
    pd.DataFrame(rows).to_csv(OUT / "lots.csv", index=False)


if __name__ == "__main__":
    process(np.random.default_rng(11))
    wafers(np.random.default_rng(22))
    lots(np.random.default_rng(33))
