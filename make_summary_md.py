"""Builds results/day2_summary.md from the CSVs (tables only; interpretation text is below in TEXT)."""
import pandas as pd
R = "results/"
def md(df, nd=2):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join((f"{v:.{nd}f}" if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(out)
s = pd.read_csv(R + "day2_summary.csv"); succ = pd.read_csv(R + "day2_success.csv")
head = pd.read_csv(R + "headroom.csv"); init = pd.read_csv(R + "headroom_initial.csv")
parts = ["# MAVRYX Day 2 - results summary\n",
 "Evaluation seeds 0-29 (paired traces), A1 configuration frozen in `results/a1_frozen_config.json` on TUNING / seeds 1000-1029. "
 "Solver backend: not recorded for this run; solve times indicate OR-Tools (networkx and OR-Tools gave identical results on 8 replayed cells). 2,100 runs, 0 solver fallbacks. "
 "TUNING = tuning *scenario* on held-out *seeds*; the other six are held-out scenario families. All parameters are illustrative.\n",
 "## 1. Headroom (A0 vs clairvoyant Oracle, seeds 0-29)\n", "Final scenarios:\n", md(head),
 "\nInitial scenarios (before the A0/oracle-only edits, planner v2):\n", md(init),
 "\n## 2. Predefined success criterion (A1 vs A0)\n",
 "PASS = (C1) lower unmet with paired-bootstrap 95% CI of (A0-A1) excluding 0, AND (C2) faster mean adaptation after the first shock (never-recovers censored at horizon-onset). Defined before evaluation; see `evaluation/day2_report.py`.\n",
 md(succ)]
for scn, g in s.groupby("scenario", sort=False):
    t = g[["policy", "unmet_mean", "diff_vs_A0_mean", "diff_vs_A0_lo", "diff_vs_A0_hi", "improvement_pct_vs_A0", "gap_closed", "resp_mean", "resp_p95", "units_moved", "worst_zone_unmet_share", "adapt_first_censored_mean", "adapt_never_recovers_frac"]].copy()
    t.columns = ["policy", "unmet", "A0-pol", "CI lo", "CI hi", "impr %", "gap closed", "resp mean", "resp p95", "moved", "worst-zone share", "adapt (1st shock, cens.)", "never-recover frac"]
    parts += [f"\n### {scn}\n", md(t)]
a1 = s[s.policy == "A1"][["scenario", "cov_calibrated", "cov_nominal", "solve_time_mean", "solve_time_max", "solver_fallbacks"]]
parts += ["\n## 3. A1 calibration and solver statistics\n",
          "Coverage = randomized-PIT coverage of the 80% central interval, all horizons h=1..6, pooled zones/steps. 'nominal' = same quantile model without ACI. Solve times in seconds (networkx).\n", md(a1, 4)]
for f, ttl in (("a1_vs_nominal", "A1 vs NominalPlanner"), ("a1_vs_a0none", "A1 vs A0_none"), ("a1_vs_noaci", "A1 vs A1_noACI"), ("a1_vs_h1", "A1 vs A1_horizon1")):
    parts += [f"\n### {ttl} (paired; positive diff = A1 better)\n", md(pd.read_csv(R + f"day2_{f}.csv"))]
parts.append(open("results/day2_interpretation.md", encoding="utf-8").read())
open(R + "day2_summary.md", "w", encoding="utf-8").write("\n".join(parts))
