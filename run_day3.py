"""Day-3 evaluation driver (seeds 0-29).

    python run_day3.py eval_cd        # A1_cd, Nominal_cd on the 7 Day-2 scenarios      -> results/day3_cd_metrics.csv
    python run_day3.py eval_expl      # exploratory misspecified family, all comparators -> results/day3_expl_metrics.csv
    python run_day3.py eval_noshock   # false-alarm runs (TUNING demand without shocks)   -> results/day3_noshock_metrics.csv
    python run_day3.py eval_robust    # robustness: one factor at a time on TUNING        -> results/day3_robust_metrics.csv
    python run_day3.py report         # summary CSVs
Frozen configs: results/a1_frozen_config.json (A1, v1) and results/a1_frozen_config_v3.json (change detector).
"""
from __future__ import annotations

import sys
import time
from dataclasses import replace
from pathlib import Path

import pandas as pd

from environment.travel_matrix import TravelMatrix
from evaluation.scenarios import EVAL_SEEDS, all_scenarios, exploratory_scenarios, tuning
from evaluation.suite import run_suite

R = Path(__file__).resolve().parent / "results"
EXPL_POLICIES = ["A0", "A0_none", "NominalPlanner", "A1", "A1_noACI", "A1_noQuantiles", "A1_cd", "Nominal_cd", "Oracle"]
ROBUST_POLICIES = ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Oracle"]


def robust_scenarios():
    base = tuning()
    out = []
    for fleet in (14, 26):
        out.append(replace(base.with_fleet(fleet), name=f"fleet={fleet}"))
    for scale in (0.7, 1.3):
        m = (TravelMatrix().array * scale)
        import numpy as np
        m = np.maximum(np.rint(m), 1).astype(int)
        np.fill_diagonal(m, 0)
        sim = replace(base.sim, travel=TravelMatrix(m))
        out.append(replace(base, name=f"travel_x{scale}", sim=sim))
    for mw in (3, 6):
        out.append(replace(base, name=f"max_wait={mw}", sim=replace(base.sim, max_wait=mw)))
    return out


def _run(scs, pols, out, seeds=EVAL_SEEDS):
    t = time.time()
    df = run_suite(scs, pols, list(seeds), 6, progress=False)
    df.to_csv(R / out, index=False)
    print(f"wrote {R / out} ({len(df)} rows) in {time.time() - t:.0f}s", flush=True)


def report():
    """Builds the Day-3 table CSVs from the metrics files (then run make_day3_md.py)."""
    from evaluation.day3_report import detection_table, paired_table
    from evaluation.scenarios import exploratory_scenarios
    old = pd.read_csv(R / "day2_metrics_rerun_ortools.csv")
    cd = pd.read_csv(R / "day3_cd_metrics.csv")
    df = pd.concat([old[old.policy.isin(["A0", "A0_none", "NominalPlanner", "A1", "Oracle"])], cd], ignore_index=True)
    df.to_csv(R / "day3_combined_7scen.csv", index=False)
    scs = all_scenarios()
    paired_table(df, scs, ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Nominal_cd", "Oracle"]).to_csv(R / "day3_7scen_table.csv", index=False)
    detection_table(cd, scs).to_csv(R / "day3_detection.csv", index=False)
    ex = pd.read_csv(R / "day3_expl_metrics.csv")
    paired_table(ex, exploratory_scenarios(), EXPL_POLICIES).to_csv(R / "day3_exploratory_table.csv", index=False)
    detection_table(ex, exploratory_scenarios()).to_csv(R / "day3_exploratory_detection.csv", index=False)
    rb = pd.read_csv(R / "day3_robust_metrics.csv")
    paired_table(rb, {n: tuning() for n in rb.scenario.unique()}, ROBUST_POLICIES).to_csv(R / "day3_robust_table.csv", index=False)
    print("tables written")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "report":
        report()
        sys.exit(0)
    if cmd == "eval_cd":
        _run(list(all_scenarios().values()), ["A1_cd", "Nominal_cd"], "day3_cd_metrics.csv")
    elif cmd == "eval_expl":
        _run(list(exploratory_scenarios().values()), EXPL_POLICIES, "day3_expl_metrics.csv")
    elif cmd == "eval_noshock":
        sc = replace(tuning().without_shocks(), name="NOSHOCK_FALSE_ALARM")
        _run([sc], ["A1_cd", "Nominal_cd"], "day3_noshock_metrics.csv")
    elif cmd == "eval_robust":
        _run(robust_scenarios() + [replace(tuning(), name="baseline")], ROBUST_POLICIES, "day3_robust_metrics.csv")
