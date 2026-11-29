"""Day-2 evaluation driver.

    python run_day2.py eval        # run all scenarios x policies x seeds 0-29 -> results/day2_metrics.csv
    python run_day2.py report      # summary CSV/markdown from the metrics file
    python run_day2.py figures     # figures (needs the metrics file; re-runs a few seeds for time series)

Seeds 0-29 are evaluation seeds.  A1's configuration is read from results/a1_frozen_config.json
(frozen on TUNING / seeds 1000-1029 before this script was ever run).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

from evaluation.day2_report import POLICY_ORDER, head_to_head, success_table, summarise
from evaluation.scenarios import EVAL_SEEDS, all_scenarios
from evaluation.suite import run_suite

R = Path(__file__).resolve().parent / "results"


def do_eval(n_seeds: int = 30, workers: int = 6, out: str = "day2_metrics.csv", policies=None) -> None:
    t = time.time()
    df = run_suite(list(all_scenarios().values()), policies or POLICY_ORDER, list(EVAL_SEEDS)[:n_seeds], workers)
    R.mkdir(exist_ok=True)
    df.to_csv(R / out, index=False)
    print(f"wrote {R / out} ({len(df)} rows) in {time.time() - t:.0f}s")


def fmt(x, d=2):
    return "n/a" if x is None or x != x else f"{x:.{d}f}"


def do_report() -> None:
    df = pd.read_csv(R / "day2_metrics.csv")
    s = summarise(df)
    s.to_csv(R / "day2_summary.csv", index=False)
    succ = success_table(s)
    succ.to_csv(R / "day2_success.csv", index=False)
    h_nom = head_to_head(df, "A1", "NominalPlanner")
    h_none = head_to_head(df, "A1", "A0_none")
    h_noaci = head_to_head(df, "A1", "A1_noACI")
    h_h1 = head_to_head(df, "A1", "A1_horizon1")
    for name, t in (("a1_vs_nominal", h_nom), ("a1_vs_a0none", h_none), ("a1_vs_noaci", h_noaci), ("a1_vs_h1", h_h1)):
        t.to_csv(R / f"day2_{name}.csv", index=False)
    print(succ.round(2).to_string(index=False))


def do_figures() -> None:
    from visualization import day2_figures as F
    df = pd.read_csv(R / "day2_metrics.csv")
    for f in (F.bars(df, R / "fig_unmet_bars.png"), F.calibration(df, R / "fig_calibration.png"),
              F.timeseries(R / "fig_timeseries.png"), F.long_horizon(df, R / "fig_long_horizon.png")):
        print("wrote", f)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "eval" and len(sys.argv) > 2:          # python run_day2.py eval <out.csv> [nseeds] [policy,policy]
        do_eval(int(sys.argv[3]) if len(sys.argv) > 3 else 30, 6, sys.argv[2],
                sys.argv[4].split(",") if len(sys.argv) > 4 else None)
    else:
        {"eval": do_eval, "report": do_report, "figures": do_figures}[cmd]()
