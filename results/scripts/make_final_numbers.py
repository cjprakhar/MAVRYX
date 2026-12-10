"""Build results/final_numbers.json from stored files only (Step 6, updated in Step 7, 8 Dec 2026).

Run from the project root:  python results/scripts/bootstrap_sensitivity.py   (first: writes its CSV)
                            python results/scripts/make_final_numbers.py
                            python results/scripts/make_final_tables.py      (renders results/final_tables.md)
Reads (never writes) the stored result files; writes only results/final_numbers.json.  The one computed statistic
that is not stored elsewhere (A1_cd vs A1 paired interval) uses the project's own
evaluation.metrics.paired_bootstrap_ci with the Day 3 settings (5000 resamples, rng seed 99) and is labelled so.
The prototype latency and parity figures are read from prototype/logs/, which is not committed.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from evaluation.metrics import paired_bootstrap_ci  # noqa: E402

R = ROOT / "results"
SCEN7 = ["TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "COLLAPSE", "GRADUAL_DRIFT", "SHOCK_PLUS_DRIFT",
         "LONG_HORIZON_REPEATED"]
SHOCK4 = ["TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "SHOCK_PLUS_DRIFT"]


def r(x, n=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def sha_lf(rel):
    return hashlib.sha256((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def verdict(lo, hi):
    return "WIN" if lo > 0 else "LOSS" if hi < 0 else "tie"


used: set[str] = set()


def read(rel):
    used.add(rel)
    return pd.read_csv(ROOT / rel)


out: dict = {"_meta": {
    "built": time.strftime("%Y-%m-%d %H:%M:%S"), "git_head": git("rev-parse", "HEAD"),
    "generator": "results/scripts/make_final_numbers.py (tables: results/scripts/make_final_tables.py)",
    "version": "Step 7 (8 Dec 2026); first version Step 6 (8 Dec 2026), see 'changes_since_step6'",
    "tree_clean": git("status", "--porcelain") == "",
    "rule": "Every value is read from the stored file named in its 'source' (or computed directly from it, as "
            "stated). Unmet = unmet requests including pending at the end of a run, mean over 30 paired seeds "
            "unless stated. Sign: diff = reference - A1, so POSITIVE means A1 had FEWER unmet requests. "
            "WIN/tie/LOSS = 95% paired percentile bootstrap interval entirely above 0 / containing 0 / below 0.",
    "do_not_mix": "OR-Tools and NetworkX numbers are kept in separate fields; test counts are per suite."}}

# ---------------------------------------------------------------- 1. seven-scenario comparison (OR-Tools)
tbl = read("results/day3_7scen_table.csv")
per = read("results/day3_combined_7scen.csv")
succ = read("results/day2_success.csv").set_index("scenario")
rows = []
for s in SCEN7:
    t = tbl[(tbl.scenario == s)].set_index("policy")
    a1 = t.loc["A1"]
    piv = per[per.scenario == s].pivot(index="seed", columns="policy", values="unmet_including_pending")
    row = {"scenario": s, "tuning_scenario": s == "TUNING", "A1_unmet": r(a1.unmet),
           "A1_reposition_trips": r(a1.repo_trips), "vs": {}}
    for ref in ("A0", "A0_none", "NominalPlanner"):
        d, lo, hi = a1[f"vs_{ref}"], a1[f"vs_{ref}_lo"], a1[f"vs_{ref}_hi"]
        dd = (piv[ref] - piv["A1"])
        row["vs"][ref] = {"ref_unmet": r(t.loc[ref].unmet), "diff": r(d), "ci_lo": r(lo), "ci_hi": r(hi),
                          "verdict": verdict(lo, hi),
                          "per_seed": {"A1_fewer": int((dd > 0).sum()), "equal": int((dd == 0).sum()),
                                       "A1_more": int((dd < 0).sum())}}
    c = succ.loc[s]
    row["criterion"] = {"C1_unmet_ci_excludes_0": bool(c.C1_unmet_ci_excludes_0),
                        "C1_diff": r(c.diff_A0_minus_A1), "C1_ci_lo": r(c.ci_lo), "C1_ci_hi": r(c.ci_hi),
                        "C2_recovers_faster": bool(c.C2_recovers_faster), "met": bool(c.PASS)}
    rows.append(row)
bs = read("results/bootstrap_sensitivity.csv")
for row in rows:
    for ref in ("A0", "A0_none", "NominalPlanner"):
        g = bs[(bs.scenario == row["scenario"]) & (bs.reference == ref)]
        vs = sorted(g.verdict.unique())
        near = bool(min(g.lo.abs().min(), g.hi.abs().min()) < 0.05)
        row["vs"][ref]["bootstrap_sensitivity"] = {
            "lo_range": [r(g.lo.min(), 3), r(g.lo.max(), 3)], "hi_range": [r(g.hi.min(), 3), r(g.hi.max(), 3)],
            "verdicts_over_10_seeds": vs, "verdict_stable": len(vs) == 1,
            "borderline": bool(len(vs) > 1 or near)}
        row["vs"][ref]["borderline"] = row["vs"][ref]["bootstrap_sensitivity"]["borderline"]
counts = {ref: {v: sum(1 for x in rows if x["vs"][ref]["verdict"] == v) for v in ("WIN", "tie", "LOSS")}
          for ref in ("A0", "A0_none", "NominalPlanner")}
for ref in counts:
    counts[ref]["borderline_cells"] = [f'{x["scenario"]} ({x["vs"][ref]["verdict"]})' for x in rows
                                       if x["vs"][ref]["borderline"]]
out["seven_scenario_comparison"] = {
    "source": "results/day3_7scen_table.csv (means, paired 95% bootstrap CI, 5000 resamples, rng 99, "
              "evaluation/day3_report.py); per-seed counts from results/day3_combined_7scen.csv; criterion from "
              "results/day2_success.csv (Day 2 bootstrap, evaluation/day2_report.py)",
    "backend": "OR-Tools 9.15.6755", "seeds": "evaluation 0-29", "frozen_config": "results/a1_frozen_config.json",
    "rows": rows, "verdict_counts_over_7": counts,
    "criterion_met": {"count": sum(x["criterion"]["met"] for x in rows), "of": 7,
                      "scenarios": [x["scenario"] for x in rows if x["criterion"]["met"]],
                      "rule": "C1: Day-2 paired CI of (A0 - A1) unmet excludes 0 AND C2: faster adaptation after the "
                              "first shock (evaluation/day2_report.py)"},
    "note": "The criterion's C1 uses the Day 2 bootstrap (day2_success.csv): COLLAPSE has ci_lo 0.00 there, while "
            "the Day 3 table gives 0.03 (WIN). Both are random draws of the same interval (5,000 resamples, one "
            "shared generator). Under 10 fixed bootstrap seeds x 20,000 resamples COLLAPSE vs A0 is a WIN every "
            "time (lower bound 0.033-0.067), but only just (0.024 of bootstrap means <= 0). Quote '4 of 7, COLLAPSE "
            "borderline'. The criterion (2 of 7) is unaffected: COLLAPSE fails C2.",
    "bootstrap_sensitivity": {"source": "results/bootstrap_sensitivity.csv / .md (results/scripts/"
                                        "bootstrap_sensitivity.py; paired_bootstrap_ci, 20,000 resamples, fresh "
                                        "generator per cell, bootstrap seeds 0-9)",
                              "borderline_rule": "verdict changes between the 10 seeds, or a bound within 0.05 of 0",
                              "verdict_changes_between_seeds": int(bs.groupby(["scenario", "reference"])
                                                                   .verdict.nunique().gt(1).sum()),
                              "criterion_met_under_every_seed": "2 of 7 (TUNING, SHOCK_PLUS_DRIFT)"},
}

# ---------------------------------------------------------------- 2. headroom to the Oracle
head = []
for s in SCEN7:
    t = tbl[tbl.scenario == s].set_index("policy")
    a0, o = t.loc["A0"].unmet, t.loc["Oracle"].unmet
    head.append({"scenario": s, "A0": r(a0), "A0_none": r(t.loc["A0_none"].unmet),
                 "NominalPlanner": r(t.loc["NominalPlanner"].unmet), "A1": r(t.loc["A1"].unmet), "Oracle": r(o),
                 "headroom_pct_of_A0": r(100 * (a0 - o) / a0, 1), "A1_minus_Oracle": r(t.loc["A1"].unmet - o),
                 "A1_gap_closed": r(t.loc["A1"].gap_closed, 2),
                 "A0_none_gap_closed": r(t.loc["A0_none"].gap_closed, 2)})
nx_means = read("results/day4_eval/networkx/day4_means.csv")
or_means = read("results/day4_eval/ortools/day4_means.csv")


def day4_mean(df, scen, pol, preset="-", lead=-1):
    q = df[(df.scenario == scen) & (df.policy == pol) & (df.preset == preset) & (df.lead == lead)]
    return r(q.unmet_including_pending.iloc[0]) if len(q) else None


out["oracle_headroom"] = {
    "ortools": {"source": "results/day3_7scen_table.csv", "backend": "OR-Tools 9.15.6755", "seeds": "0-29",
                "rows": head,
                "gap_closed_definition": "(A0 - policy) / (A0 - Oracle), from the means"},
    "networkx_day4": {"source": "results/day4_eval/networkx/day4_means.csv", "backend": "NetworkX 3.6.1",
                      "seeds": "0-29", "scenarios": "4 shock scenarios of the Day 4 design only",
                      "rows": [{"scenario": s, "A0": day4_mean(nx_means, s, "A0"), "A1": day4_mean(nx_means, s, "A1"),
                                "Oracle": day4_mean(nx_means, s, "Oracle")} for s in SHOCK4]},
    "ortools_day4_check": {"source": "results/day4_eval/ortools/day4_means.csv",
                           "rows": [{"scenario": s, "Oracle": day4_mean(or_means, s, "Oracle")} for s in SHOCK4],
                           "note": "equals the Day 3 OR-Tools Oracle; 120 of 120 cells identical run for run "
                                   "(results/day4_eval/day4_backend_comparison.md)"},
    "reconciliation": "results/oracle_reconciliation.md (the five TUNING Oracle values 12.50 / 12.97 / 12.67 / "
                      "14.97 / 15.17: source, solver, seeds, use)",
    "superseded": {"source": "results/headroom.csv", "note": "Day 2 Stage A check before the Oracle move cost was "
                   "frozen (move cost 0.03); no solver recorded; TUNING Oracle 12.67 could not be reproduced "
                   "(results/day4_summary.md stage 0). The whole file is superseded, not only TUNING (e.g. "
                   "LARGER_SPIKE 30.73 vs 31.63). Not to be quoted.",
                   "TUNING_Oracle": r(read("results/headroom.csv").set_index("scenario").loc["TUNING", "Oracle"])},
    "caveat": "The Oracle is a clairvoyant heuristic planner, not a guaranteed lower bound per seed.",
}

# ---------------------------------------------------------------- 3. Day 3
det = read("results/day3_detection.csv")
det = det[det.policy == "A1_cd"].set_index("scenario")
nos = read("results/day3_noshock_metrics.csv")
nos = nos[nos.policy == "A1_cd"]
rng = np.random.default_rng(99)
cd_rows = []
for s in SCEN7:
    piv = per[per.scenario == s].pivot(index="seed", columns="policy", values="unmet_including_pending")
    m, lo, hi = paired_bootstrap_ci((piv["A1"] - piv["A1_cd"]).values, 5000, 0.05, rng)
    t = tbl[tbl.scenario == s].set_index("policy")
    cd_rows.append({"scenario": s, "A1": r(piv["A1"].mean()), "A1_cd": r(piv["A1_cd"].mean()),
                    "A1_minus_A1_cd": r(m), "ci_lo": r(lo), "ci_hi": r(hi), "verdict_A1_cd": verdict(lo, hi),
                    "NominalPlanner": r(t.loc["NominalPlanner"].unmet), "Nominal_cd": r(t.loc["Nominal_cd"].unmet),
                    "NominalPlanner_minus_Nominal_cd": r(t.loc["Nominal_cd"].vs_NominalPlanner),
                    "nom_ci_lo": r(t.loc["Nominal_cd"].vs_NominalPlanner_lo),
                    "nom_ci_hi": r(t.loc["Nominal_cd"].vs_NominalPlanner_hi),
                    "verdict_Nominal_cd": verdict(t.loc["Nominal_cd"].vs_NominalPlanner_lo,
                                                  t.loc["Nominal_cd"].vs_NominalPlanner_hi)})
diag = read("results/diag_current_rate_tuningseeds.csv")
dm = diag.groupby("policy").unmet_including_pending.mean()
dseeds = sorted(diag.seed.unique())
out["day3"] = {
    "backend": "OR-Tools 9.15.6755", "seeds": "evaluation 0-29", "detector_config": "results/a1_frozen_config_v3.json",
    "detection": {"source": "results/day3_detection.csv (identical for A1_cd and Nominal_cd)", "rows": [
        {"scenario": s, "false_alarms_per_100_steps_all_zones": r(det.loc[s].false_alarms_per_100_steps_all_zones),
         "detections_per_run": r(det.loc[s].detections_per_episode),
         "spike_detected_frac": r(det.loc[s].SPIKE_detected_frac), "spike_delay_mean": r(det.loc[s].SPIKE_delay_mean),
         "spike_delay_median": r(det.loc[s].SPIKE_delay_median),
         "ramp_detected_frac": r(det.loc[s].RAMP_detected_frac), "ramp_delay_mean": r(det.loc[s].RAMP_delay_mean)}
        for s in SCEN7],
        "collapse": "collapse branch disabled: 0% detected (COLLAPSE_detected_frac 0.0)"},
    "no_shock_false_alarms": {"source": "results/day3_noshock_metrics.csv (A1_cd rows)", "runs": int(len(nos)),
                              "per_100_steps_all_zones": r(100 * nos.cd_n_detections.mean() / 200),
                              "per_run": r(nos.cd_n_detections.mean()),
                              "runs_with_at_least_one": int((nos.cd_n_detections > 0).sum())},
    "effect_on_unmet": {"rows": cd_rows,
                        "source_A1_cd_vs_A1": "computed in Step 6 from results/day3_combined_7scen.csv with "
                                              "evaluation.metrics.paired_bootstrap_ci (5000 resamples, rng seed 99); "
                                              "this interval is NOT in a stored file",
                        "source_Nominal_cd": "results/day3_7scen_table.csv (row Nominal_cd, vs_NominalPlanner)",
                        "sign": "positive = the change-detection variant had fewer unmet requests"},
    "diagnostic_current_rate": {
        "source": "results/diag_current_rate_tuningseeds.csv", "scenario": "TUNING",
        "seeds": f"tuning seeds {dseeds[0]}-{dseeds[-1]} ({len(dseeds)} seeds), NOT the evaluation seeds",
        "backend": "OR-Tools 9.15.6755 (per day4_summary.md stage 0)",
        "means": {k: r(v) for k, v in dm.items()},
        "current_rate_oracle_variants": "CROracle(mc=...) = a planner told the TRUE CURRENT rate (no foresight), "
                                        "run at four move costs; the full Oracle uses move cost 0.1",
        "share_of_A0none_to_Oracle_gap_recovered": {p: r((dm["A0_none"] - dm[p]) / (dm["A0_none"] - dm["Oracle"]), 3)
                                                     for p in dm.index if p.startswith("CROracle")},
        "selection_note": "Day 3's 19.90 is the lowest of the four move-cost variants (mc 0.05 and 0.25). At the "
                          "Oracle's own move cost (0.1) the value is 20.00, i.e. about 8.5% of the gap, not 10%.",
        "wording": "On tuning seeds 1000-1029 (TUNING, OR-Tools), a planner told the true current rate (no "
                   "foresight) recovers about 8.5% of the A0_none-to-Oracle gap at the Oracle's own move cost 0.1 "
                   "(20.00 vs A0_none 20.47 vs full Oracle 14.97); 19.90 (about 10%) is the best of four move costs. "
                   "The remaining gap also includes the Oracle's knowledge of the realised Poisson noise, so it "
                   "must not be called shock anticipation without that caveat (results/day4_summary.md line 18; "
                   "results/errata.md E1)."},
    "tuning_oracle_reconciliation": [
        {"value": 12.50, "what": "Oracle, TUNING, evaluation seeds 0-29, OR-Tools, frozen move cost 0.1",
         "source": "results/day3_7scen_table.csv; Day 4 OR-Tools re-run equal", "use": "the comparable value"},
        {"value": day4_mean(nx_means, "TUNING", "Oracle"), "what": "same, NetworkX (Day 4 run)",
         "source": "results/day4_eval/networkx/day4_means.csv", "use": "NetworkX only; do not mix"},
        {"value": r(dm["Oracle"]), "what": "Oracle, TUNING, tuning seeds 1000-1029, OR-Tools",
         "source": "results/diag_current_rate_tuningseeds.csv", "use": "the Day 3 diagnostic only"},
        {"value": 15.167, "what": "Oracle, TUNING, tuning seeds 1000-1029, NetworkX",
         "source": "results/a2_frozen_config_v1.json tuning_seed_unmet", "use": "A2 tuning context only"},
        {"value": 12.67, "what": "Day 2 Stage A headroom check, move cost 0.03, solver not recorded",
         "source": "results/headroom.csv", "use": "superseded; not reproducible"}],
}

# ---------------------------------------------------------------- 4. horizon-1 ablation
h1 = read("results/day2_a1_vs_h1.csv")
a0n = read("results/day2_a1_vs_a0none.csv")
d2 = read("results/day2_metrics_rerun_ortools.csv")
hh = d2[d2.policy == "A1_horizon1"].set_index(["scenario", "seed"])
nn = d2[d2.policy == "A0_none"].set_index(["scenario", "seed"])
cols = ["unmet_including_pending", "units_moved", "reposition_trips", "requests_served"]
same = int((hh[cols] == nn.loc[hh.index, cols]).all(axis=1).sum())
out["horizon1_ablation"] = {
    "source": "results/day2_a1_vs_h1.csv (Day 2 bootstrap, evaluation/day2_report.py)", "backend": "OR-Tools",
    "seeds": "0-29", "sign": "diff = A1_horizon1 - A1 (negative = horizon-1 had fewer unmet)",
    "rows": [{"scenario": x.scenario, "A1": r(x.A1_unmet), "A1_horizon1": r(x.A1_horizon1_unmet),
              "diff": r(x["diff (A1_horizon1 - A1)"]), "ci_lo": r(x.ci_lo), "ci_hi": r(x.ci_hi),
              "verdict": "horizon-1 fewer" if x.ci_hi < 0 else "horizon-1 more" if x.ci_lo > 0 else "tie"}
             for _, x in h1.iterrows()],
    "multiple_comparisons": "uncorrected: one significant cell among 7 scenarios",
    "identity_check": {
        "computed_in_step6_from": "results/day2_metrics_rerun_ortools.csv",
        "A1_horizon1_runs_identical_to_A0_none": f"{same} of {len(hh)}",
        "A1_horizon1_reposition_trips_total": int(hh.reposition_trips.sum()),
        "same_numbers_as": "results/day2_a1_vs_a0none.csv (every value equal)",
        "identical_files_values": bool(np.allclose(h1.iloc[:, 1:].values.astype(float),
                                                   a0n.iloc[:, 1:].values.astype(float)))},
    "wording": "With a one-step horizon, frozen A1 never repositions (0 trips in 210 runs) and is run-for-run "
               "identical to A0_none. The '1.07 fewer unmet in LARGER_SPIKE' is therefore the same comparison as "
               "A1 vs A0_none; it shows A1's few repositioning trips did not help there. It is not evidence for "
               "or against look-ahead (multi-step vs myopic planning), which this ablation does not test "
               "(results/errata.md E3).",
}

# ---------------------------------------------------------------- 5. Day 4
hyp = {b: read(f"results/day4_eval/{b}/day4_hypotheses_results.csv") for b in ("networkx", "ortools")}
lead = {b: read(f"results/day4_eval/{b}/day4_lead_time_table.csv") for b in ("networkx", "ortools")}
wtl = {b: read(f"results/day4_eval/{b}/day4_win_tie_loss.csv") for b in ("networkx", "ortools")}
ev = {b: read(f"results/day4_eval/{b}/day4_eval_metrics.csv") for b in ("networkx", "ortools")}
day4 = {"design": "scenarios TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, SHOCK_PLUS_DRIFT, NO_SHOCK; seeds 0-29; "
                  "presets clean/moderate/poor; leads 0/2/5/10; 6300 runs per backend; primary backend NetworkX, "
                  "OR-Tools sensitivity; preregistration results/day4_hypotheses.md (commit 0e54504)",
        "source_reports": "results/day4_eval/*.md", "hypotheses": {}, "a2_by_preset_and_lead_pooled": {},
        "pooled_means": {}, "win_tie_loss": {}, "coverage": {}, "backend_agreement": {}}
for b in ("networkx", "ortools"):
    day4["hypotheses"][b] = [{"id": x.id, "test": x.test, "diff": r(x.diff), "ci_lo": r(x.ci_lo),
                              "ci_hi": r(x.ci_hi), "outcome_in_file": x.outcome} for x in hyp[b].itertuples()]
    L = lead[b][lead[b].scenario == "POOLED_4_SHOCK"]
    day4["a2_by_preset_and_lead_pooled"][b] = [
        {"preset": x.preset, "lead": int(x.lead), "A2": r(x.A2), "A1": r(x.A1), "A1_minus_A2": r(x.diff_vs_A1),
         "ci": [r(x.lo_A1), r(x.hi_A1)], "vs_A1": x.verdict_vs_A1, "Nominal_warn": r(x.Nominal_warn),
         "NW_minus_A2": r(x.diff_vs_NW), "ci_NW": [r(x.lo_NW), r(x.hi_NW)], "vs_Nominal_warn": x.verdict_vs_NW}
        for x in L.itertuples()]
    e = ev[b][ev[b].scenario.isin(SHOCK4)]
    pm = {}
    for pol, preset, ld in [("A0", "-", -1), ("A0_none", "-", -1), ("A1", "-", -1), ("A1_cd", "-", -1),
                            ("NominalPlanner", "-", -1), ("Oracle", "-", -1), ("A2", "clean", 5),
                            ("A2", "moderate", 5), ("A2", "poor", 5), ("Nominal_warn", "moderate", 5)]:
        q = e[(e.policy == pol) & (e.preset == preset) & (e.lead == ld)]
        key = pol if preset == "-" else f"{pol} {preset} lead {ld}"
        pm[key] = r(q.groupby("seed").unmet_including_pending.mean().mean())
    day4["pooled_means"][b] = pm
    day4["win_tie_loss"][b] = wtl[b].to_dict(orient="records")
    cov = ev[b][(ev[b].policy == "A1")].groupby("scenario").cov_calibrated.mean()
    day4["coverage"][b] = {k: r(v, 3) for k, v in cov.items()}
day4["coverage"]["what"] = ("mean per-run ACI interval coverage (cov_calibrated) of A1's 80% intervals, target 0.80, "
                            "from day4_eval_metrics.csv; this is forecast calibration, not an allocation outcome")
keys = ["scenario", "policy", "preset", "lead", "seed"]
m = ev["networkx"][keys + ["unmet_including_pending"]].merge(ev["ortools"][keys + ["unmet_including_pending"]],
                                                              on=keys, suffixes=("_nx", "_or"))
ag = m.assign(same=m.unmet_including_pending_nx == m.unmet_including_pending_or).groupby("policy").same.agg(["size", "sum"])
day4["backend_agreement"] = {
    "computed_in_step6_from": "the two day4_eval_metrics.csv files (unmet incl. pending equal, run by run)",
    "rows_matched": int(len(m)),
    "by_policy": {p: {"runs": int(x["size"]), "identical_unmet": int(x["sum"])} for p, x in ag.iterrows()},
    "verdicts_same_on_both_backends": True,
    "note": "equal to the counts in results/day4_eval/day4_backend_comparison.md for every policy"}
fa = {b: hyp[b].set_index("id") for b in hyp}
day4["false_alarm_cost"] = {b: {"H2a_extra_trips_NO_SHOCK_rate3_vs_0": [r(fa[b].loc["H2a"]["diff"]), r(fa[b].loc["H2a"].ci_lo), r(fa[b].loc["H2a"].ci_hi)],
                                "H2b_extra_unmet_pooled_shock_rate3_vs_0": [r(fa[b].loc["H2b"]["diff"]), r(fa[b].loc["H2b"].ci_lo), r(fa[b].loc["H2b"].ci_hi)]}
                            for b in fa}
day4["verdicts"] = {"H1": "inconclusive (not supported) on both backends", "H2": "supported on both backends",
                    "H3": "inconclusive (not supported) on both backends",
                    "H4": "supported (sanity/leak check: lead-0 runs identical)"}
cal = read("results/day4_calibration_summary.csv")
k6 = cal[(cal.k == 6)]
day4["estimator_brier_skill_k6"] = {
    "source": "results/day4_calibration_summary.csv (tuning-side data, not the evaluation)",
    "max_by_preset_and_data": {f"{p} / {dd}": r(g.brier_skill.max(), 3) for (p, dd), g in k6.groupby(["preset", "data"])}}
out["day4"] = day4

# ---------------------------------------------------------------- 6. prototype facts


def bench(path):
    rows = {}
    for line in (ROOT / path).read_text(encoding="utf-8").splitlines():
        mm = re.match(r"\| ((?:\d policies)(?: \+ Oracle)?): HTTP step request, 120 steps \| \d+ \| [\d.]+ \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|", line)
        if mm:
            rows[mm.group(1)] = {"median_ms": float(mm.group(2)), "p95_ms": float(mm.group(3)), "max_ms": float(mm.group(4))}
    return rows


def bench_refit(path):
    rows = {}
    for line in (ROOT / path).read_text(encoding="utf-8").splitlines():
        mm = re.match(r"\| ((?:\d policies)(?: \+ Oracle)?): tick, steps with a forecaster refit \| (\d+) \| [\d.]+ \| "
                      r"([\d.]+) \| ([\d.]+) \| ([\d.]+) \|", line)
        if mm:
            rows[mm.group(1)] = {"n": int(mm.group(2)), "median_ms": float(mm.group(3)), "p95_ms": float(mm.group(4)),
                                 "max_ms": float(mm.group(5))}
    return rows


# Step 7 test runs (filled in from the runs recorded in results/prototype_phase7_report.md)
STEP7_COUNTS = [
    {"count": "250 passed", "suite": "pre-existing (non-prototype) tests", "date": "8 Dec 2026 (Step 6)",
     "commit": "0e54504 + uncommitted", "source": "results/prototype_phase6_report.md"},
    {"count": "203 passed, 5 skipped", "suite": "prototype tests only (soak gated)", "date": "8 Dec 2026 (Step 6)",
     "commit": "0e54504 + uncommitted", "source": "results/prototype_phase6_report.md"},
    {"count": "250 passed", "suite": "pre-existing (non-prototype) tests", "date": "8 Dec 2026 (Step 7)",
     "commit": "0e54504 + uncommitted", "source": "results/prototype_phase7_report.md"},
    {"count": "203 passed, 5 skipped", "suite": "prototype tests only (soak gated)", "date": "8 Dec 2026 (Step 7)",
     "commit": "0e54504 + uncommitted", "source": "results/prototype_phase7_report.md"},
]

pp = json.loads(sorted((ROOT / "prototype/logs").glob("parity_ortools_*.json"))[-1].read_text(encoding="utf-8"))
pn = json.loads(sorted((ROOT / "prototype/logs").glob("parity_networkx_*.json"))[-1].read_text(encoding="utf-8"))
out["prototype"] = {
    "latency_http_step": {
        "what": "time for one /api/step request (one simulation step for every policy in the run, plus the state "
                "JSON), TUNING seed 0, 120 steps, laptop on mains power",
        "ortools": {"source": "prototype/logs/benchmark_ortools_20261208.md (python -m prototype.benchmark "
                              "--backends ortools --reference both, run 8 Dec 2026 in Step 6)",
                    "rows": bench("prototype/logs/benchmark_ortools_20261208.md")},
        "networkx": {"source": "prototype/logs/benchmark_networkx_20261208.md (Step 5, 8 Dec 2026; overlapped a "
                               "parity run)", "rows": bench("prototype/logs/benchmark_networkx_20261208.md")},
        "page_tick_floor_ms": {"2 policies": 200, "3-5 policies": 300, "NetworkX": 350},
        "note": "prototype/logs/ is not committed (ignored); the figures are also in results/final_tables.md"},
    "latency_tick_refit_steps": {
        "what": "engine tick (one step for every policy, no HTTP) on the 9 steps of TUNING seed 0 where a "
                "forecaster refits; median / p95 / max over those 9 steps",
        "ortools": {"source": "prototype/logs/benchmark_ortools_20261208.md (Step 6)",
                    "rows": bench_refit("prototype/logs/benchmark_ortools_20261208.md")},
        "networkx": {"source": "prototype/logs/benchmark_networkx_20261208.md (Step 5)",
                     "rows": bench_refit("prototype/logs/benchmark_networkx_20261208.md")},
        "erratum": "results/prototype_phase5_report.md:204-207 'Tick on refit steps (median / max)' came from an "
                   "earlier, unsaved run and does not match the saved NetworkX log; use these rows "
                   "(results/errata.md E6)."},
    "parity": {"ortools": {"equal": pp["n_equal"], "of": pp["n"], "taken": pp["taken"]},
               "networkx": {"equal": pn["n_equal"], "of": pn["n"], "taken": pn["taken"]},
               "cells": "7 scenarios x (A0, A0_none, NominalPlanner, A1, A1_cd, Oracle), one seed each",
               "source": "python -m prototype.parity; results/prototype_final_state.md lists every cell"},
    "recordings_equal_stored": "4 of 4 evaluated recordings end on the stored values (results/prototype_phase5_report.md section C)",
    "soak": [{"when": "8 Dec 2026, Step 4", "what": "python -m prototype.soak --repeat 3", "result": "15 of 15 case runs passed",
              "source": "results/prototype_phase4_report.md"},
             {"when": "8 Dec 2026, Step 4", "what": "MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py", "result": "5 passed (557 s)",
              "source": "results/prototype_phase4_report.md"},
             {"when": "8 Dec 2026, Step 5", "what": "MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py",
              "result": "5 passed (694 s incl. 379 s Modern Standby)", "source": "results/prototype_phase5_report.md"}],
    "test_counts_by_suite": [
        {"count": "116 tests (1 skip-if-no-OR-Tools)", "suite": "whole suite, Day 2", "date": "29 Nov 2026", "commit": "not recorded",
         "source": "README.md line 379"},
        {"count": "148 passed, 1 skipped", "suite": "whole suite, Day 3 / before Day 4", "date": "29 Nov - 3 Dec 2026",
         "commit": "not recorded", "source": "README.md line 412; results/day4_summary.md line 24"},
        {"count": "180 passed / 202 passed", "suite": "master / day4b-review-replay before the merge", "date": "6 Dec 2026",
         "commit": "e61ded0 / eb47072 (+ uncommitted work)", "source": "results/unification_report.md"},
        {"count": "233 passed", "suite": "whole suite", "date": "6 Dec 2026", "commit": "35ba56b (tag integration-v1)",
         "source": "results/submission_verification.md"},
        {"count": "250 passed", "suite": "whole suite (no prototype tests existed in it)", "date": "6 Dec 2026", "commit": "e2e7987",
         "source": "results/unification_report.md"},
        {"count": "286 passed", "suite": "whole suite incl. 36 prototype tests", "date": "6 Dec 2026", "commit": "0e54504 + uncommitted prototype",
         "source": "results/prototype_phase1_inspection.md"},
        {"count": "162 passed", "suite": "prototype tests only (4 files)", "date": "8 Dec 2026", "commit": "0e54504 + uncommitted",
         "source": "results/prototype_phase3_report.md"},
        {"count": "184 passed, 5 skipped", "suite": "prototype tests only (soak gated)", "date": "8 Dec 2026", "commit": "0e54504 + uncommitted",
         "source": "results/prototype_phase4_report.md"},
        {"count": "250 passed", "suite": "pre-existing (non-prototype) tests", "date": "8 Dec 2026", "commit": "0e54504 + uncommitted",
         "source": "results/prototype_phase5_report.md"},
        {"count": "203 passed, 5 skipped", "suite": "prototype tests only (soak gated)", "date": "8 Dec 2026", "commit": "0e54504 + uncommitted",
         "source": "results/prototype_phase5_report.md"}] + STEP7_COUNTS,
    "test_counts_note": "Each count is as recorded in its source for that suite, date and commit. Different rows "
                        "are different suites: never add or compare them as one number.",
}
out["errata"] = {"file": "results/errata.md",
                 "items": ["E1 '~90% is anticipation' -> current-rate Oracle recovers ~8.5% at move cost 0.1",
                           "E2 Day 4 evaluation 'not run' -> run 6 Dec 2026 with the false-alarm sweep",
                           "E3 horizon-1 ablation does not test multi-step vs myopic planning",
                           "E4 Day 2 'A0_none ties A1 in 5 of 7' -> 6 of 7 (+1 loss)",
                           "E5 prototype README '0.4 units per run' -> 0.37 repositioning trips per run",
                           "E6 Step 5 report refit latency column -> saved log values"]}
out["changes_since_step6"] = [
    "seven_scenario_comparison: per-cell bootstrap_sensitivity (10 seeds x 20,000 resamples) and 'borderline' "
    "flags added; note on COLLAPSE rewritten (was: 'Quote 4 of 7 only with Day 3 table').",
    "oracle_headroom: pointer to results/oracle_reconciliation.md; headroom.csv marked superseded as a whole.",
    "day3.diagnostic_current_rate.wording: rewritten to state 8.5% at move cost 0.1 first (was: 'about 8-10%').",
    "horizon1_ablation.wording: adds that it is not evidence about look-ahead.",
    "prototype.latency_tick_refit_steps: new (refit-step tick latency from the saved logs).",
    "prototype.test_counts_by_suite: Step 6 and Step 7 runs added.",
    "errata, changes_since_step6: new sections.",
    "No value present in the Step 6 version was changed; generator moved from a scratch folder to results/scripts/.",
]
out["_meta"]["sources_read"] = sorted(used) + ["results/day4_summary.md", "results/a2_frozen_config_v1.json",
                                               "prototype/logs/benchmark_*_20261208.md", "prototype/logs/parity_*.json"]
out["_meta"]["source_sha256_lf"] = {f: sha_lf(f)[:16] for f in sorted(used)}
(R / "final_numbers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote results/final_numbers.json")
print(json.dumps({k: out["day3"]["diagnostic_current_rate"][k] for k in ("means", "seeds")}, indent=1))
print(json.dumps(out["prototype"]["latency_http_step"]["ortools"]["rows"], indent=1))
