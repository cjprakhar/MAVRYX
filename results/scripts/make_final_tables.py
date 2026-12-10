"""Render results/final_tables.md from results/final_numbers.json (no other input). Step 6, updated in Step 7."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
d = json.loads((ROOT / "results/final_numbers.json").read_text(encoding="utf-8"))
L = []
w = L.append


def f(x, sign=False):
    if x is None:
        return "–"
    s = f"{x:+.2f}" if sign else f"{x:.2f}"
    return s.replace("-", "−")


def ci(lo, hi):
    return f"[{f(lo, True)}, {f(hi, True)}]"


m = d["_meta"]
w("# MAVRYX final numbers (single source for the report, deck and one-pager)")
w("")
w(f"Generated {m['built']} from stored files only; machine-readable copy: `results/final_numbers.json` (same values, "
  "plus each source file's SHA-256). Git HEAD at generation: `" + m["git_head"][:7] + "` (working tree not clean; "
  "the result files read are unchanged).")
w("")
w("**Rules for quoting.** " + m["rule"] + " " + m["do_not_mix"])
w("")
w(f"Version: {m['version']}. Generator: `{m['generator']}`. Corrections to older documents: "
  f"`{d['errata']['file']}`. What changed since Step 6: section 7.")
w("")

S = d["seven_scenario_comparison"]
w("## 1. A1 against the three baselines, 7 scenarios")
w("")
w(f"Source: {S['source']}. Backend {S['backend']}, seeds {S['seeds']}, frozen A1 `{S['frozen_config']}`.")
w("Cell: mean of (reference − A1) unmet per run [95% CI], verdict, and per seed A1 fewer / equal / more. "
  "† = **borderline**: a bound lies within 0.05 of 0 under the bootstrap sensitivity runs (10 bootstrap seeds × "
  "20,000 resamples, `results/bootstrap_sensitivity.md`); the lower/upper-bound range over those runs is given in "
  "the line below the table. No verdict changed between the 10 seeds.")
w("")
w("| Scenario | A1 unmet | vs A0 | vs A0_none | vs NominalPlanner | Criterion met (C1 · C2) |")
w("|---|---|---|---|---|---|")
bl = []
for r in S["rows"]:
    cells = []
    for ref in ("A0", "A0_none", "NominalPlanner"):
        v = r["vs"][ref]; ps = v["per_seed"]; b = v["bootstrap_sensitivity"]
        mark = "†" if v["borderline"] else ""
        if mark:
            bl.append(f"{r['scenario']} vs {ref}: {v['verdict']} under all 10 seeds; lower bound "
                      f"{f(b['lo_range'][0], True)} to {f(b['lo_range'][1], True)}, upper bound "
                      f"{f(b['hi_range'][0], True)} to {f(b['hi_range'][1], True)}")
        cells.append(f"{f(v['diff'], True)} {ci(v['ci_lo'], v['ci_hi'])} **{v['verdict']}**{mark} "
                     f"({ps['A1_fewer']}/{ps['equal']}/{ps['A1_more']})")
    c = r["criterion"]
    name = r["scenario"] + (" (tuning scenario)" if r["tuning_scenario"] else "")
    w(f"| {name} | {f(r['A1_unmet'])} | " + " | ".join(cells) +
      f" | {'yes' if c['met'] else 'no'} ({'yes' if c['C1_unmet_ci_excludes_0'] else 'no'} · {'yes' if c['C2_recovers_faster'] else 'no'}) |")
cnt = S["verdict_counts_over_7"]
def _cnt(k):
    c = cnt[k]
    s = f"{c['WIN']} WIN / {c['tie']} tie / {c['LOSS']} LOSS"
    return s + (f" († {', '.join(c['borderline_cells'])})" if c["borderline_cells"] else "")


w("| **Over 7 scenarios** | | " + " | ".join(_cnt(k) for k in ("A0", "A0_none", "NominalPlanner")) +
  f" | **{S['criterion_met']['count']} of 7** ({', '.join(S['criterion_met']['scenarios'])}) |")
w("")
w("† Borderline cells: " + "; ".join(bl) + ".")
w("")
w(f"Criterion: {S['criterion_met']['rule']}. {S['note']}")
w("")
w("**Quotable:** A1 had significantly fewer unmet requests than A0 (return-home) in 4 of 7 scenarios (Day 3 table; "
  "COLLAPSE borderline, lower bound 0.00-0.07 depending on the bootstrap draw) and tied in 3; against A0_none and "
  "against NominalPlanner it tied in 6 and lost in 1 (LARGER_SPIKE, borderline, and COLLAPSE respectively). The "
  "pre-set success criterion was met in 2 of 7 (TUNING, SHOCK_PLUS_DRIFT) under every bootstrap seed.")
w("")

H = d["oracle_headroom"]
w("## 2. Headroom to the Oracle")
w("")
w(f"OR-Tools, seeds 0-29 (source `{H['ortools']['source']}`). Headroom = (A0 − Oracle) / A0; gap closed = "
  f"{H['ortools']['gap_closed_definition']}. {H['caveat']}")
w("")
w("| Scenario | A0 | A0_none | NominalPlanner | A1 | Oracle | headroom % of A0 | A1 − Oracle | gap closed: A1 | gap closed: A0_none |")
w("|---|---|---|---|---|---|---|---|---|---|")
for r in H["ortools"]["rows"]:
    w(f"| {r['scenario']} | {f(r['A0'])} | {f(r['A0_none'])} | {f(r['NominalPlanner'])} | {f(r['A1'])} | "
      f"{f(r['Oracle'])} | {r['headroom_pct_of_A0']:.1f} | {f(r['A1_minus_Oracle'])} | {f(r['A1_gap_closed'])} | "
      f"{f(r['A0_none_gap_closed'])} |")
w("")
N = H["networkx_day4"]
w(f"NetworkX, Day 4 run, {N['scenarios']} (source `{N['source']}`; do not mix with the OR-Tools table):")
w("")
w("| Scenario | A0 | A1 | Oracle |")
w("|---|---|---|---|")
for r in N["rows"]:
    w(f"| {r['scenario']} | {f(r['A0'])} | {f(r['A1'])} | {f(r['Oracle'])} |")
w("")
w(f"Day 4 OR-Tools Oracle on the same four scenarios: " + ", ".join(f"{r['scenario']} {f(r['Oracle'])}"
                                                                  for r in H["ortools_day4_check"]["rows"]) +
  f" ({H['ortools_day4_check']['note']}). Superseded: `{H['superseded']['source']}` (TUNING Oracle "
  f"{H['superseded']['TUNING_Oracle']}): {H['superseded']['note']}")
w("")
w(f"All five TUNING Oracle values, reconciled (source, solver, seeds, use): `{H['reconciliation'].split(' ')[0]}`.")
w("")

D = d["day3"]
w("## 3. Day 3: CUSUM change detection")
w("")
w(f"Backend {D['backend']}, seeds {D['seeds']}, detector `{D['detector_config']}`. Source: `{D['detection']['source']}`.")
w("")
w("| Scenario | false alarms / 100 steps (8 zones) | detections / run | spikes detected | spike delay mean (median) | ramps detected | ramp delay mean |")
w("|---|---|---|---|---|---|---|")
for r in D["detection"]["rows"]:
    sd = "–" if r["spike_detected_frac"] is None else f"{100 * r['spike_detected_frac']:.0f}%"
    rd = "–" if r["ramp_detected_frac"] is None else f"{100 * r['ramp_detected_frac']:.0f}%"
    sdl = "–" if r["spike_delay_mean"] is None else f"{f(r['spike_delay_mean'])} ({r['spike_delay_median']:.0f})"
    w(f"| {r['scenario']} | {f(r['false_alarms_per_100_steps_all_zones'])} | {f(r['detections_per_run'])} | {sd} | "
      f"{sdl} | {rd} | {f(r['ramp_delay_mean'])} |")
nos = D["no_shock_false_alarms"]
w("")
w(f"Collapses: {D['detection']['collapse']}. No-shock demand (`{nos['source']}`): {f(nos['per_100_steps_all_zones'])} "
  f"false alarms per 100 steps ({f(nos['per_run'])} per 200-step run); {nos['runs_with_at_least_one']} of {nos['runs']} "
  "runs have at least one.")
w("")
E = D["effect_on_unmet"]
w(f"Effect on unmet requests ({E['sign']}). A1_cd vs A1: {E['source_A1_cd_vs_A1']}. Nominal_cd vs NominalPlanner: "
  f"{E['source_Nominal_cd']}.")
w("")
w("| Scenario | A1 | A1_cd | A1 − A1_cd [95% CI] | NominalPlanner | Nominal_cd | NominalPlanner − Nominal_cd [95% CI] |")
w("|---|---|---|---|---|---|---|")
for r in E["rows"]:
    w(f"| {r['scenario']} | {f(r['A1'])} | {f(r['A1_cd'])} | {f(r['A1_minus_A1_cd'], True)} {ci(r['ci_lo'], r['ci_hi'])} "
      f"{r['verdict_A1_cd']} | {f(r['NominalPlanner'])} | {f(r['Nominal_cd'])} | "
      f"{f(r['NominalPlanner_minus_Nominal_cd'], True)} {ci(r['nom_ci_lo'], r['nom_ci_hi'])} {r['verdict_Nominal_cd']} |")
w("")
G = D["diagnostic_current_rate"]
w(f"### Day 3 diagnostic (perfect current-rate knowledge), {G['scenario']}, {G['seeds']}")
w("")
w(f"Source `{G['source']}`, {G['backend']}. Mean unmet per run:")
w("")
w("| " + " | ".join(G["means"]) + " |")
w("|" + "---|" * len(G["means"]))
w("| " + " | ".join(f(v) for v in G["means"].values()) + " |")
w("")
w(f"{G['current_rate_oracle_variants']}. Share of the A0_none → Oracle gap recovered: " +
  ", ".join(f"{k} {100 * v:.1f}%" for k, v in G["share_of_A0none_to_Oracle_gap_recovered"].items()) + ".")
w(f"{G['selection_note']} {G['wording']}")
w("")
w("**The quoted triple 19.90 / 20.47 / 14.97** = current-rate Oracle (best of four move costs) / A0_none / full "
  "Oracle, all on tuning seeds 1000-1029, OR-Tools. It is a diagnostic, not an evaluation result. Preferred: "
  "**20.00 / 20.47 / 14.97** (move cost 0.1, the Oracle's own), about 8.5% of the gap.")
w("")
w("### Which TUNING Oracle value to use")
w("")
w("| Value | What | Source | Use |")
w("|---|---|---|---|")
for r in D["tuning_oracle_reconciliation"]:
    w(f"| {r['value']:.2f} | {r['what']} | `{r['source']}` | {r['use']} |")
w("")

A = d["horizon1_ablation"]
w("## 4. Horizon-1 ablation (Day 2)")
w("")
w(f"Source `{A['source']}`, {A['backend']}, seeds {A['seeds']}. Sign: {A['sign']}. Multiple comparisons: "
  f"{A['multiple_comparisons']}.")
w("")
w("| Scenario | A1 | A1_horizon1 | diff [95% CI] | reading |")
w("|---|---|---|---|---|")
for r in A["rows"]:
    w(f"| {r['scenario']} | {f(r['A1'])} | {f(r['A1_horizon1'])} | {f(r['diff'], True)} {ci(r['ci_lo'], r['ci_hi'])} | {r['verdict']} |")
I = A["identity_check"]
w("")
w(f"**Identity check (run in Step 6 on `{I['computed_in_step6_from']}`):** A1_horizon1 is identical to A0_none in "
  f"{I['A1_horizon1_runs_identical_to_A0_none']} runs (unmet, units moved, repositioning trips, served) and made "
  f"{I['A1_horizon1_reposition_trips_total']} repositioning trips in total; `results/day2_a1_vs_h1.csv` has the same "
  f"numbers as `{I['same_numbers_as'].split(' ')[0]}`. {A['wording']}")
w("")

F = d["day4"]
w("## 5. Day 4: early warning (A2)")
w("")
w(f"Design: {F['design']}. Reports: `{F['source_reports']}`.")
w("")
w("### Preregistered hypotheses")
w("")
w("| id | test | NetworkX (primary) | OR-Tools (sensitivity) | verdict |")
w("|---|---|---|---|---|")
hx = {h["id"]: h for h in F["hypotheses"]["networkx"]}
ho = {h["id"]: h for h in F["hypotheses"]["ortools"]}
for k in hx:
    a, b = hx[k], ho[k]
    w(f"| {k} | {a['test']} | {f(a['diff'], True)} {ci(a['ci_lo'], a['ci_hi'])} ({a['outcome_in_file']}) | "
      f"{f(b['diff'], True)} {ci(b['ci_lo'], b['ci_hi'])} ({b['outcome_in_file']}) | "
      f"{F['verdicts'].get(k, F['verdicts'].get(k[:2], ''))} |")
w("")
w("`not supported` in the files means *inconclusive*: the interval contains 0. H1 and H3 differences are reference − A2 "
  "(positive favours A2); H2 differences are rate 3.0 − rate 0.0 false alarms per zone per 100 steps.")
w("")
w("### A2 by preset and lead, pooled over the four shock scenarios")
w("")
w("| preset | lead | NetworkX: A2 · A1 − A2 [CI] · vs A1 · vs Nominal_warn | OR-Tools: A2 · A1 − A2 [CI] · vs A1 · vs Nominal_warn |")
w("|---|---|---|---|")
for x, y in zip(F["a2_by_preset_and_lead_pooled"]["networkx"], F["a2_by_preset_and_lead_pooled"]["ortools"]):
    w(f"| {x['preset']} | {x['lead']} | {f(x['A2'])} · {f(x['A1_minus_A2'], True)} {ci(*x['ci'])} · {x['vs_A1']} · "
      f"{x['vs_Nominal_warn']} | {f(y['A2'])} · {f(y['A1_minus_A2'], True)} {ci(*y['ci'])} · {y['vs_A1']} · {y['vs_Nominal_warn']} |")
w("")
w("No multiple-comparison correction; only POOLED moderate lead 5 was preregistered. The clean-preset WINs against A1 "
  "are descriptive.")
w("")
w("### Pooled means, four shock scenarios (unmet per run)")
w("")
w("| policy | NetworkX | OR-Tools |")
w("|---|---|---|")
for k in F["pooled_means"]["networkx"]:
    w(f"| {k} | {f(F['pooled_means']['networkx'][k])} | {f(F['pooled_means']['ortools'][k])} |")
w("")
fa = F["false_alarm_cost"]
w("### False-alarm cost (H2)")
w("")
for b, lab in (("networkx", "NetworkX"), ("ortools", "OR-Tools")):
    a, c = fa[b]["H2a_extra_trips_NO_SHOCK_rate3_vs_0"], fa[b]["H2b_extra_unmet_pooled_shock_rate3_vs_0"]
    w(f"- {lab}: extra repositioning trips on NO_SHOCK {f(a[0], True)} {ci(a[1], a[2])}; extra unmet in the shock "
      f"scenarios {f(c[0], True)} {ci(c[1], c[2])} (rate 3.0 vs 0.0, lead 5).")
w("")
w("### Win / tie / loss over the 12 preset × lead settings (per-scenario cells)")
w("")
w("Source `results/day4_eval/{networkx,ortools}/day4_win_tie_loss.csv`. NO_SHOCK = 12 cells (1 scenario × 12 settings); "
  "shock scenarios = 48 cells (4 scenarios × 12 settings). WIN = the policy had significantly fewer unmet than the reference. "
  "Uncorrected for multiple comparisons; descriptive only.")
w("")
w("| policy | reference | group | NetworkX W/t/L | OR-Tools W/t/L |")
w("|---|---|---|---|---|")
wo = {(x["policy"], x["reference"], x["group"]): x for x in F["win_tie_loss"]["ortools"]}
assert len(wo) == len(F["win_tie_loss"]["ortools"]), "duplicate win/tie/loss keys"
for x in F["win_tie_loss"]["networkx"]:
    y = wo[(x["policy"], x["reference"], x["group"])]
    w(f"| {x['policy']} | {x['reference']} | {x['group']} | {x['WIN']}/{x['tie']}/{x['LOSS']} | {y['WIN']}/{y['tie']}/{y['LOSS']} |")
w("")
cv = F["coverage"]
w(f"### Coverage\n\n{cv['what']}: " + "; ".join(f"{s} {cv['networkx'][s]:.3f} (NetworkX) / {cv['ortools'][s]:.3f} (OR-Tools)"
                                                for s in cv["networkx"]) + ".")
w("")
bs = F["estimator_brier_skill_k6"]
w(f"Warning-estimator Brier skill at k = 6, maximum over leads ({bs['source']}): " +
  "; ".join(f"{k} {v:.3f}" for k, v in bs["max_by_preset_and_data"].items()) + ".")
w("")
BA = F["backend_agreement"]
w(f"### Backend agreement\n\nRuns with identical unmet on both backends ({BA['computed_in_step6_from']}; {BA['note']}): " +
  "; ".join(f"{p} {v['identical_unmet']}/{v['runs']}" for p, v in BA["by_policy"].items()) +
  ". Every preregistered verdict is the same on both backends.")
w("")

P = d["prototype"]
w("## 6. Prototype facts (8 December 2026)")
w("")
lat = P["latency_http_step"]
w(f"**Latency**: {lat['what']}. Page tick floors: " + ", ".join(f"{k} {v} ms" for k, v in lat["page_tick_floor_ms"].items()) + ".")
w("")
w("| setup | OR-Tools median / p95 / max (ms) | NetworkX median / p95 / max (ms) |")
w("|---|---|---|")
for k, v in lat["ortools"]["rows"].items():
    n = lat["networkx"]["rows"].get(k)
    w(f"| {k} | {v['median_ms']} / {v['p95_ms']} / {v['max_ms']} | " + (f"{n['median_ms']} / {n['p95_ms']} / {n['max_ms']}" if n else "–") + " |")
w("")
w(f"Sources: {lat['ortools']['source']}; {lat['networkx']['source']}. {lat['note']}.")
w("")
rf = P["latency_tick_refit_steps"]
w(f"**Refit steps**: {rf['what']}.")
w("")
w("| setup | OR-Tools median / p95 / max (ms) | NetworkX median / p95 / max (ms) |")
w("|---|---|---|")
for k, v in rf["ortools"]["rows"].items():
    n = rf["networkx"]["rows"].get(k)
    w(f"| {k} | {v['median_ms']} / {v['p95_ms']} / {v['max_ms']} | " +
      (f"{n['median_ms']} / {n['p95_ms']} / {n['max_ms']}" if n else "–") + " |")
w("")
w(f"Sources: {rf['ortools']['source']}; {rf['networkx']['source']}. Erratum: {rf['erratum']}")
w("")
pa = P["parity"]
w(f"**Parity** ({pa['cells']}): OR-Tools {pa['ortools']['equal']} of {pa['ortools']['of']} cells equal the stored "
  f"values; NetworkX {pa['networkx']['equal']} of {pa['networkx']['of']} (expected: the stored values are OR-Tools runs). "
  f"{P['recordings_equal_stored']}.")
w("")
w("**Soak**: " + "; ".join(f"{s['when']}: `{s['what']}` → {s['result']}" for s in P["soak"]) + ".")
w("")
w("**Test counts, one row per suite** (never add or compare across rows):")
w("")
w("| count | suite | date | commit | source |")
w("|---|---|---|---|---|")
for t in P["test_counts_by_suite"]:
    w(f"| {t['count']} | {t['suite']} | {t['date']} | {t['commit']} | {t['source']} |")
w("")
w(P["test_counts_note"])
w("")
w("## 7. Errata and changes since the Step 6 version")
w("")
w(f"Corrections to older documents (`{d['errata']['file']}`): " + "; ".join(d["errata"]["items"]) + ".")
w("")
w("Changes to this file and `results/final_numbers.json` since the Step 6 version (8 Dec 2026, 20:47):")
w("")
for c in d["changes_since_step6"]:
    w(f"- {c}")
w("- Step 6 also fixed a rendering bug before the Step 6 hand-over: the Day 4 win/tie/loss table had dropped the "
  "`policy` column (OR-Tools cells came from RiskHeuristic rows); it keys on (policy, reference, group) since then.")
w("")
(ROOT / "results/final_tables.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote results/final_tables.md", len(L), "lines")
