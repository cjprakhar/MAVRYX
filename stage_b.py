"""Stage B - first paired comparison: A0 vs NominalPlanner (A1-lite) on TUNING, tuning seeds 1000-1029."""
from __future__ import annotations

import numpy as np
import pandas as pd

from evaluation.metrics import gap_closed, improvement_percent, paired_bootstrap_ci
from evaluation.scenarios import TUNING_SEEDS, tuning
from evaluation.suite import run_suite


def main() -> None:
    names = ["A0", "A0_none", "GreedyDemand", "NominalPlanner", "Oracle"]
    df = run_suite([tuning()], names, list(TUNING_SEEDS), workers=6, progress=False)
    df.to_csv("results/stage_b_tuning_seeds.csv", index=False)
    piv = df.pivot(index="seed", columns="policy", values="unmet_including_pending")
    rng = np.random.default_rng(12345)
    print("TUNING scenario, TUNING seeds 1000-1029 (these seeds are used for tuning; not a held-out result)")
    print(f"{'policy':16s} unmet(mean)  diff vs A0 [95% CI]            improvement%   gap_closed")
    for n in names:
        d = piv["A0"] - piv[n]                       # positive = fewer unmet than A0
        m, lo, hi = paired_bootstrap_ci(d.values, 5000, 0.05, rng)
        gc = gap_closed(piv["A0"].mean(), piv[n].mean(), piv["Oracle"].mean())
        print(f"{n:16s} {piv[n].mean():8.2f}    {m:+6.2f} [{lo:+6.2f},{hi:+6.2f}]   "
              f"{improvement_percent(piv['A0'].mean(), piv[n].mean()):8.1f}     {gc:8.2f}")
    print("\nunits moved (mean):", df.groupby("policy")["units_moved"].mean().round(1).to_dict())
    print("fallbacks:", int(df["solver_fallbacks"].fillna(0).sum()),
          " solve time mean/max (s):", round(df["solve_time_mean"].mean(), 4), round(df["solve_time_max"].max(), 4))


if __name__ == "__main__":
    main()
