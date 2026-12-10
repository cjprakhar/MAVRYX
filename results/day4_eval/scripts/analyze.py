"""Integrity checks, tables and hypothesis tests from the raw Day-4 outputs.  Written before any result existed.
Hypothesis rules follow results/day4_hypotheses.md.

    python results/day4_eval/scripts/analyze.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from earlywarn import report as rp                      # noqa: E402
from earlywarn.fa_sweep import summarise                # noqa: E402
from earlywarn.report import md_table                   # noqa: E402

BACKENDS = ("networkx", "ortools")                      # first = primary
UNMET = "unmet_including_pending"
PRESET_ORDER = ["clean", "moderate", "poor"]


def boot(d) -> tuple[float, float, float]:
    """Independent re-implementation of the paired percentile bootstrap (5000 resamples, seed 2026)."""
    d = np.asarray(d, dtype=float)
    m = d[np.random.default_rng(2026).integers(0, len(d), size=(5000, len(d)))].mean(axis=1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def verdict(lo, hi) -> str:
    return "WIN" if lo > 0 else ("LOSS" if hi < 0 else "tie")


def integrity(df, sw, backend) -> list[tuple[str, bool]]:
    cells = df.groupby(["scenario", "seed"])
    scells = sw.groupby(["scenario", "seed"])
    planners = df[df.solver_backend.notna()]
    a = sw[np.isclose(sw.false_alarm_rate, 0.1)].set_index(["scenario", "seed"]).sort_index()
    b = df[(df.policy == "A2") & (df.preset == "clean") & (df.lead == 5)].set_index(["scenario", "seed"]).sort_index()
    return [
        ("150 evaluation cells", cells.ngroups == 150),
        ("5 scenarios x seeds 0-29", df.scenario.nunique() == 5 and sorted(df.seed.unique()) == list(range(30))),
        ("42 runs in every cell, 6300 rows", bool((cells.size() == 42).all()) and len(df) == 6300),
        ("no duplicate runs", not df.duplicated(["scenario", "seed", "policy", "preset", "lead"]).any()),
        ("no missing primary metric", bool(df[UNMET].notna().all() and sw[UNMET].notna().all())),
        ("same demand for all runs in a cell", bool((cells.total_requests.nunique() == 1).all())),
        ("total = served + unmet + pending", bool((df.total_requests == df.requests_served + df.unmet_demand + df.pending_at_end).all())),
        (f"every planner run used {backend}", bool((planners.solver_backend == backend).all())),
        ("sweep: 150 cells, 750 rows", scells.ngroups == 150 and len(sw) == 750 and bool((scells.size() == 5).all())),
        ("sweep rate 0.1 equals eval A2 clean lead 5", bool((a[UNMET] == b[UNMET]).all() and (a.units_moved == b.units_moved).all())),
    ]


def series(d, scn, policy, preset, lead, metric=UNMET):
    if policy in rp.BASE_POLICIES:
        preset, lead = "-", -1
    g = d[(d.scenario == scn) & (d.policy == policy) & (d.preset == preset) & (d.lead == lead)]
    return g.set_index("seed")[metric].sort_index()


def pooled(df):
    """Per (policy, preset, lead, seed): mean over the four shock scenarios (own implementation)."""
    p = df[df.scenario != "NO_SHOCK"].groupby(["policy", "preset", "lead", "seed"], as_index=False)[[UNMET]].mean()
    return pd.concat([df, p.assign(scenario=rp.POOLED)], ignore_index=True)


def lead_table(df) -> pd.DataFrame:
    d = pooled(df)
    rows = []
    for scn in [rp.POOLED, "TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "SHOCK_PLUS_DRIFT", "NO_SHOCK"]:
        for preset in PRESET_ORDER:
            for lead in (0, 2, 5, 10):
                a2 = series(d, scn, "A2", preset, lead)
                row = {"scenario": scn, "preset": preset, "lead": lead, "A2": a2.mean()}
                for ref, tag in (("A1", "A1"), ("Nominal_warn", "NW")):
                    r = series(d, scn, ref, preset, lead)
                    assert len(r) == 30 and list(r.index) == list(a2.index)
                    mean, lo, hi = boot((r - a2).values)
                    row.update({ref: r.mean(), f"diff_vs_{tag}": mean, f"lo_{tag}": lo, f"hi_{tag}": hi,
                                f"verdict_vs_{tag}": verdict(lo, hi)})
                rows.append(row)
    return pd.DataFrame(rows)


def matches_report(table, comp) -> bool:
    """The independently computed table equals earlywarn.report.comparisons."""
    for tag, ref in (("A1", "A1"), ("NW", "Nominal_warn")):
        c = comp[(comp.policy == "A2") & (comp.reference == ref) & (comp.metric == UNMET)]
        m = table.merge(c, on=["scenario", "preset", "lead"], validate="one_to_one")
        if len(m) != len(table):
            return False
        for x, y in ((f"diff_vs_{tag}", "diff"), (f"lo_{tag}", "ci_lo"), (f"hi_{tag}", "ci_hi")):
            if not np.allclose(m[x], m[y], atol=1e-9):
                return False
    return True


def hypotheses(table, sw) -> pd.DataFrame:
    rows = []

    def cell(preset, lead):
        return table[(table.scenario == rp.POOLED) & (table.preset == preset) & (table.lead == lead)].iloc[0]

    words = {"WIN": "supported", "LOSS": "contradicted", "tie": "not supported"}
    p = cell("moderate", 5)
    for h, tag, ref in (("H1", "A1", "A1"), ("H3", "NW", "Nominal_warn")):
        rows.append({"id": h, "test": f"{ref} - A2 unmet, POOLED moderate lead 5", "diff": p[f"diff_vs_{tag}"],
                     "ci_lo": p[f"lo_{tag}"], "ci_hi": p[f"hi_{tag}"], "outcome": words[p[f"verdict_vs_{tag}"]]})
    lo_rate = sw[np.isclose(sw.false_alarm_rate, 0.0)]
    hi_rate = sw[np.isclose(sw.false_alarm_rate, 3.0)]

    def paired(metric, keep):
        a = hi_rate[hi_rate.scenario.isin(keep)].groupby("seed")[metric].mean()
        b = lo_rate[lo_rate.scenario.isin(keep)].groupby("seed")[metric].mean()
        assert len(a) == 30 and list(a.index) == list(b.index)
        return boot((a - b).values)

    a = paired("reposition_trips", ["NO_SHOCK"])
    b = paired(UNMET, list(rp.SHOCK_SCENARIOS))
    held = (a[1] > 0, b[1] > 0)
    h2 = ("supported" if all(held) else "contradicted" if a[2] < 0 and b[2] < 0
          else "partly supported" if any(held) else "not supported")
    for name, t, r in (("H2a", "NO_SHOCK reposition trips, rate 3.0 - rate 0.0", a),
                       ("H2b", "pooled shock-scenario unmet, rate 3.0 - rate 0.0", b)):
        rows.append({"id": name, "test": t, "diff": r[0], "ci_lo": r[1], "ci_hi": r[2],
                     "outcome": "holds" if r[1] > 0 else "does not hold"})
    rows.append({"id": "H2", "test": "H2a and H2b together", "diff": np.nan, "ci_lo": np.nan, "ci_hi": np.nan,
                 "outcome": h2})
    wins = []
    for preset in PRESET_ORDER:
        c = cell(preset, 0)
        wins.append(c.verdict_vs_A1 == "WIN")
        rows.append({"id": f"H4 {preset}", "test": "A1 - A2 unmet, POOLED lead 0", "diff": c.diff_vs_A1,
                     "ci_lo": c.lo_A1, "ci_hi": c.hi_A1, "outcome": c.verdict_vs_A1})
    rows.append({"id": "H4", "test": "no WIN at lead 0 in any preset", "diff": np.nan, "ci_lo": np.nan,
                 "ci_hi": np.nan, "outcome": "contradicted" if any(wins) else "supported"})
    return pd.DataFrame(rows)


def against_history(df) -> pd.DataFrame:
    """OR-Tools run vs stored Day-2 / Day-3 OR-Tools files: same scenario, policy and seed."""
    old = pd.concat([pd.read_csv(ROOT / "results/day2_metrics_rerun_ortools.csv"),
                     pd.read_csv(ROOT / "results/day3_cd_metrics.csv")], ignore_index=True)
    new = df[(df.preset == "-") & (df.scenario != "NO_SHOCK")]
    m = new.merge(old, on=["scenario", "policy", "seed"], suffixes=("_new", "_old"))
    m["same"] = (m[f"{UNMET}_new"] == m[f"{UNMET}_old"]) & (m.units_moved_new == m.units_moved_old)
    return m.groupby("policy").agg(cells_compared=("same", "size"), identical=("same", "sum")).reset_index()


def main() -> None:
    results = {}
    for backend in BACKENDS:
        d = OUT / backend
        df = pd.read_csv(d / "day4_eval_metrics.csv")
        sw = pd.read_csv(d / "day4_fa_sweep_metrics.csv")
        checks = integrity(df, sw, backend)
        comp = rp.comparisons(df)
        table = lead_table(df)
        checks.append(("independent recomputation equals earlywarn.report", matches_report(table, comp)))
        rp.means_table(df).to_csv(d / "day4_means.csv", index=False)
        comp.to_csv(d / "day4_comparisons.csv", index=False)
        lead = pd.concat([rp.smallest_lead(comp, "A2", ref, m) for ref in ("A1", "Nominal_warn")
                          for m in (UNMET, "unmet_post20")])
        lead.to_csv(d / "day4_smallest_lead.csv", index=False)
        rp.win_tie_loss(comp).to_csv(d / "day4_win_tie_loss.csv", index=False)
        rp.false_alarm_cost(df).to_csv(d / "day4_false_alarm_cost.csv", index=False)
        summarise(sw, df).to_csv(d / "day4_fa_sweep_table.csv", index=False)
        table.to_csv(d / "day4_lead_time_table.csv", index=False)
        hyp = hypotheses(table, sw)
        hyp.to_csv(d / "day4_hypotheses_results.csv", index=False)
        results[backend] = (df, sw, table, hyp, checks, comp, lead)

        print(f"\n######## {backend}")
        for name, ok in checks:
            print(("PASS " if ok else "FAIL ") + name)
        print("solver fallbacks: eval", int(df.solver_fallbacks.fillna(0).sum()), "sweep",
              int(sw.solver_fallbacks.fillna(0).sum()))
        print(hyp.round(3).to_string(index=False))
        print(table[table.scenario == rp.POOLED].drop(columns="scenario").round(2).to_string(index=False))
        print("\nsmallest winning lead (unmet incl. pending)")
        l = lead[lead.metric == UNMET]
        print(l[["scenario", "preset", "comparison", "smallest_winning_lead", "all_winning_leads", "losing_leads"]].to_string(index=False))
        print("\nwin/tie/loss"); print(rp.win_tie_loss(comp).to_string(index=False))
        print("\nfalse-alarm cost on NO_SHOCK"); print(rp.false_alarm_cost(df).round(2).to_string(index=False))
        print("\nfalse-alarm sweep"); print(summarise(sw, df).round(2).to_string(index=False))
        means = rp.means_table(df)
        t = means[(means.scenario == rp.POOLED)]
        print("\npooled means"); print(t[["policy", "preset", "lead", UNMET, "unmet_post20", "reposition_trips",
                                          "unnecessary_moves", "gap_closed_A0none_to_Oracle"]].round(2).to_string(index=False))
        base = df[df.preset == "-"].groupby(["scenario", "policy"])[UNMET].mean().unstack().round(2)
        print("\nbase policies by scenario"); print(base.to_string())

    print("\n######## OR-Tools run vs stored historical files")
    print(against_history(results["ortools"][0]).to_string(index=False))


if __name__ == "__main__":
    main()
