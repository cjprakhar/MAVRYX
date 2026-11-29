"""Stage 2 diagnostic: why does A1 slightly lose to A0_none in LARGER_SPIKE?  TUNING SEEDS 1000-1029 ONLY.

Reports unmet, units moved, repositioning trips and thrash (a vehicle ordered to move again within 6 steps of
its previous reposition order) versus the move penalty, for A1 and the NominalPlanner.
Run:  python diag_larger_spike.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from evaluation.scenarios import TUNING_SEEDS, all_scenarios
from evaluation.suite import run_suite


def main() -> None:
    sc = all_scenarios()["LARGER_SPIKE"]
    names = ["A0", "A0_none", "NominalPlanner", "A1"] + [f"A1(mc={m},H=6,g=0.05)" for m in (0.1, 0.25, 1.0, 2.0)]
    df = run_suite([sc], names, list(TUNING_SEEDS), workers=6, progress=False)
    df.to_csv("results/diag_larger_spike_tuningseeds.csv", index=False)
    g = df.groupby("policy").agg(unmet=("unmet_including_pending", "mean"), moved=("units_moved", "mean"),
                                 repo=("reposition_trips", "mean"), dispatch=("dispatch_trips", "mean"),
                                 resp=("avg_response_time", "mean"))
    piv = df.pivot(index="seed", columns="policy", values="unmet_including_pending")
    g["A0_none - policy (paired)"] = (piv["A0_none"].values[:, None] - piv[g.index].values).mean(axis=0)
    print("LARGER_SPIKE, tuning seeds 1000-1029 (diagnostic only)")
    print(g.loc[names].round(2).to_string())
    print("\nunmet per phase (spike D steps 60-119) on tuning seeds is not stored; see per-seed CSV.")


if __name__ == "__main__":
    main()
