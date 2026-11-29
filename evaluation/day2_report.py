"""Day-2 summary tables from the per-seed metrics (results/day2_metrics.csv).

PREDEFINED SUCCESS CRITERION (fixed BEFORE any evaluation seed was run; do not edit afterwards)
------------------------------------------------------------------------------------------------
For a scenario, A1 PASSES iff BOTH hold over the 30 paired evaluation seeds (0-29):
  C1  cumulative unmet demand (``unmet_including_pending``) is lower for A1 than for A0 AND the
      paired-bootstrap 95 % CI of the per-seed difference (A0 - A1) excludes zero (lower bound > 0);
  C2  A1 recovers faster: the mean adaptation time after the FIRST shock onset of the scenario is
      smaller for A1 than for A0, where a run that never recovers is censored at
      ``horizon - onset`` steps (``adapt_<onset> == -1`` in the metrics file).
Everything else (vs A0_none, vs NominalPlanner, ablations, gap closed) is reported as context and
does not enter PASS/FAIL.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from evaluation.metrics import gap_closed, improvement_percent, paired_bootstrap_ci
from evaluation.scenarios import all_scenarios

POLICY_ORDER = ["A0", "A0_none", "GreedyDemand", "NominalPlanner", "A1", "A1_noACI", "A1_horizon1",
                "A1_noReliability", "A1_noQuantiles", "Oracle"]
N_BOOT = 5000


def _adapt_cols(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("adapt_")]


def first_shock_adapt(df: pd.DataFrame, scenario: str, horizon: int) -> pd.Series:
    """Per-row adaptation time after the first shock onset, never-recovers censored at horizon-onset."""
    sub = df[df.scenario == scenario]
    cols = [c for c in _adapt_cols(df) if sub[c].notna().any()]
    onset = min(int(c.split("_")[1]) for c in cols)
    a = sub[f"adapt_{onset}"].copy()
    a = a.where(a >= 0, horizon - onset)
    return a


def summarise(df: pd.DataFrame) -> pd.DataFrame:
    scs = all_scenarios()
    rng = np.random.default_rng(2026)
    rows = []
    for scn, g in df.groupby("scenario", sort=False):
        horizon = scs[scn].horizon
        piv = g.pivot(index="seed", columns="policy", values="unmet_including_pending")
        adapt = first_shock_adapt(df, scn, horizon)
        adapt = pd.Series(adapt.values, index=pd.MultiIndex.from_frame(g[["policy", "seed"]]))
        a0m, orm = piv["A0"].mean(), piv["Oracle"].mean()
        shock_cols = [c for c in _adapt_cols(g) if g[c].notna().any()]
        for pol in [p for p in POLICY_ORDER if p in piv.columns]:
            gp = g[g.policy == pol].set_index("seed").sort_index()
            d = (piv["A0"] - piv[pol]).values                       # positive = fewer unmet than A0
            m, lo, hi = paired_bootstrap_ci(d, N_BOOT, 0.05, rng)
            # gap closed with bootstrap over seeds (ratio of means)
            idx = rng.integers(0, len(piv), size=(N_BOOT, len(piv)))
            a0b, pb, ob = (piv["A0"].values[idx].mean(1), piv[pol].values[idx].mean(1), piv["Oracle"].values[idx].mean(1))
            with np.errstate(divide="ignore", invalid="ignore"):
                gcb = (a0b - pb) / (a0b - ob)
            gc = gap_closed(a0m, piv[pol].mean(), orm)
            ad_pol = adapt.loc[pol].sort_index()
            ad_a0 = adapt.loc["A0"].sort_index()
            nev = float(np.mean([(gp[c] == -1).mean() for c in shock_cols])) if shock_cols else float("nan")
            d_ad = (ad_a0.values - ad_pol.values)
            row = {
                "scenario": scn, "policy": pol, "n_seeds": len(gp),
                "unmet_mean": piv[pol].mean(), "unmet_sd": piv[pol].std(ddof=1),
                "diff_vs_A0_mean": m, "diff_vs_A0_lo": lo, "diff_vs_A0_hi": hi,
                "improvement_pct_vs_A0": improvement_percent(a0m, piv[pol].mean()),
                "gap_closed": gc, "gap_closed_lo": float(np.nanpercentile(gcb, 2.5)),
                "gap_closed_hi": float(np.nanpercentile(gcb, 97.5)),
                "resp_mean": gp["avg_response_time"].mean(), "resp_p95": gp["p95_response_time"].mean(),
                "units_moved": gp["units_moved"].mean(),
                "worst_zone_unmet_share": gp["worst_zone_unmet_share"].mean(),
                "adapt_first_censored_mean": ad_pol.mean(),
                "adapt_diff_vs_A0_mean": float(d_ad.mean()),
                "adapt_never_recovers_frac": nev,
            }
            for c in ("cov_calibrated", "cov_nominal", "mean_reliability", "n_solves", "solver_fallbacks",
                      "solve_time_mean", "solve_time_max"):
                row[c] = gp[c].mean() if c in gp and gp[c].notna().any() else float("nan")
            if c := "solve_time_max":
                row["solve_time_max"] = gp[c].max() if gp[c].notna().any() else float("nan")
            row["solver_fallbacks"] = gp["solver_fallbacks"].sum() if gp["solver_fallbacks"].notna().any() else float("nan")
            rows.append(row)
    return pd.DataFrame(rows)


def success_table(summary: pd.DataFrame) -> pd.DataFrame:
    out = []
    for scn, g in summary.groupby("scenario", sort=False):
        a1 = g[g.policy == "A1"].iloc[0]
        c1 = bool(a1.diff_vs_A0_mean > 0 and a1.diff_vs_A0_lo > 0)
        c2 = bool(a1.adapt_diff_vs_A0_mean > 0)
        out.append({"scenario": scn, "A0_unmet": g[g.policy == "A0"].unmet_mean.iloc[0],
                    "A1_unmet": a1.unmet_mean, "diff_A0_minus_A1": a1.diff_vs_A0_mean,
                    "ci_lo": a1.diff_vs_A0_lo, "ci_hi": a1.diff_vs_A0_hi, "C1_unmet_ci_excludes_0": c1,
                    "adapt_A0_minus_A1": a1.adapt_diff_vs_A0_mean, "C2_recovers_faster": c2,
                    "PASS": c1 and c2})
    return pd.DataFrame(out)


def head_to_head(df: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    """Paired (b - a) per scenario: positive = ``a`` has fewer unmet than ``b``."""
    rng = np.random.default_rng(7)
    rows = []
    for scn, g in df.groupby("scenario", sort=False):
        piv = g.pivot(index="seed", columns="policy", values="unmet_including_pending")
        m, lo, hi = paired_bootstrap_ci((piv[b] - piv[a]).values, N_BOOT, 0.05, rng)
        rows.append({"scenario": scn, f"{a}_unmet": piv[a].mean(), f"{b}_unmet": piv[b].mean(),
                     f"diff ({b} - {a})": m, "ci_lo": lo, "ci_hi": hi})
    return pd.DataFrame(rows)
