"""Day-4 tables from ``results/day4_eval_metrics.csv`` (paired bootstrap, same function as Days 2-3).

Sign convention everywhere: ``diff = reference - policy`` of unmet requests, so POSITIVE means the policy
has FEWER unmet requests than the reference.  WIN / LOSS = 95 % CI entirely above / below zero.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from evaluation.metrics import gap_closed, paired_bootstrap_ci

N_BOOT = 5000
BOOT_SEED = 2026
SHOCK_SCENARIOS = ("TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "SHOCK_PLUS_DRIFT")
POOLED = "POOLED_4_SHOCK"
BASE_POLICIES = ("A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Oracle")
REFERENCES = ("A1", "Nominal_warn", "NominalPlanner", "A0_none", "A1_cd")
METRICS = ("unmet_including_pending", "unmet_post20", "avg_response_time", "reposition_trips",
           "units_moved", "unnecessary_moves", "recovery_first")


def with_pooled(df: pd.DataFrame) -> pd.DataFrame:
    """Add a POOLED scenario: per (policy, preset, lead, seed) the mean over the four shock scenarios."""
    sub = df[df.scenario.isin(SHOCK_SCENARIOS)]
    pooled = sub.groupby(["policy", "preset", "lead", "seed"], as_index=False)[list(METRICS)].mean()
    pooled["scenario"] = POOLED
    return pd.concat([df, pooled], ignore_index=True)


def _series(g: pd.DataFrame, policy: str, pname: str, lead: int, metric: str) -> pd.Series | None:
    if policy in BASE_POLICIES:
        pname, lead = "-", -1
    s = g[(g.policy == policy) & (g.preset == pname) & (g.lead == lead)].set_index("seed")[metric].sort_index()
    return s if len(s) else None


def settings(df: pd.DataFrame) -> list[tuple[str, int]]:
    order = {"clean": 0, "moderate": 1, "poor": 2}
    return sorted({(p, int(l)) for p, l in zip(df.preset, df.lead) if p != "-"},
                  key=lambda x: (order.get(x[0], 9), x[1]))


def means_table(df: pd.DataFrame) -> pd.DataFrame:
    d = with_pooled(df)
    rows = []
    for scn, g in d.groupby("scenario", sort=False):
        a0 = _series(g, "A0", "-", -1, "unmet_including_pending").mean()
        none = _series(g, "A0_none", "-", -1, "unmet_including_pending").mean()
        orc = _series(g, "Oracle", "-", -1, "unmet_including_pending").mean()
        for (pol, pname, lead), gg in g.groupby(["policy", "preset", "lead"], sort=False):
            u = gg.unmet_including_pending.mean()
            row = {"scenario": scn, "policy": pol, "preset": pname, "lead": lead, "n_seeds": len(gg)}
            row.update({m: gg[m].mean() for m in METRICS})
            row["gap_closed_A0_to_Oracle"] = gap_closed(a0, u, orc)
            row["gap_closed_A0none_to_Oracle"] = gap_closed(none, u, orc)
            rows.append(row)
    return pd.DataFrame(rows)


def comparisons(df: pd.DataFrame, policies=("A2", "Nominal_warn", "RiskHeuristic"),
                metrics=("unmet_including_pending", "unmet_post20", "reposition_trips",
                         "unnecessary_moves")) -> pd.DataFrame:
    d = with_pooled(df)
    rows = []
    for scn, g in d.groupby("scenario", sort=False):
        for pname, lead in settings(d):
            for pol in policies:
                for ref in REFERENCES:
                    if ref == pol:
                        continue
                    for m in metrics:
                        a, b = _series(g, ref, pname, lead, m), _series(g, pol, pname, lead, m)
                        if a is None or b is None or a.isna().all():
                            continue
                        mean, lo, hi = paired_bootstrap_ci((a - b).values, N_BOOT, 0.05,
                                                           np.random.default_rng(BOOT_SEED))
                        rows.append({"scenario": scn, "preset": pname, "lead": lead, "policy": pol,
                                     "reference": ref, "metric": m, "policy_mean": b.mean(),
                                     "reference_mean": a.mean(), "diff": mean, "ci_lo": lo, "ci_hi": hi,
                                     "verdict": "WIN" if lo > 0 else ("LOSS" if hi < 0 else "tie")})
    return pd.DataFrame(rows)


def smallest_lead(comp: pd.DataFrame, policy: str, reference: str,
                  metric: str = "unmet_including_pending") -> pd.DataFrame:
    """Per (scenario, preset): the smallest lead > 0 at which ``policy`` is a WIN against ``reference``."""
    c = comp[(comp.policy == policy) & (comp.reference == reference) & (comp.metric == metric)]
    rows = []
    for (scn, pname), g in c.groupby(["scenario", "preset"], sort=False):
        wins = sorted(g[(g.verdict == "WIN") & (g.lead > 0)].lead)
        losses = sorted(g[g.verdict == "LOSS"].lead)
        first = g[g.lead == wins[0]].iloc[0] if wins else None
        rows.append({"scenario": scn, "preset": pname, "comparison": f"{policy} vs {reference}",
                     "metric": metric, "smallest_winning_lead": wins[0] if wins else None,
                     "diff": first["diff"] if wins else np.nan,
                     "ci_lo": first.ci_lo if wins else np.nan, "ci_hi": first.ci_hi if wins else np.nan,
                     "all_winning_leads": ",".join(map(str, wins)), "losing_leads": ",".join(map(str, losses))})
    return pd.DataFrame(rows)


def win_tie_loss(comp: pd.DataFrame, metric: str = "unmet_including_pending") -> pd.DataFrame:
    """Counts over the individual (scenario, preset, lead) cells; pooled rows are excluded."""
    c = comp[(comp.metric == metric) & (comp.scenario != POOLED)].copy()
    c["group"] = np.where(c.scenario == "NO_SHOCK", "NO_SHOCK", "shock scenarios")
    t = c.groupby(["policy", "reference", "group", "verdict"]).size().unstack("verdict", fill_value=0)
    for col in ("WIN", "tie", "LOSS"):
        if col not in t:
            t[col] = 0
    return t[["WIN", "tie", "LOSS"]].reset_index()


def false_alarm_cost(df: pd.DataFrame) -> pd.DataFrame:
    """NO_SHOCK: extra unmet and extra moves of a warning policy versus its warning-free base."""
    g = df[df.scenario == "NO_SHOCK"]
    rows = []
    for pname, lead in settings(df):
        for pol, base in (("A2", "A1"), ("Nominal_warn", "NominalPlanner"), ("RiskHeuristic", "A0_none")):
            row = {"preset": pname, "lead": lead, "policy": pol, "base": base}
            for label, m in (("extra_unmet", "unmet_including_pending"), ("extra_moves", "reposition_trips")):
                a, b = _series(g, pol, pname, lead, m), _series(g, base, pname, lead, m)
                mean, lo, hi = paired_bootstrap_ci((a - b).values, N_BOOT, 0.05, np.random.default_rng(BOOT_SEED))
                row.update({label: mean, f"{label}_lo": lo, f"{label}_hi": hi})
            rows.append(row)
    return pd.DataFrame(rows)


def md_table(df: pd.DataFrame, floatfmt: str = "{:.2f}") -> str:
    def f(v):
        if isinstance(v, (float, np.floating)):
            return "n/a" if v != v else floatfmt.format(v)
        return "" if v is None else str(v)

    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(f(v) for v in r) + " |"
                                   for r in df.itertuples(index=False, name=None))
