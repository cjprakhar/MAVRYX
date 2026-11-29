"""Stage A5 - headroom report: A0 vs clairvoyant Oracle on every scenario, evaluation seeds 0-29.

Run:  python headroom.py            (writes results/headroom.csv, prints the table)
Uses ONLY A0 and the Oracle - no A1 result is consulted (scenario-edit rule).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from evaluation.scenarios import EVAL_SEEDS, all_scenarios
from evaluation.suite import run_suite


def headroom_table(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["scenario", "policy"])["unmet_including_pending"].mean().unstack("policy")
    g["headroom_pct"] = (g["A0"] - g["Oracle"]) / g["A0"].where(g["A0"] > 0) * 100
    g["requests"] = df[df.policy == "A0"].groupby("scenario")["total_requests"].mean()
    return g[["requests", "A0", "Oracle", "headroom_pct"]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="scenario names")
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", type=Path, default=Path("results/headroom.csv"))
    a = ap.parse_args()
    scs = all_scenarios()
    names = a.only or list(scs)
    df = run_suite([scs[n] for n in names], ["A0", "Oracle"], list(EVAL_SEEDS)[: a.seeds], a.workers)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    t = headroom_table(df)
    t.to_csv(a.out)
    pd.set_option("display.width", 140)
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
