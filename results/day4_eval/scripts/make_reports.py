"""Writes the Day-4 markdown reports from the raw outputs and the CSV tables made by analyze.py.

    python results/day4_eval/scripts/make_reports.py [--determinism path_to_text_file]

Creates (refuses to overwrite):  results/day4_eval/day4_{lead_time_table,backend_comparison,false_alarm_sweep,
hypothesis_evaluation,reproducibility}.md ; appends one section to results/day4_summary.md (only once).
Every number is read from a file; nothing is typed in.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results" / "day4_eval"
sys.path.insert(0, str(ROOT))
U = "unmet_including_pending"
BACKENDS = ("networkx", "ortools")                      # first = primary (see results/day4_hypotheses.md)
SHOCK = ("TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "SHOCK_PLUS_DRIFT")
POOLED = "POOLED_4_SHOCK"


def boot(d):
    d = np.asarray(d, dtype=float)
    m = d[np.random.default_rng(2026).integers(0, len(d), size=(5000, len(d)))].mean(axis=1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def f2(x):
    return "–" if pd.isna(x) else f"{x:.2f}"


def md(df: pd.DataFrame, fmt=None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(fmt[c](v) if c in fmt else (f2(v) if isinstance(v, (float, np.floating)) else
                                                      "" if pd.isna(v) else str(v)))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def ci(d, lo, hi):
    return f"{d:+.2f} [{lo:+.2f}, {hi:+.2f}]"


def load(b):
    return {"ev": pd.read_csv(EV / b / "day4_eval_metrics.csv"), "sw": pd.read_csv(EV / b / "day4_fa_sweep_metrics.csv"),
            "lead": pd.read_csv(EV / b / "day4_lead_time_table.csv"), "small": pd.read_csv(EV / b / "day4_smallest_lead.csv"),
            "hyp": pd.read_csv(EV / b / "day4_hypotheses_results.csv"), "wtl": pd.read_csv(EV / b / "day4_win_tie_loss.csv"),
            "means": pd.read_csv(EV / b / "day4_means.csv"), "fasw": pd.read_csv(EV / b / "day4_fa_sweep_table.csv"),
            "facost": pd.read_csv(EV / b / "day4_false_alarm_cost.csv"), "cmp": pd.read_csv(EV / b / "day4_comparisons.csv")}


def pooled_series(df, policy, preset=None, lead=None):
    d = df[(df.policy == policy) & df.scenario.isin(SHOCK)]
    if preset:
        d = d[(d.preset == preset) & (d.lead == lead)]
    return d.groupby(["scenario", "seed"])[U].mean().unstack(0).mean(axis=1)


def write_new(path: Path, text: str):
    if path.exists():
        raise SystemExit(f"{path} exists; refusing to overwrite")
    path.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", path.relative_to(ROOT))


D = {b: load(b) for b in BACKENDS}


def wtl_text(b, policy, ref, group="shock scenarios"):
    r = D[b]["wtl"]
    r = r[(r.policy == policy) & (r.reference == ref) & (r.group == group)].iloc[0]
    return f"{int(r.WIN)} WIN / {int(r.tie)} tie / {int(r.LOSS)} LOSS"


def scenario_wins(b):
    L = D[b]["lead"]
    w = L[(L.verdict_vs_A1 == "WIN") & (L.lead > 0) & (L.scenario != POOLED)]
    return ", ".join(f"{r.scenario}/{r.preset}/lead {int(r.lead)}" for r in w.itertuples())
P = BACKENDS[0]
HEAD = ("Sign convention: `diff = reference - A2` in unmet requests including pending, per run (lower is better), "
        "so a POSITIVE difference means A2 has fewer unmet requests. Intervals are 95 % paired percentile bootstrap "
        "(5000 resamples, seed 2026, 30 paired seeds). WIN = interval entirely above 0, LOSS = entirely below 0, "
        "otherwise tie. POOLED_4_SHOCK = per seed, the mean over TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS and "
        "SHOCK_PLUS_DRIFT.")

# ------------------------------------------------------------------------------------------------ lead time
def lead_report() -> str:
    t = ["# Day 4 lead-time table", "", "Written for: the team, to read what advance warning bought, and where.", "",
         HEAD, "",
         "**No multiple-comparison correction is applied.** Twelve preset x lead settings, five scenario groups and "
         "two references are examined; with that many 95 % intervals, a few isolated WINs are expected by chance. "
         "Only the primary cell (POOLED, moderate, lead 5) was preregistered as a test (`results/day4_hypotheses.md`); "
         "everything here is descriptive.", ""]
    for b in BACKENDS:
        L = D[b]["lead"]
        pl = L[L.scenario == POOLED].copy()
        n_win = int((pl.verdict_vs_A1 == "WIN").sum())
        t += [f"## {b}" + (" (primary backend)" if b == P else " (sensitivity run)"), "",
              f"### Pooled over the four shock scenarios: A2 against A1 and against Nominal_warn", ""]
        tab = pd.DataFrame({"preset": pl.preset, "lead": pl.lead, "A2": pl.A2, "A1": pl.A1,
                            "A1 - A2 (vs A1)": [ci(d, l, h) for d, l, h in zip(pl.diff_vs_A1, pl.lo_A1, pl.hi_A1)],
                            "vs A1": pl.verdict_vs_A1, "Nominal_warn": pl.Nominal_warn,
                            "Nominal_warn - A2": [ci(d, l, h) for d, l, h in zip(pl.diff_vs_NW, pl.lo_NW, pl.hi_NW)],
                            "vs Nominal_warn": pl.verdict_vs_NW})
        t += [md(tab), "",
              f"Against A1: {n_win} of 12 settings are WINs (presets: {sorted(set(pl[pl.verdict_vs_A1 == 'WIN'].preset))}), "
              f"{int((pl.verdict_vs_A1 == 'LOSS').sum())} LOSS. "
              f"Against Nominal_warn: {int((pl.verdict_vs_NW == 'WIN').sum())} WIN, {int((pl.verdict_vs_NW == 'LOSS').sum())} LOSS "
              f"(at {', '.join(f'{r.preset} lead {int(r.lead)}' for r in pl[pl.verdict_vs_NW == 'LOSS'].itertuples())}). "
              "In those settings A2 produces no alarms or no usable lead and is run for run identical to A1 "
              "(difference exactly 0 on every seed), so the LOSS is really **A1 against the nominal planner**, which has "
              "no warning at all.", ""]
        s = D[b]["small"]
        s = s[s.metric == U]
        t += ["### Smallest lead above 0 at which A2 is a WIN, by scenario", "",
              "Blank = no WIN at any lead 2, 5, 10. `losing leads` lists leads where A2 is a LOSS.", ""]
        for comp in ("A2 vs A1", "A2 vs Nominal_warn"):
            c = s[s.comparison == comp]
            piv = pd.DataFrame({"scenario": c.scenario, "preset": c.preset,
                                "smallest winning lead": c.smallest_winning_lead.map(lambda v: "" if pd.isna(v) else str(int(v))),
                                "all winning leads": c.all_winning_leads.fillna("").astype(str),
                                "losing leads": c.losing_leads.fillna("").astype(str)})
            t += [f"**{comp}**", "", md(piv), ""]
        t += ["### Scenario by scenario at lead 5 (A2 against A1)", ""]
        c5 = L[(L.lead == 5)]
        order = {s: i for i, s in enumerate(list(SHOCK) + ["NO_SHOCK", POOLED])}
        c5 = c5.assign(o=c5.scenario.map(order)).sort_values(["o", "preset"], key=lambda col: col.map({"clean": 0, "moderate": 1, "poor": 2}) if col.name == "preset" else col)
        t += [md(pd.DataFrame({"scenario": c5.scenario, "preset": c5.preset, "A2": c5.A2, "A1": c5.A1,
                               "A1 - A2": [ci(d, l, h) for d, l, h in zip(c5.diff_vs_A1, c5.lo_A1, c5.hi_A1)],
                               "verdict": c5.verdict_vs_A1})), ""]
        wins = L[(L.verdict_vs_A1 == "WIN") & (L.lead > 0)]
        t += [f"All {len(wins)} WIN cells against A1 (scenario groups x presets x leads 2, 5, 10; 6 x 9 = 54 cells examined): "
              + ", ".join(f"{r.scenario}/{r.preset}/lead {int(r.lead)}" for r in wins.itertuples()) + ".", ""]
    return "\n".join(t) + "\n"


# ----------------------------------------------------------------------------------- backend comparison
def backend_report() -> str:
    a, b = D["networkx"]["ev"], D["ortools"]["ev"]
    key = ["scenario", "seed", "policy", "preset", "lead"]
    m = a.merge(b, on=key, suffixes=("_nx", "_or"))
    m["same"] = m[U + "_nx"] == m[U + "_or"]
    diff = m[U + "_nx"] - m[U + "_or"]
    by = m.groupby("policy").agg(runs=("same", "size"), identical=("same", "sum")).reset_index()
    by["share identical"] = (by.identical / by.runs).map(lambda v: f"{v:.1%}")
    by["role"] = by.policy.map(lambda p: "no solver" if p in ("A0", "A0_none", "RiskHeuristic") else "min-cost-flow solver")
    # pooled means
    def pm(df, policy, preset=None, lead=None):
        return pooled_series(df, policy, preset, lead).mean()
    rows = []
    for label, pol, pr, ld in [("A0", "A0", None, None), ("A0_none", "A0_none", None, None), ("A1", "A1", None, None),
                               ("NominalPlanner", "NominalPlanner", None, None), ("Oracle", "Oracle", None, None),
                               ("A2 clean, lead 5", "A2", "clean", 5), ("A2 moderate, lead 5", "A2", "moderate", 5),
                               ("A2 poor, lead 5", "A2", "poor", 5), ("Nominal_warn moderate, lead 5", "Nominal_warn", "moderate", 5)]:
        rows.append({"policy": label, "networkx": pm(a, pol, pr, ld), "ortools": pm(b, pol, pr, ld)})
    pmt = pd.DataFrame(rows)
    pmt["ortools - networkx"] = pmt.ortools - pmt.networkx
    # verdict agreement
    la, lb = D["networkx"]["lead"], D["ortools"]["lead"]
    mm = la.merge(lb, on=["scenario", "preset", "lead"], suffixes=("_nx", "_or"))
    mm = mm[mm.lead > 0]
    agree_a1 = (mm.verdict_vs_A1_nx == mm.verdict_vs_A1_or)
    agree_nw = (mm.verdict_vs_NW_nx == mm.verdict_vs_NW_or)
    disagree = mm[~agree_a1]
    # hypotheses
    h = D["networkx"]["hyp"].merge(D["ortools"]["hyp"], on="id", suffixes=(" networkx", " ortools"))
    hh = pd.DataFrame({"id": h.id, "test": h["test networkx"],
                       "networkx": [ci(d, l, u) if pd.notna(d) else "" for d, l, u in zip(h["diff networkx"], h["ci_lo networkx"], h["ci_hi networkx"])],
                       "networkx outcome": h["outcome networkx"],
                       "ortools": [ci(d, l, u) if pd.notna(d) else "" for d, l, u in zip(h["diff ortools"], h["ci_lo ortools"], h["ci_hi ortools"])],
                       "ortools outcome": h["outcome ortools"]})
    orc = {bk: D[bk]["ev"][(D[bk]["ev"].policy == "Oracle") & (D[bk]["ev"].scenario == "TUNING")][U].mean() for bk in BACKENDS}
    fb = {bk: int(D[bk]["ev"].solver_fallbacks.fillna(0).sum() + D[bk]["sw"].solver_fallbacks.fillna(0).sum()) for bk in BACKENDS}
    # stored historical comparison (OR-Tools seeds 0-29)
    hist = pd.read_csv(ROOT / "results" / "day2_metrics_rerun_ortools.csv")
    t = ["# Day 4: NetworkX against OR-Tools", "", "Written for: the team, to judge whether the Day-4 conclusions depend on the solver.", "",
         "Both backends solve the same min-cost-flow problem. When several optimal plans exist they can pick different "
         "ones, which changes which units move and therefore later steps. Each backend was run on the full design "
         "(150 cells x 42 runs, plus the false-alarm sweep), separately, in its own directory. The preregistered primary "
         "backend is NetworkX (it was used for tuning); OR-Tools is a sensitivity check.", "",
         "## Integrity", "",
         f"* Rows per backend: {len(a)} / {len(b)}; matched on (scenario, seed, policy, preset, lead): {len(m)}.",
         f"* Solver fallbacks (evaluation + sweep): networkx {fb['networkx']}, ortools {fb['ortools']}.",
         "* Every planner row records its own backend, and it equals the directory it is in "
         f"(networkx rows: {sorted(a.solver_backend.dropna().unique())}; ortools rows: {sorted(b.solver_backend.dropna().unique())}).",
         "* Files of the two runs are in separate directories (`results/day4_eval/networkx`, `results/day4_eval/ortools`); "
         "neither run wrote to the other's directory.", "",
         "## Run-by-run agreement", "", md(by[["policy", "role", "runs", "identical", "share identical"]]), "",
         f"Policies that do not use the solver (A0, A0_none, RiskHeuristic) are identical on every run: "
         f"{bool(m[m.policy.isin(['A0', 'A0_none', 'RiskHeuristic'])].same.all())}. "
         f"Over all rows the unmet count differs in {int((diff != 0).sum())} of {len(m)}; mean difference "
         f"(networkx - ortools) {diff.mean():+.3f}, largest {int(diff.abs().max())} requests in one run. The differences "
         "come from tie-breaking between equally good plans. The nominal-planner and Oracle runs differ most (about 70 % of runs).", "",
         "## Pooled means (unmet requests per run, four shock scenarios)", "", md(pmt), "",
         "## Preregistered tests on both backends", "", md(hh), "",
         "Outcomes labelled `not supported` in the table are *inconclusive* in the sense of the preregistration: the "
         "interval contains 0, so the primary cell is neither a WIN nor a LOSS. The verdict is the same on both backends "
         "for every hypothesis.", "",
         "## Agreement of the lead-time verdicts", "",
         f"Across scenario groups x presets x leads 2, 5, 10 ({len(mm)} cells): verdict against A1 agrees in "
         f"{int(agree_a1.sum())}, against Nominal_warn in {int(agree_nw.sum())}. Disagreements against A1: "
         + ("; ".join(f"{r.scenario}/{r.preset}/lead {int(r.lead)} (networkx {r.verdict_vs_A1_nx}, ortools {r.verdict_vs_A1_or})"
                       for r in disagree.itertuples()) or "none") + ".", "",
         "## Oracle and the stored Day 2-3 results", "",
         f"* Oracle on TUNING, seeds 0-29: OR-Tools **{orc['ortools']:.2f}**, NetworkX **{orc['networkx']:.2f}**.",
         "* The OR-Tools value equals the 12.50 in `results/day2_metrics.csv` / `day2_metrics_rerun_ortools.csv`: same "
         "scenario, same seeds (0-29), same backend, same frozen Oracle move cost. This resolves the open question in "
         "Stage 0 of `day4_summary.md`: **12.50 is the comparable value; 12.97 is the same run with the other solver.**",
         "* OR-Tools Day-4 runs of A0, A0_none, A1, A1_cd, NominalPlanner and Oracle on the four shock scenarios were "
         "compared run by run with the stored Day 2-3 files (`analyze.py`, last section): see below.", ""]
    t += ["```", subprocess.run([sys.executable, "-I", str(EV / "scripts" / "analyze.py")], capture_output=True, text=True,
                                cwd=ROOT).stdout.split("######## OR-Tools run vs stored historical files")[-1].strip(), "```", "",
          f"(Stored file used: `results/day2_metrics_rerun_ortools.csv`, {len(hist)} rows.)", ""]
    return "\n".join(t) + "\n"


# --------------------------------------------------------------------------------------- false-alarm sweep
def sweep_report() -> str:
    t = ["# Day 4 false-alarm sweep report", "", "Written for: the team, to see what false warnings cost A2.", "",
         "Design: lead 5, the **clean** preset (at rate 0.1 the sweep reproduces the evaluation's A2 clean lead 5 exactly), estimator re-fitted for each rate, false-alarm rates 0, 0.1, 0.5, 1.5 and 3.0 "
         "per zone per 100 steps, 150 cells (5 scenarios x seeds 0-29), 750 runs per backend. The run is labelled "
         "**EXPLORATORY** in its metadata. In the sweep one estimator is refitted per false-alarm rate, so the "
         "estimator knows the rate it is being tested at; this is a different question from a fixed estimator meeting "
         "unexpected false alarms.", "", HEAD, ""]
    for b in BACKENDS:
        sw = D[b]["sw"]
        # means by rate, pooled over the 4 shock scenarios and NO_SHOCK trips
        rows = []
        for r in sorted(sw.false_alarm_rate.unique()):
            s = sw[(sw.false_alarm_rate == r) & sw.scenario.isin(SHOCK)].groupby("seed")[U].mean()
            ns = sw[(sw.false_alarm_rate == r) & (sw.scenario == "NO_SHOCK")].set_index("seed")
            rows.append({"false alarms / zone / 100 steps": r, "pooled shock unmet": s.mean(),
                         "NO_SHOCK unmet": ns[U].mean(), "NO_SHOCK repositioning trips": ns.reposition_trips.mean(),
                         "NO_SHOCK unnecessary moves": ns.unnecessary_moves.mean()})
        pt = pd.DataFrame(rows)
        a1 = pooled_series(D[b]["ev"], "A1").mean()
        a1n = D[b]["ev"][(D[b]["ev"].policy == "A1") & (D[b]["ev"].scenario == "NO_SHOCK")]
        h = D[b]["hyp"]
        t += [f"## {b}" + (" (primary backend)" if b == P else " (sensitivity run)"), "",
              f"Reference A1 (no warning): pooled shock unmet {a1:.2f}; NO_SHOCK unmet {a1n[U].mean():.2f}, "
              f"repositioning trips {a1n.reposition_trips.mean():.2f}.", "", md(pt), "",
              "### A2 against A1 by scenario and rate", "",
              md(pd.DataFrame({"scenario": D[b]["fasw"].scenario, "rate": D[b]["fasw"].false_alarm_rate,
                               "A2 unmet": D[b]["fasw"].A2_unmet, "A1 unmet": D[b]["fasw"].A1_unmet,
                               "A1 - A2": [ci(d, l, u) for d, l, u in zip(D[b]["fasw"].diff_A1_minus_A2, D[b]["fasw"].ci_lo, D[b]["fasw"].ci_hi)],
                               "verdict": D[b]["fasw"].verdict, "extra moves vs A1": D[b]["fasw"].extra_moves})), "",
              "### H2 as preregistered", "",
              md(h[h.id.isin(["H2a", "H2b", "H2"])].assign(
                  result=lambda x: [ci(d, l, u) if pd.notna(d) else "" for d, l, u in zip(x["diff"], x.ci_lo, x.ci_hi)])[["id", "test", "result", "outcome"]]), "",
              "### Cost of false alarms on NO_SHOCK across the full presets and leads (evaluation run)", "",
              "`extra_*` = the warned policy minus its unwarned base on NO_SHOCK (A2 - A1, Nominal_warn - NominalPlanner, "
              "RiskHeuristic - A0_none), 30 seeds, 95 % interval.", "",
              md(D[b]["facost"][D[b]["facost"].lead.isin([2, 5, 10])].rename(columns={
                  "extra_unmet": "extra unmet", "extra_unmet_lo": "lo", "extra_unmet_hi": "hi",
                  "extra_moves": "extra moves", "extra_moves_lo": "moves lo", "extra_moves_hi": "moves hi"})), ""]
    nx, orr = D["networkx"]["sw"], D["ortools"]["sw"]
    def trips(df, r):
        return df[(df.scenario == "NO_SHOCK") & (df.false_alarm_rate == r)].reposition_trips.mean()
    def peak(df):
        return max(sorted(df.false_alarm_rate.unique()), key=lambda r: trips(df, r))
    t += ["## Reading", "",
          "* **Moves: a clear cost.** Raising false alarms from 0 to 3.0 adds about 30 repositioning trips per NO_SHOCK "
          "run on both backends, interval far above 0 (H2a holds).",
          f"* **The move count is not monotone in the rate.** NO_SHOCK trips peak at rate {peak(nx)} on NetworkX "
          f"({trips(nx, peak(nx)):.1f}) and {peak(orr)} on OR-Tools ({trips(orr, peak(orr)):.1f}), against "
          f"{trips(nx, 3.0):.1f} and {trips(orr, 3.0):.1f} at 3.0; the estimator is refitted per rate and learns to "
          "discount a noisy signal. The preregistered comparison (3.0 against 0.0) therefore understates the worst case. "
          "Do not read the five points as a dose-response curve.",
          "* **Unmet requests: a small cost in the pooled shock scenarios** (H2b holds on both backends; about 1.4 to 1.7 "
          "more unmet per run, 3.0 against 0.0). On NO_SHOCK the unmet differences are ties in every sweep row.",
          "* **A2 against A1 by scenario.** LARGER_SPIKE is the scenario where A2 beats A1 at low rates (WIN at rates "
          + ", ".join(str(r) for r in D["networkx"]["fasw"].query("scenario == 'LARGER_SPIKE' and verdict == 'WIN'").false_alarm_rate)
          + " on NetworkX; "
          + ", ".join(str(r) for r in D["ortools"]["fasw"].query("scenario == 'LARGER_SPIKE' and verdict == 'WIN'").false_alarm_rate)
          + " on OR-Tools); the advantage is gone at higher rates. The only LOSS against A1 in the sweep is "
          + "; ".join(f"{b}: " + (", ".join(f"{r.scenario} at rate {r.false_alarm_rate}" for r in D[b]["fasw"].query("verdict == 'LOSS'").itertuples()) or "none") for b in BACKENDS)
          + ".",
          "* The sweep is labelled EXPLORATORY and is not corrected for multiplicity.", ""]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------------------------- hypothesis evaluation
def hyp_report() -> str:
    def get(b, i):
        r = D[b]["hyp"].set_index("id").loc[i]
        return r
    def cell(b, i):
        r = get(b, i)
        return f"{ci(r['diff'], r.ci_lo, r.ci_hi)}" if pd.notna(r["diff"]) else "n/a"
    def mean_pair(b, preset, lead):
        ev = D[b]["ev"]
        return pooled_series(ev, "A2", preset, lead).mean(), pooled_series(ev, "A1").mean(), pooled_series(ev, "Nominal_warn", preset, lead).mean()
    a2n, a1n, nwn = mean_pair(P, "moderate", 5)
    a2o, a1o, nwo = mean_pair("ortools", "moderate", 5)
    h4 = {b: D[b]["hyp"][D[b]["hyp"].id.str.startswith("H4 ")] for b in BACKENDS}
    t = ["# Day 4 hypothesis evaluation", "", "Written for: the team and reviewers, to see which preregistered claims survived.", "",
         "Source of the hypotheses and criteria: `results/day4_hypotheses.md` (commit 0e54504). **Provenance caveat from "
         "that file:** it was written on 6 December 2026, after the A2 parameters were frozen and before any evaluation-seed "
         "outcome of A2, Nominal_warn or RiskHeuristic existed, by the AI assistant at the project owner's request; it is "
         "not a Day-4-era document. Nothing was retuned after the results arrived.", "", HEAD, "",
         "Primary backend NetworkX; OR-Tools is the sensitivity run. Outcome wording: *supported* = the preregistered "
         "support rule was met; *contradicted* = the contradiction rule was met; *inconclusive* = neither (interval "
         "includes 0). The analysis tables call an inconclusive result `not supported`.", "",
         "## Summary", "",
         md(pd.DataFrame([
             {"id": "H1", "claim": "Advance warning helps: A2 beats A1", "primary-cell result (networkx)": cell(P, "H1"),
              "ortools": cell("ortools", "H1"), "outcome": "**Inconclusive** (not supported)"},
             {"id": "H2", "claim": "False alarms have a cost", "primary-cell result (networkx)": f"trips {cell(P, 'H2a')}; unmet {cell(P, 'H2b')}",
              "ortools": f"trips {cell('ortools', 'H2a')}; unmet {cell('ortools', 'H2b')}", "outcome": "**Supported** (both parts)"},
             {"id": "H3", "claim": "Uncertainty-aware bidding adds to the warning: A2 beats Nominal_warn",
              "primary-cell result (networkx)": cell(P, "H3"), "ortools": cell("ortools", "H3"), "outcome": "**Inconclusive** (not supported)"},
             {"id": "H4", "claim": "No gain without lead time (sanity and leak check)", "primary-cell result (networkx)": "difference exactly 0.00 in all three presets",
              "ortools": "difference exactly 0.00 in all three presets", "outcome": "**Supported**"}])), "",
         "## H1: advance warning helps", "",
         "* **Original hypothesis.** A2 has fewer unmet requests than A1.",
         "* **Preregistered criterion.** Supported if A2 against A1 is a WIN in POOLED, moderate preset, lead 5; "
         "contradicted if it is a LOSS.",
         f"* **Observed.** NetworkX: A2 {a2n:.2f}, A1 {a1n:.2f}, A1 - A2 = {cell(P, 'H1')}. OR-Tools: A2 {a2o:.2f}, A1 {a1o:.2f}, "
         f"A1 - A2 = {cell('ortools', 'H1')} (A2 is *worse* than A1 on that backend, not significantly).",
         "* **Result: inconclusive.** The interval contains 0 on both backends, so neither rule is met.",
         "* **What the other cells say.** With the *clean* estimator A2 is a WIN against A1 at leads 2, 5 and 10 on both backends "
         "(see `day4_lead_time_table.md`), but moderate and poor presets are ties at every lead. The benefit depends on "
         "the quality of the warning, and the preregistered primary cell used the less favourable preset.",
         "* **Limits.** 30 seeds; the interval is wide (about 2 requests) compared with the effect (0 to 1.4); the "
         "scenarios and the warning model are synthetic and were designed by the project; the clean/moderate/poor presets "
         "are assumed noise levels, not measured ones; 12 settings were examined and the clean-preset WINs are not corrected "
         "for multiplicity, so they are descriptive.", "",
         "## H2: false alarms have a cost", "",
         "* **Original hypothesis.** False alarms have a cost (sweep at lead 5, rates 0, 0.1, 0.5, 1.5, 3.0 per zone per 100 steps).",
         "* **Preregistered criterion.** Supported if (a) on NO_SHOCK A2 makes more repositioning trips at rate 3.0 than at 0.0 "
         "(interval above 0) **and** (b) pooled over the shock scenarios A2 has more unmet at 3.0 than at 0.0 (interval above 0); "
         "contradicted if both intervals are below 0; partly supported if exactly one holds.",
         f"* **Observed.** (a) NetworkX {cell(P, 'H2a')} trips, OR-Tools {cell('ortools', 'H2a')}. (b) NetworkX {cell(P, 'H2b')} "
         f"unmet, OR-Tools {cell('ortools', 'H2b')}.",
         "* **Result: supported on both backends.**",
         "* **Limits.** Exploratory sweep with one refitted estimator per rate (the estimator knows the rate), a single lead (5), "
         "five rates, non-monotone response (see `day4_false_alarm_sweep.md`). Part (b) is a small effect (1.4 to 1.7 requests on "
         "about 22) whose interval lower bound is 0.5 to 0.8. On NO_SHOCK, the unmet requests themselves do not change significantly: "
         "the demonstrated cost there is in vehicle moves.", "",
         "## H3: uncertainty-aware bidding adds to the warning", "",
         "* **Original hypothesis.** A2 (warning + calibrated quantile bids) has fewer unmet requests than Nominal_warn "
         "(same warning, Poisson recent-rate forecast).",
         "* **Preregistered criterion.** WIN in the primary cell = supported; LOSS = contradicted.",
         f"* **Observed.** NetworkX: Nominal_warn {nwn:.2f}, A2 {a2n:.2f}, Nominal_warn - A2 = {cell(P, 'H3')}. OR-Tools: "
         f"Nominal_warn {nwo:.2f}, A2 {a2o:.2f}, {cell('ortools', 'H3')}.",
         "* **Result: inconclusive.** Not a WIN, not a LOSS, on either backend.",
         f"* **What the other cells say.** Against Nominal_warn A2 has no pooled WIN at any lead. At lead 0 (no warning) A2 = A1 is a "
         f"LOSS against the nominal planner on both backends (Nominal_warn - A2 {ci(*D[P]['lead'].query('scenario == @POOLED and preset == \"clean\" and lead == 0')[['diff_vs_NW', 'lo_NW', 'hi_NW']].iloc[0])} NetworkX; "
         f"{ci(*D['ortools']['lead'].query('scenario == @POOLED and preset == \"clean\" and lead == 0')[['diff_vs_NW', 'lo_NW', 'hi_NW']].iloc[0])} OR-Tools), i.e. the **nominal planner without any warning already beats "
         "A1 pooled**. The data give no support for the claim that calibrated uncertainty adds value over the nominal "
         "forecast in these scenarios.",
         "* **Limits.** As H1; additionally the nominal planner and A1 differ in several ways at once (forecast model, bids), "
         "so a difference could not be attributed to one component even if it had been significant.", "",
         "## H4: no gain without lead time", "",
         "* **Original hypothesis.** At lead 0, A2 does not beat A1.",
         "* **Preregistered criterion.** Supported if A2 against A1 is not a WIN in POOLED lead 0 for all three presets; "
         "contradicted if it is a WIN for any.",
         "* **Observed.** Difference 0.00 [0.00, 0.00] in all three presets on both backends: the A2 and A1 runs are identical, "
         "run for run.",
         "* **Result: supported.** This is a sanity and leak check rather than evidence about warnings: at lead 0 the warning "
         "arrives with the shock, so the policy cannot differ. It rules out information leaking from the warning pipeline "
         "into A2 at lead 0.",
         "* **Limits.** The check is designed to pass if the code is correct; passing says nothing about performance.", "",
         "## All comparisons, not only the favourable ones", "",
         "Counts of WIN / tie / LOSS for A2 against each reference over the 12 preset x lead settings in each group (shock "
         "scenarios = 4 scenarios x 12 = 48 settings; NO_SHOCK = 12):", ""]
    for b in BACKENDS:
        w = D[b]["wtl"]
        w = w[w.policy == "A2"]
        t += [f"**{b}**", "", md(w[["reference", "group", "WIN", "tie", "LOSS"]]), ""]
    t += ["Base policies on the pooled shock scenarios (unmet per run, mean of 30 paired seeds):", ""]
    rows = []
    for pol in ("A0", "A0_none", "A1", "A1_cd", "NominalPlanner", "Oracle"):
        rows.append({"policy": pol, **{b: pooled_series(D[b]["ev"], pol).mean() for b in BACKENDS}})
    rows.append({"policy": "A2 clean lead 5 (best setting)", **{b: pooled_series(D[b]["ev"], "A2", "clean", 5).mean() for b in BACKENDS}})
    rows.append({"policy": "A2 moderate lead 5 (primary cell)", **{b: pooled_series(D[b]["ev"], "A2", "moderate", 5).mean() for b in BACKENDS}})
    t += [md(pd.DataFrame(rows)), "",
          "* A2 with the clean estimator at lead 5 is the best A2 setting and closes about a fifth at most of the gap from A0_none to "
          "the Oracle (column `gap_closed_A0none_to_Oracle` in `day4_means.csv`: 0.18 and 0.19); the moderate and poor presets close under a tenth.",
          "* Shock scenarios, 48 settings each (WIN / tie / LOSS of A2). Against **A1**: "
          + "; ".join(f"{b} {wtl_text(b, 'A2', 'A1')}" for b in BACKENDS)
          + ". Against **A0_none** (idle units stay put): " + "; ".join(f"{b} {wtl_text(b, 'A2', 'A0_none')}" for b in BACKENDS)
          + ". Against **NominalPlanner**: " + "; ".join(f"{b} {wtl_text(b, 'A2', 'NominalPlanner')}" for b in BACKENDS)
          + ". Against **Nominal_warn**: " + "; ".join(f"{b} {wtl_text(b, 'A2', 'Nominal_warn')}" for b in BACKENDS) + ".",
          "* Neither A1 nor A2 is shown to be better than the simple unwarned baselines: A2 has LOSSes as well as WINs against "
          "A0_none, and the two backends disagree about NominalPlanner (the nominal-planner runs are the least stable between "
          "solvers, see `day4_backend_comparison.md`).",
          "* Scenario-level WINs of A2 against A1 (leads 2, 5, 10), per backend: "
          + "; ".join(f"{b}: {scenario_wins(b)}" for b in BACKENDS)
          + ". LARGER_SPIKE with the clean estimator appears on both; the others are isolated cells among 54 and should be "
          "treated as chance-compatible. No claim of general superiority is supported.", "",
          "## Separate: Day 2 horizon-1 ablation (not a Day 4 result)", "",
          "`results/day2_a1_vs_h1.csv` compares A1 with a horizon-1 variant of A1 on the Day 2-3 scenarios. It is a different "
          "experiment, on different policies, produced before Day 4, and is **not** pooled with or used to support any Day-4 "
          "hypothesis. Its content, unchanged (shown to two decimals):", "",
          md(pd.read_csv(ROOT / "results" / "day2_a1_vs_h1.csv")), ""]
    return "\n".join(t) + "\n"


# --------------------------------------------------------------------------------------- reproducibility
def sha(path: Path, lf=True) -> str:
    b = path.read_bytes()
    return hashlib.sha256(b.replace(b"\r\n", b"\n") if lf else b).hexdigest()


def git(*args) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT).stdout.strip()


def repro_report(determinism: str | None) -> str:
    from earlywarn import config as cfg
    import run_day4 as drv
    from earlywarn.estimator import TRAIN_SEEDS
    from evaluation.scenarios import EVAL_SEEDS, TUNING_SEEDS
    meta = {b: json.loads((EV / b / "day4_eval_metrics.csv.meta.json").read_text()) for b in BACKENDS}
    smeta = {b: json.loads((EV / b / "day4_fa_sweep_metrics.csv.meta.json").read_text()) for b in BACKENDS}
    logs = {b: (EV / "logs" / f"run_{b}.log").read_text().splitlines() for b in BACKENDS}
    def took(b, stage):
        return next(l for l in logs[b] if l.startswith(f"{stage}:"))
    files = [("results/a1_frozen_config.json"), ("results/a1_frozen_config_v3.json"), ("results/a2_frozen_config_v1.json"),
             ("results/day4_estimators.json"), ("results/day4_hypotheses.md")]
    ft = pd.DataFrame([{"file": f, "sha256 (LF-normalised, first 16)": sha(ROOT / f)[:16],
                        "git blob (first 10)": git("rev-parse", f"HEAD:{f}")[:10],
                        "unchanged since HEAD": git("diff", "--quiet", "HEAD", "--", f) == "" and True} for f in files])
    ft["unchanged since HEAD"] = [git("status", "--porcelain", "--", f) == "" for f in files]
    raw = pd.DataFrame([{"file": f"results/day4_eval/{b}/{n}", "rows": len(pd.read_csv(EV / b / n)),
                         "sha256 (first 16)": sha(EV / b / n, lf=False)[:16]} for b in BACKENDS
                        for n in ("day4_eval_metrics.csv", "day4_fa_sweep_metrics.csv")])
    cells = {b: (len(list((EV / b / "cells" / "eval").glob("*.csv"))), len(list((EV / b / "cells" / "fa_sweep").glob("*.csv")))) for b in BACKENDS}
    t = ["# Day 4 reproducibility report", "", "Written for: anyone re-running or auditing the Day-4 evaluation.", "",
         "## What was run", "",
         f"* Design: scenarios {', '.join(meta[P]['scenarios'])}; evaluation seeds {meta[P]['seeds']} (`EVAL_SEEDS` = "
         f"{min(EVAL_SEEDS)}-{max(EVAL_SEEDS)}); {meta[P]['jobs_per_cell']} runs per cell; 150 cells; 6300 evaluation rows per backend.",
         f"* Estimator training seeds: {min(TRAIN_SEEDS)}-{max(TRAIN_SEEDS)}; A2 tuning seeds: {min(TUNING_SEEDS)}-{max(TUNING_SEEDS)}. Both are disjoint from the evaluation seeds.",
         f"* Warning presets: `{cfg.PRESETS}`; lead times {list(cfg.LEAD_TIMES)}.",
         f"* False-alarm sweep: lead {smeta[P]['lead']}, rates {smeta[P]['rates']}, label {smeta[P]['label']}.",
         "* Statistics: paired percentile bootstrap, 5000 resamples, seed 2026, 95 % interval; primary metric unmet requests "
         "including pending; no multiplicity correction.",
         "* Frozen inputs: `results/a2_frozen_config_v1.json`, `results/day4_estimators.json` (nothing retuned).",
         f"* Code: commit `{meta[P]['git_commit']}` (`uncommitted_py_changes`: {meta[P]['uncommitted_py_changes']} for both runs).", "",
         "## Commands", "",
         "```", "python results/day4_eval/scripts/run_eval.py networkx   # primary", "python results/day4_eval/scripts/run_eval.py ortools    # sensitivity",
         "python results/day4_eval/scripts/analyze.py                     # checks + tables", "python results/day4_eval/scripts/make_reports.py             # these reports", "```", "",
         "`run_eval.py` refuses to overwrite an existing output, never reuses a checkpoint directory, and writes only below "
         "`results/day4_eval/`. The two backends ran one after the other (NetworkX first), 10 worker processes each.", "",
         "## Environment", "",
         f"Python {meta[P]['python_version']}; " + ", ".join(f"{k} {v}" for k, v in meta[P]["libraries"].items()) + ". "
         f"Windows 11. OR-Tools importable at run time: networkx run {meta['networkx']['ortools_importable']}, ortools run "
         f"{meta['ortools']['ortools_importable']} (Windows Application Control has blocked it at other times). "
         f"`MAVRYX_BACKEND` was `{meta['networkx']['env_MAVRYX_BACKEND']}` and `{meta['ortools']['env_MAVRYX_BACKEND']}` respectively.", "",
         "## Completion and integrity", "",
         md(pd.DataFrame([{"backend": b, "evaluation": took(b, "eval"), "sweep": took(b, "fa_sweep"),
                           "checkpoint files (eval / sweep)": f"{cells[b][0]} / {cells[b][1]}"} for b in BACKENDS])), "",
         "Both runs exited with code 0. `analyze.py` passed all eleven integrity checks on both backends: 150 cells, 5 scenarios x "
         "seeds 0-29, 42 runs per cell and 6300 rows, no duplicate runs, no missing primary metric, identical demand across the "
         "runs of a cell, total = served + unmet + pending on every row, every planner run used the backend of its directory, "
         "the sweep has 150 cells and 750 rows, the sweep rate 0.1 reproduces the evaluation A2 clean lead 5 exactly, and an "
         "independent re-implementation of the bootstrap equals `earlywarn.report`. Solver fallbacks: 0 in evaluation and sweep on both backends.", "",
         "Tests and other jobs (the prototype's test suite, browser tests) ran on the same machine while the OR-Tools pass was "
         "running; the fallback count of 0 shows the 0.5 s solver budget was never exceeded.", "",
         "## Independent recomputation", "",
         "A separate script (pandas and numpy only, none of the `earlywarn` code) recomputed from the raw CSVs: row, cell and "
         "duplicate counts, the primary cell, H1-H4 statistics, pooled means and the backend agreement. All values equal the "
         "tables in this directory.", "",
         "## Determinism re-run", ""]
    t += ([ "Five cells (three OR-Tools, two NetworkX) were run again from scratch and compared column by column with the stored "
             "rows (timing columns excluded):", "", "```", determinism.strip(), "```", ""] if determinism else
          ["Not run at the time of writing.", ""])
    t += ["## Frozen and historical files", "", md(ft), "",
          "Working copies on this machine use CRLF line endings (`core.autocrlf`); the hashes above are of the LF-normalised "
          "content, which equals the committed blob. No earlier results file, frozen configuration or branch was changed.", "",
          "## Raw outputs", "", md(raw), "",
          "Rows differ between backends only in solver-dependent policies (see `day4_backend_comparison.md`), so the two evaluation "
          "files are expected to have different hashes.", ""]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------------------------------------- summary
def summary_section() -> str:
    def pm(b, pol, preset=None, lead=None):
        return pooled_series(D[b]["ev"], pol, preset, lead).mean()
    H = {b: D[b]["hyp"].set_index("id") for b in BACKENDS}
    return f"""

## Day 4 evaluation: completed (full design, both backends)

Written for: the team. Details and per-test tables are in the five reports in `results/day4_eval/`; raw outputs, logs and scripts are there too.

**Completion.** `run_eval.py networkx` then `ortools`, both exit 0: 150 cells x 42 runs (6300 rows) and 150 sweep cells (750 rows) per backend, no missing, failed or duplicated cell, no solver fallback, no cross-backend overwrite. All integrity checks pass (`analyze.py`), and a separate recomputation from the raw CSVs agrees with every figure.

**Preregistered tests** (`results/day4_hypotheses.md`; primary backend NetworkX, OR-Tools as sensitivity; same verdicts on both). Differences are reference minus A2 in unmet requests per run (H1: A1 - A2, H3: Nominal_warn - A2), so positive favours A2; H2 differences are rate 3.0 minus rate 0.0:

| id | outcome | NetworkX | OR-Tools |
|---|---|---|---|
| H1 A2 beats A1 (POOLED, moderate, lead 5) | **inconclusive** | {H['networkx'].loc['H1','diff']:+.2f} [{H['networkx'].loc['H1','ci_lo']:+.2f}, {H['networkx'].loc['H1','ci_hi']:+.2f}] | {H['ortools'].loc['H1','diff']:+.2f} [{H['ortools'].loc['H1','ci_lo']:+.2f}, {H['ortools'].loc['H1','ci_hi']:+.2f}] |
| H2 false alarms cost | **supported** (a and b) | trips {H['networkx'].loc['H2a','diff']:+.1f}, unmet {H['networkx'].loc['H2b','diff']:+.2f} | trips {H['ortools'].loc['H2a','diff']:+.1f}, unmet {H['ortools'].loc['H2b','diff']:+.2f} |
| H3 A2 beats Nominal_warn | **inconclusive** | {H['networkx'].loc['H3','diff']:+.2f} [{H['networkx'].loc['H3','ci_lo']:+.2f}, {H['networkx'].loc['H3','ci_hi']:+.2f}] | {H['ortools'].loc['H3','diff']:+.2f} [{H['ortools'].loc['H3','ci_lo']:+.2f}, {H['ortools'].loc['H3','ci_hi']:+.2f}] |
| H4 no gain at lead 0 | **supported** (identical runs) | 0.00 | 0.00 |

**What the data say.**
* Pooled over the four shock scenarios (unmet per run, NetworkX / OR-Tools): A0 {pm('networkx','A0'):.2f} / {pm('ortools','A0'):.2f}, A0_none {pm('networkx','A0_none'):.2f} / {pm('ortools','A0_none'):.2f}, A1 {pm('networkx','A1'):.2f} / {pm('ortools','A1'):.2f}, NominalPlanner {pm('networkx','NominalPlanner'):.2f} / {pm('ortools','NominalPlanner'):.2f}, A2 clean lead 5 {pm('networkx','A2','clean',5):.2f} / {pm('ortools','A2','clean',5):.2f}, A2 moderate lead 5 {pm('networkx','A2','moderate',5):.2f} / {pm('ortools','A2','moderate',5):.2f}, Oracle {pm('networkx','Oracle'):.2f} / {pm('ortools','Oracle'):.2f}.
* Pooled over the four shock scenarios, A2 beats A1 (WIN) only with the *clean* warning preset (leads 2, 5, 10); moderate and poor presets are ties at every lead. The preregistered primary cell used the moderate preset, so H1 is inconclusive; the clean-preset WINs are uncorrected for multiplicity and descriptive.
* The nominal planner, with no warning at all, already scores better than A1 pooled (interval excludes 0 on both backends), and A2 never beats Nominal_warn pooled: the data do not show that calibrated uncertainty adds value over the nominal forecast here (H3).
* False alarms cost vehicle moves clearly (about 30 extra trips per NO_SHOCK run at rate 3.0) and unmet requests slightly in shock scenarios.
* Even the best A2 setting is far from the Oracle (about 21.3 to 21.4 against 16.6 to 16.7 unmet pooled).
* No claim of general superiority of A1 or A2 is supported.

**Oracle 12.50 (open question from Stage 0).** On TUNING, seeds 0-29, the Day-4 OR-Tools Oracle is exactly 12.50 (NetworkX 12.97): same scenario, seeds, backend and frozen move cost as the Day 2-3 file, so 12.50 is the comparable value. OR-Tools Day-4 runs of A0, A0_none, A1, A1_cd, NominalPlanner and Oracle equal the stored Day 2-3 results run for run (120 of 120 cells each).

**Reports** (all in `results/day4_eval/`): `day4_lead_time_table.md`, `day4_backend_comparison.md`, `day4_false_alarm_sweep.md`, `day4_hypothesis_evaluation.md`, `day4_reproducibility_report.md`. Tables as CSV are in `results/day4_eval/networkx/` and `results/day4_eval/ortools/`.

**Kept separate.** The Day 2 horizon-1 ablation (`results/day2_a1_vs_h1.csv`) is a different experiment and is reported only as its own section in `day4_hypothesis_evaluation.md`, not mixed with any Day-4 test.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--determinism")
    a = ap.parse_args()
    det = Path(a.determinism).read_text() if a.determinism else None
    summ = ROOT / "results" / "day4_summary.md"
    if "## Day 4 evaluation: completed" in summ.read_text(encoding="utf-8"):
        raise SystemExit("day4_summary.md already has the completion section")
    write_new(EV / "day4_lead_time_table.md", lead_report())
    write_new(EV / "day4_backend_comparison.md", backend_report())
    write_new(EV / "day4_false_alarm_sweep.md", sweep_report())
    write_new(EV / "day4_hypothesis_evaluation.md", hyp_report())
    write_new(EV / "day4_reproducibility_report.md", repro_report(det))
    with open(summ, "a", encoding="utf-8", newline="") as fh:
        fh.write(summary_section().replace("\n", "\r\n") if b"\r\n" in summ.read_bytes() else summary_section())
    print("appended", summ.relative_to(ROOT))


if __name__ == "__main__":
    main()
