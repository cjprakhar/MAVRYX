"""Day-3 tables: paired comparisons vs A0, A0_none and NominalPlanner (seeds 0-29, paired bootstrap 95% CI)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from evaluation.day2_report import first_shock_adapt
from evaluation.detection_stats import summarise as detection_summary
from evaluation.metrics import gap_closed, paired_bootstrap_ci

N_BOOT = 5000
REFS = ("A0", "A0_none", "NominalPlanner")


def paired_table(df: pd.DataFrame, scenarios: dict, policies: list[str]) -> pd.DataFrame:
    """One row per (scenario, policy): mean unmet and paired (ref - policy) differences with CI.

    Positive difference = the policy has FEWER unmet requests than the reference.
    """
    rng = np.random.default_rng(99)
    rows = []
    for scn, g in df.groupby("scenario", sort=False):
        piv = g.pivot(index="seed", columns="policy", values="unmet_including_pending")
        horizon = scenarios[scn].horizon
        ad = first_shock_adapt(df, scn, horizon)
        ad = pd.Series(ad.values, index=pd.MultiIndex.from_frame(g[["policy", "seed"]]))
        for p in [p for p in policies if p in piv.columns]:
            row = {"scenario": scn, "policy": p, "unmet": piv[p].mean(),
                   "units_moved": g[g.policy == p].units_moved.mean(),
                   "repo_trips": g[g.policy == p].reposition_trips.mean()}
            for ref in REFS:
                if ref in piv.columns and ref != p:
                    m, lo, hi = paired_bootstrap_ci((piv[ref] - piv[p]).values, N_BOOT, 0.05, rng)
                    row[f"vs_{ref}"] = m
                    row[f"vs_{ref}_lo"], row[f"vs_{ref}_hi"] = lo, hi
            if "Oracle" in piv.columns and "A0" in piv.columns:
                row["gap_closed"] = gap_closed(piv["A0"].mean(), piv[p].mean(), piv["Oracle"].mean())
            if p in ad.index.get_level_values(0) and "A0" in ad.index.get_level_values(0):
                row["adapt_first_censored"] = ad.loc[p].mean()
                row["adapt_A0_minus_pol"] = (ad.loc["A0"].sort_index().values - ad.loc[p].sort_index().values).mean()
            rows.append(row)
    return pd.DataFrame(rows)


def verdicts(tbl: pd.DataFrame, policy: str, ref: str) -> pd.DataFrame:
    """win / tie / loss of ``policy`` vs ``ref`` per scenario (CI excludes 0 = win/loss)."""
    out = []
    t = tbl[tbl.policy == policy]
    for _, r in t.iterrows():
        lo, hi, m = r[f"vs_{ref}_lo"], r[f"vs_{ref}_hi"], r[f"vs_{ref}"]
        out.append({"scenario": r.scenario, f"{policy} vs {ref}": "WIN" if lo > 0 else ("LOSS" if hi < 0 else "tie"),
                    "mean diff (ref - pol)": m, "ci_lo": lo, "ci_hi": hi})
    return pd.DataFrame(out)


def detection_table(df: pd.DataFrame, scenarios: dict, policies=("A1_cd", "Nominal_cd")) -> pd.DataFrame:
    rows = []
    for scn, g in df.groupby("scenario", sort=False):
        for p in policies:
            gp = g[g.policy == p]
            if len(gp) and "cd_log" in gp:
                s = detection_summary(gp, scenarios[scn])
                s.update({"scenario": scn, "policy": p})
                rows.append(s)
    return pd.DataFrame(rows)
