#!/usr/bin/env python3
"""ASSERTS: every multicollinear cluster resolves to one defensible
representative. PASS means each cluster has a clear keep/drop split you can
apply mechanically. FAIL means at least one cluster is a genuine tie — and
picking arbitrarily there is the most common silent error in driver analysis,
because the feature you keep decides what story the analysis tells.

Priority order: (1) drop an aggregate that equals the sum of its components,
(2) drop summary-named features when their components are present, (3) rank by
the context score, (4) tiebreak on completeness then dynamic range,
(5) refuse to decide and flag for a human.

The context sets priority 3. importance: association with the target.
eda: dispersion. rca: |shift at the change point| in pre-period sigma.

In rca with --order, a process-order rule runs before (1): a member "moved"
if its shift is at least half the cluster's largest, and only the movers at
the earliest process step stay in play; (1)-(5) then pick among them.
Ranking by shift alone keeps whichever sensor amplified the excursion, usually
a downstream symptom, and drops its driver; and sensors that each echo one
upstream variable make (1) mistake that variable for their sum. Without
--order an rca run fails: the representatives are only stand-ins, so report
each cluster as a group and trace it upstream.

Requires: pandas, numpy, scipy  (tier-1)

Usage:
    python cluster_representative.py data.csv --target SalePrice
    python cluster_representative.py data.csv --context eda --rho 0.90
    python cluster_representative.py lots.csv --context rca --time-col date \\
        --change-at 2008-08-21 --order process_order.csv

--order is a JSON object {"feature": step} or a table whose first two
columns are feature and step; a lower step is earlier in the process.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from _probe_utils import (
    EXIT_ERROR,
    SUMMARY_PATTERNS,
    base_parser,
    die,
    find_degenerate,
    load_for_probe,
    load_table,
    report,
    split_columns,
)

MIN_PRE_ROWS = 30
UPSTREAM_ELIGIBLE = 0.5  # a member "moved" if its shift is >= half the cluster's largest


def find_clusters(X: pd.DataFrame, rho_threshold: float = 0.85) -> "list[list[str]]":
    """Group features by hierarchical clustering on |Spearman ρ|.

    Average linkage on 1-|ρ| means a cluster is a set of features that are
    mutually redundant, not just a chain of pairwise-correlated neighbours.
    """
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform

    if X.shape[1] < 2:
        return []
    corr = X.corr(method="spearman").abs().fillna(0.0)
    dist = 1.0 - corr.to_numpy()
    np.fill_diagonal(dist, 0.0)
    dist = np.clip((dist + dist.T) / 2, 0, None)  # enforce exact symmetry
    Z = linkage(squareform(dist, checks=False), method="average")
    labels = fcluster(Z, t=1 - rho_threshold, criterion="distance")
    clusters = [list(corr.columns[labels == lbl]) for lbl in sorted(set(labels))]
    return [c for c in clusters if len(c) > 1]


def find_aggregate(
    X: pd.DataFrame, cluster_cols: "list[str]", threshold: float = 0.99
) -> "str | None":
    """Return the cluster member best predicted by the rest (R² ≥ threshold).

    When several members qualify — the perfect-sum case `agg = a + b + c`,
    where any of the four is predictable from the other three — prefer the
    largest mean magnitude. Aggregates are sums, so they are numerically
    bigger than their parts, and dropping the sum keeps the more granular
    information.
    """
    Xc = X[cluster_cols].dropna()
    if len(Xc) < len(cluster_cols) + 1:
        return None
    candidates = []
    for col in cluster_cols:
        others = [c for c in cluster_cols if c != col]
        Xrest = Xc[others].to_numpy(dtype=np.float64)
        y = Xc[col].to_numpy(dtype=np.float64)
        Xd = np.column_stack([np.ones(len(Xrest)), Xrest])
        beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
        ss_tot = ((y - y.mean()) ** 2).sum()
        if ss_tot == 0:
            continue
        r2 = 1 - ((y - Xd @ beta) ** 2).sum() / ss_tot
        if r2 >= threshold:
            candidates.append((col, abs(float(Xc[col].mean()))))
    if not candidates:
        return None
    candidates.sort(key=lambda t: -t[1])
    return candidates[0][0]


def score_members(
    X: pd.DataFrame, y: "pd.Series | None", cols: "list[str]", score_fn=None
) -> pd.Series:
    """Context score per column, highest first. Unscoreable columns score 0."""
    if score_fn is None:
        if y is None:
            score_fn = lambda Xf, _y, c: float(Xf[c].std())  # noqa: E731
        else:
            score_fn = lambda Xf, yf, c: abs(  # noqa: E731
                float(Xf[c].corr(yf, method="spearman"))
            )
    raw = {}
    for c in cols:
        try:
            v = float(score_fn(X, y, c))
        except Exception:  # noqa: BLE001 — a column that cannot be scored ranks last
            v = 0.0
        raw[c] = 0.0 if not np.isfinite(v) else v
    return pd.Series(raw).sort_values(ascending=False)


def select_cluster_representative(
    X: pd.DataFrame,
    y: "pd.Series | None",
    cluster_cols: "list[str]",
    *,
    score_fn=None,
    process_order: "dict[str, float] | None" = None,
) -> "tuple[list[str] | None, list[str] | None, str]":
    """Returns (keep, drop, reason). keep is None when the cluster is ambiguous.

    score_fn(X, y, col) -> float, higher is better. Defaults to |Spearman ρ|
    against the target, or standard deviation when there is no target.

    process_order {col: step}, lower = earlier — RCA only, and it runs before
    every other rule: a member "moved" if it scores >= half the top score, and
    only the movers at the earliest step stay in play. The aggregate rule must
    not see the downstream members first — sensors that are each a linear echo
    of one upstream variable make that variable look like their sum.
    """
    if process_order is not None:
        scores = score_members(X, y, cluster_cols, score_fn)
        movers = scores[scores >= UPSTREAM_ELIGIBLE * scores.iloc[0]].index.tolist()
        unknown = [c for c in movers if c not in process_order]
        if unknown:
            return None, None, f"AMBIGUOUS — no process step for {unknown}"
        first = min(process_order[c] for c in movers)
        lead = [c for c in movers if process_order[c] == first]
        loudest = f"largest shift at {scores.index[0]} ({scores.iloc[0]:.2f})"
        if len(lead) == 1:
            keep, why = lead, f"kept {lead[0]}: most upstream mover (step {first:g})"
        else:
            keep, _, why = select_cluster_representative(X, y, lead, score_fn=score_fn)
            if keep is None:
                return None, None, why
            why = f"step {first:g} movers {lead} -> {why}"
        drop = [c for c in cluster_cols if c not in keep]
        return keep, drop, f"{why}; {loudest}"

    agg = find_aggregate(X, cluster_cols)
    if agg is not None:
        components = [c for c in cluster_cols if c != agg]
        return components, [agg], f"aggregate dropped: {agg} = sum({components})"

    summaries = [
        c for c in cluster_cols if any(p in c.lower() for p in SUMMARY_PATTERNS)
    ]
    components = [c for c in cluster_cols if c not in summaries]
    if summaries and components:
        return components, summaries, f"summary names dropped: {summaries}"

    scores = score_members(X, y, cluster_cols, score_fn)
    if len(scores) == 1:
        return [scores.index[0]], [], "single member"

    top, runner_up = scores.iloc[0], scores.iloc[1]
    if top > 0 and (top - runner_up) / top < 0.05:
        candidates = scores[scores >= runner_up * 0.95].index.tolist()
        tie = pd.Series(
            {
                c: (1 - X[c].isna().mean())
                * (X[c].std() / (abs(X[c].mean()) + 1e-9))
                for c in candidates
            }
        ).sort_values(ascending=False)
        if (
            len(tie) > 1
            and tie.iloc[0] > 0
            and (tie.iloc[0] - tie.iloc[1]) / tie.iloc[0] < 0.05
        ):
            return None, None, f"AMBIGUOUS — needs domain judgement: {candidates}"
        keep = tie.index[0]
    else:
        keep = scores.index[0]

    drop = [c for c in cluster_cols if c != keep]
    return [keep], drop, f"kept {keep} (score={scores[keep]:.3f})"


def load_process_order(path: str) -> "dict[str, float]":
    """feature -> process step from a JSON object or a two-column table."""
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
        if not isinstance(raw, dict):
            raise ValueError("JSON --order must be an object {feature: step}")
        pairs = raw.items()
    else:
        table = load_table(path)
        if table.shape[1] < 2:
            raise ValueError("--order table needs two columns: feature, step")
        pairs = zip(table.iloc[:, 0], table.iloc[:, 1])
    order = {}
    for feature, step in pairs:
        value = pd.to_numeric(step, errors="coerce")
        if pd.notna(value):
            order[str(feature)] = float(value)
    return order


def post_change_mask(times: pd.Series, change_at: str) -> "tuple[pd.Series, pd.Series]":
    """(post, valid): rows at or after the change point, and rows with a usable time."""
    if pd.api.types.is_numeric_dtype(times):
        t, cut = times.astype(float), float(change_at)
    else:
        t, cut = pd.to_datetime(times, errors="coerce"), pd.Timestamp(change_at)
    valid = t.notna()
    return (t >= cut) & valid, valid


def shift_scores(X: pd.DataFrame, post: pd.Series) -> "dict[str, float]":
    """|post mean - pre mean| in pre-period standard deviations, per column."""
    pre_rows, post_rows = X.loc[~post], X.loc[post]
    scores = {}
    for c in X.columns:
        pre, after = pre_rows[c].dropna(), post_rows[c].dropna()
        sd = pre.std()
        if len(pre) < MIN_PRE_ROWS or after.empty or not sd > 0:
            scores[c] = 0.0
        else:
            scores[c] = abs(float(after.mean() - pre.mean())) / float(sd)
    return scores


def run(
    df: pd.DataFrame,
    target: "str | None" = None,
    exclude: "tuple[str, ...]" = (),
    rho: float = 0.85,
    context: str = "importance",
    time_col: "str | None" = None,
    change_at: "str | None" = None,
    process_order: "dict[str, float] | None" = None,
) -> dict:
    """Find multicollinear clusters and resolve each to a representative."""
    if context == "rca":
        if time_col is None or change_at is None:
            raise ValueError("--context rca needs --time-col and --change-at")
        if time_col not in df.columns:
            raise ValueError(f"--time-col {time_col!r} is not a column")
        exclude = tuple(exclude) + (time_col,)
    num_cols, _cat = split_columns(df, target, tuple(exclude))
    degenerate = find_degenerate(df, num_cols)
    if len(degenerate):
        num_cols = [c for c in num_cols if c not in set(degenerate["feature"])]

    if len(num_cols) < 2:
        return {
            "check": "cluster-representative",
            "passed": True,
            "summary": "fewer than 2 usable numeric columns — nothing to cluster",
            "tables": {},
            "notes": [],
        }

    y = df[target] if (target and context == "importance") else None
    if context == "importance" and y is None:
        context = "eda"

    X = df[num_cols].apply(pd.to_numeric, errors="coerce")
    clusters = find_clusters(X, rho)

    score_fn, order = None, None
    if context == "rca":
        post, valid = post_change_mask(df[time_col], change_at)
        n_pre, n_post = int((valid & ~post).sum()), int(post.sum())
        if n_pre < MIN_PRE_ROWS or n_post == 0:
            raise ValueError(
                f"--change-at leaves {n_pre} pre / {n_post} post rows — "
                f"need >= {MIN_PRE_ROWS} pre and >= 1 post"
            )
        shift = shift_scores(X.loc[valid], post.loc[valid])
        score_fn = lambda _X, _y, c: shift[c]  # noqa: E731
        order = process_order

    notes = [
        f"clusters formed at |rho| >= {rho:g}; ranking context = {context}"
        + (
            f" (shift at {change_at}: {n_pre} pre / {n_post} post rows)"
            if context == "rca"
            else "" if y is not None else " (no target — ranking by dispersion)"
        )
    ]
    if not clusters:
        return {
            "check": "cluster-representative",
            "passed": True,
            "summary": f"no multicollinear clusters at |rho| >= {rho:g}",
            "tables": {},
            "notes": notes,
        }

    rows, ambiguous, keep_all = [], 0, set(num_cols)
    for members in clusters:
        keep, drop, reason = select_cluster_representative(
            X, y, members, score_fn=score_fn, process_order=order
        )
        if keep is None:
            ambiguous += 1
            rows.append(
                {
                    "cluster": ", ".join(members),
                    "keep": "(ambiguous)",
                    "drop": "",
                    "reason": reason,
                }
            )
            continue
        keep_all -= set(drop)
        rows.append(
            {
                "cluster": ", ".join(members),
                "keep": ", ".join(keep),
                "drop": ", ".join(drop),
                "reason": reason,
            }
        )

    tables = {"Cluster resolutions": pd.DataFrame(rows)}
    notes.append(
        f"surviving feature set ({len(keep_all)}): "
        f"{sorted(keep_all)[:12]}{'…' if len(keep_all) > 12 else ''}"
    )
    notes.append(
        "re-run collinearity_probe.py on the surviving set — a feature still "
        "above VIF 5 means the cluster was drawn too tight; lower --rho and retry"
    )

    if context == "rca":
        notes.append(
            "dropped members moved with the kept one — name them beside it in "
            "the report, and trace the kept member upstream before calling it "
            "the root cause (rca-causal-analysis.md § Tracing upstream)"
        )

    stand_in = context == "rca" and order is None
    passed = ambiguous == 0 and not stand_in
    if stand_in:
        summary = (
            f"{len(clusters)} cluster(s) without --order — each 'keep' is only "
            "the largest-shift stand-in; report clusters as groups"
        )
    elif passed:
        summary = (
            f"{len(clusters)} cluster(s) resolved; "
            f"{len(num_cols) - len(keep_all)} feature(s) to drop"
        )
    else:
        summary = f"{ambiguous} of {len(clusters)} cluster(s) ambiguous — needs a human"
    return {
        "check": "cluster-representative",
        "passed": passed,
        "summary": summary,
        "tables": tables,
        "notes": notes,
    }


def main(argv: "list[str] | None" = None) -> int:
    p = base_parser(
        "Find multicollinear feature clusters and pick one representative per "
        "cluster using the documented priority order.",
        epilog=__doc__,
    )
    p.add_argument(
        "--rho", type=float, default=0.85, help="|Spearman rho| for cluster membership (default 0.85)"
    )
    p.add_argument(
        "--context",
        choices=["importance", "eda", "rca"],
        default="importance",
        help="importance ranks by |rho(target)| (needs --target); eda ranks by "
        "dispersion; rca keeps the most upstream member that shifted",
    )
    p.add_argument("--time-col", default=None, help="rca: time or sequence column")
    p.add_argument("--change-at", default=None, help="rca: change point (date or number)")
    p.add_argument(
        "--order", default=None, help="rca: process order file (JSON or feature,step table)"
    )
    args = p.parse_args(argv)

    df = load_for_probe(args)
    try:
        order = load_process_order(args.order) if args.order else None
        result = run(
            df,
            target=args.target,
            exclude=tuple(args.exclude),
            rho=args.rho,
            context=args.context,
            time_col=args.time_col,
            change_at=args.change_at,
            process_order=order,
        )
    except (OSError, ValueError) as exc:
        die(str(exc))
    return report(
        result["check"],
        result["passed"],
        result["summary"],
        result["tables"],
        result["notes"],
        as_json=args.as_json,
    )


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(EXIT_ERROR)
