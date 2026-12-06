"""EXPLORATORY simulated-reviewer experiment (Day 4B, stage 4).

Cost / value of a human-review step under simple SCRIPTED reviewers - not human behaviour.

    MAVRYX_BACKEND=networkx python -m review.experiment                # run + report
    python -m review.experiment --report-only                          # rebuild the table from the CSV

Defaults: frozen A1 (results/a1_frozen_config.json) and A1_cd (+ results/a1_frozen_config_v3.json),
unchanged; scenarios TUNING and LARGER_SPIKE; evaluation seeds 0-29; reviewers none (baseline),
approve_all, threshold 0.4 / 0.55 / 0.7, delay_1.  The thresholds are the card's own label cut-offs
(0.4 = reject "low", 0.7 = keep only "high") and their midpoint, fixed before the run; nothing is
tuned on these seeds.  Policy names are ``evaluation.suite.make_policy`` names.

Outputs: results/day4b_review_metrics.csv (one row per run), results/day4b_review_table.csv
(per variant: means and paired bootstrap 95 % CI of variant - baseline).
"""
from __future__ import annotations

import argparse
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from evaluation.experiments import make_trace, run_episode
from evaluation.metrics import paired_bootstrap_ci
from evaluation.scenarios import EVAL_SEEDS, all_scenarios
from evaluation.suite import make_policy
from review.reviewer import (STAT_KEYS, ApproveAllReviewer, DelayReviewer, ReviewedPolicy,
                             ThresholdReviewer)

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
THRESHOLDS = (0.4, 0.55, 0.7)
BASELINE = "none"
DIFF_METRICS = ("unmet_including_pending", "units_moved", "reposition_trips")
N_BOOT, BOOT_SEED = 10_000, 2026
CONFIG_FILES = "results/a1_frozen_config.json;results/a1_frozen_config_v3.json"


def reviewer_variants(thresholds=THRESHOLDS) -> dict:
    out = {BASELINE: None, "approve_all": ApproveAllReviewer}
    for t in thresholds:
        out[f"threshold_{t:g}"] = (lambda t=t: ThresholdReviewer(t))
    out["delay_1"] = DelayReviewer
    return out


def run_cell(args) -> list[dict]:
    """One (scenario, policy, seed): every reviewer variant on the identical trace."""
    scenario_name, policy_name, seed, thresholds = args
    scenario = all_scenarios()[scenario_name]
    trace = make_trace(scenario, seed)
    rows, base_history = [], None
    for variant, factory in reviewer_variants(thresholds).items():
        policy = make_policy(policy_name)
        if factory is not None:
            policy = ReviewedPolicy(policy, factory(), scenario_name, run_id=f"seed{seed}")
        rec = run_episode(policy, scenario, seed, trace=trace)
        m = rec.metrics
        assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
        if base_history is None:
            base_history = rec.result.history
        row = {"scenario": scenario_name, "policy": policy_name, "reviewer": variant, "seed": seed,
               "history_matches_baseline": bool(rec.result.history.equals(base_history))}
        for k in ("total_requests", "unmet_demand", "pending_at_end", "unmet_including_pending",
                  "units_moved", "dispatch_trips", "reposition_trips", "solver_backend",
                  "solver_version", "python_version", "solver_fallbacks"):
            row[k] = m[k]
        for k in STAT_KEYS:
            row[k] = m.get(f"review_{k}", 0)
        rows.append(row)
    return rows


def git_state() -> str:
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True,
                                        check=True).stdout.strip()
        dirty = run("status", "--porcelain", "--untracked-files=no", "--", "*.py", "*.json")
        return run("rev-parse", "--short", "HEAD") + ("+uncommitted" if dirty else "")
    except Exception:                                                   # pragma: no cover
        return "unknown"


def run(scenarios, policies, seeds, thresholds, workers: int) -> pd.DataFrame:
    cells = [(s, p, int(seed), tuple(thresholds)) for s in scenarios for p in policies for seed in seeds]
    if workers <= 1:
        results = [run_cell(c) for c in cells]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(run_cell, cells, chunksize=1))
    df = pd.DataFrame([r for rows in results for r in rows])
    df["git_commit"] = git_state()
    df["config_files"] = CONFIG_FILES
    return df


def table(df: pd.DataFrame) -> pd.DataFrame:
    """Per (scenario, policy, reviewer): means and paired CI of (reviewer - baseline)."""
    rng = np.random.default_rng(BOOT_SEED)
    rows = []
    for (scn, pol), g in df.groupby(["scenario", "policy"], sort=False):
        base = g[g.reviewer == BASELINE].set_index("seed").sort_index()
        for variant in g.reviewer.unique():
            v = g[g.reviewer == variant].set_index("seed").sort_index()
            assert list(v.index) == list(base.index)
            row = {"scenario": scn, "policy": pol, "reviewer": variant, "n_seeds": len(v),
                   "identical_to_baseline_runs": int(v.history_matches_baseline.sum())}
            for m in DIFF_METRICS:
                row[f"{m}_mean"] = float(v[m].mean())
                mean, lo, hi = paired_bootstrap_ci((v[m] - base[m]).values, N_BOOT, 0.05, rng)
                row[f"{m}_diff"], row[f"{m}_lo"], row[f"{m}_hi"] = mean, lo, hi
            for k in ("units_proposed", "units_rejected", "units_delayed", "units_delayed_sent",
                      "units_delayed_lost"):
                row[f"{k}_mean"] = float(v[k].mean())
            d = v.unmet_including_pending - base.unmet_including_pending
            row["seeds_more_unmet"] = int((d > 0).sum())
            row["seeds_same_unmet"] = int((d == 0).sum())
            row["seeds_less_unmet"] = int((d < 0).sum())
            rows.append(row)
    return pd.DataFrame(rows)


def markdown_table(t: pd.DataFrame) -> str:
    def ci(r, m):
        return "-" if r.reviewer == BASELINE else f"{r[m + '_diff']:+.2f} [{r[m + '_lo']:+.2f}, {r[m + '_hi']:+.2f}]"

    out = ["| scenario | policy | reviewer | unmet incl. pending | Δ unmet [95% CI] | units moved | "
           "Δ units moved [95% CI] | proposed / rejected / delayed (units/run) | seeds more/same/less unmet |",
           "|---|---|---|---|---|---|---|---|---|"]
    for _, r in t.iterrows():
        flow = "-" if r.reviewer == BASELINE else (
            f"{r.units_proposed_mean:.2f} / {r.units_rejected_mean:.2f} / {r.units_delayed_mean:.2f}")
        out.append(f"| {r.scenario} | {r.policy} | {r.reviewer} | {r.unmet_including_pending_mean:.2f} | "
                   f"{ci(r, 'unmet_including_pending')} | {r.units_moved_mean:.2f} | {ci(r, 'units_moved')} | "
                   f"{flow} | {r.seeds_more_unmet}/{r.seeds_same_unmet}/{r.seeds_less_unmet} |")
    return "\n".join(out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenarios", nargs="+", default=["TUNING", "LARGER_SPIKE"])
    ap.add_argument("--policies", nargs="+", default=["A1", "A1_cd"])
    ap.add_argument("--seeds", type=int, nargs="+", default=list(EVAL_SEEDS))
    ap.add_argument("--thresholds", type=float, nargs="+", default=list(THRESHOLDS))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--prefix", default="day4b_review")
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args(argv)
    metrics = RESULTS / f"{a.prefix}_metrics.csv"
    if not a.report_only:
        t0 = time.time()
        df = run(a.scenarios, a.policies, a.seeds, a.thresholds, a.workers)
        df.to_csv(metrics, index=False)
        print(f"wrote {metrics} ({len(df)} runs, {time.time() - t0:.0f}s, "
              f"{df.solver_version.iloc[0]}, commit {df.git_commit.iloc[0]})")
    t = table(pd.read_csv(metrics))
    t.to_csv(RESULTS / f"{a.prefix}_table.csv", index=False)
    print(markdown_table(t).replace("Δ", "d"))


if __name__ == "__main__":
    main()
