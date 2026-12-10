# MAVRYX final numbers (single source for the report, deck and one-pager)

Generated 2026-12-08 21:33:25 from stored files only; machine-readable copy: `results/final_numbers.json` (same values, plus each source file's SHA-256). Git HEAD at generation: `0e54504` (working tree not clean; the result files read are unchanged).

**Rules for quoting.** Every value is read from the stored file named in its 'source' (or computed directly from it, as stated). Unmet = unmet requests including pending at the end of a run, mean over 30 paired seeds unless stated. Sign: diff = reference - A1, so POSITIVE means A1 had FEWER unmet requests. WIN/tie/LOSS = 95% paired percentile bootstrap interval entirely above 0 / containing 0 / below 0. OR-Tools and NetworkX numbers are kept in separate fields; test counts are per suite.

Version: Step 7 (8 Dec 2026); first version Step 6 (8 Dec 2026), see 'changes_since_step6'. Generator: `results/scripts/make_final_numbers.py (tables: results/scripts/make_final_tables.py)`. Corrections to older documents: `results/errata.md`. What changed since Step 6: section 7.

## 1. A1 against the three baselines, 7 scenarios

Source: results/day3_7scen_table.csv (means, paired 95% bootstrap CI, 5000 resamples, rng 99, evaluation/day3_report.py); per-seed counts from results/day3_combined_7scen.csv; criterion from results/day2_success.csv (Day 2 bootstrap, evaluation/day2_report.py). Backend OR-Tools 9.15.6755, seeds evaluation 0-29, frozen A1 `results/a1_frozen_config.json`.
Cell: mean of (reference − A1) unmet per run [95% CI], verdict, and per seed A1 fewer / equal / more. † = **borderline**: a bound lies within 0.05 of 0 under the bootstrap sensitivity runs (10 bootstrap seeds × 20,000 resamples, `results/bootstrap_sensitivity.md`); the lower/upper-bound range over those runs is given in the line below the table. No verdict changed between the 10 seeds.

| Scenario | A1 unmet | vs A0 | vs A0_none | vs NominalPlanner | Criterion met (C1 · C2) |
|---|---|---|---|---|---|
| TUNING (tuning scenario) | 17.70 | +2.90 [+1.60, +4.27] **WIN** (19/6/5) | +0.27 [−0.27, +0.90] **tie** (7/18/5) | −0.43 [−1.70, +0.90] **tie** (12/2/16) | yes (yes · yes) |
| LARGER_SPIKE | 40.37 | −0.17 [−2.83, +2.43] **tie** (14/2/14) | −1.07 [−2.23, −0.03] **LOSS**† (1/23/6) | −1.30 [−3.67, +1.03] **tie** (13/3/14) | no (no · no) |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | +0.57 [−1.03, +2.10] **tie** (15/3/12) | −0.07 [−0.47, +0.40] **tie** (1/26/3) | −0.87 [−2.47, +0.60] **tie** (12/1/17) | no (no · no) |
| COLLAPSE | 11.90 | +1.53 [+0.03, +3.00] **WIN**† (18/4/8) | +0.00 [−0.50, +0.40] **tie** (3/26/1) | −1.20 [−2.20, −0.17] **LOSS** (8/5/17) | no (no · no) |
| GRADUAL_DRIFT | 37.27 | +4.23 [+2.10, +6.57] **WIN** (20/1/9) | −0.10 [−0.67, +0.50] **tie** (4/20/6) | −0.53 [−2.20, +1.27] **tie** (11/4/15) | no (yes · no) |
| SHOCK_PLUS_DRIFT | 17.43 | +4.10 [+2.43, +5.70] **WIN** (22/1/7) | −0.23 [−0.53, +0.07] **tie**† (1/24/5) | −0.60 [−1.87, +0.63] **tie** (13/5/12) | yes (yes · yes) |
| LONG_HORIZON_REPEATED | 49.17 | +1.90 [−0.33, +4.17] **tie** (18/1/11) | −0.67 [−2.00, +0.67] **tie** (10/4/16) | −1.27 [−2.90, +0.30] **tie** (10/6/14) | no (no · yes) |
| **Over 7 scenarios** | | 4 WIN / 3 tie / 0 LOSS († COLLAPSE (WIN)) | 0 WIN / 6 tie / 1 LOSS († LARGER_SPIKE (LOSS), SHOCK_PLUS_DRIFT (tie)) | 0 WIN / 6 tie / 1 LOSS | **2 of 7** (TUNING, SHOCK_PLUS_DRIFT) |

† Borderline cells: LARGER_SPIKE vs A0_none: LOSS under all 10 seeds; lower bound −2.27 to −2.23, upper bound −0.07 to −0.03; COLLAPSE vs A0: WIN under all 10 seeds; lower bound +0.03 to +0.07, upper bound +2.93 to +2.97; SHOCK_PLUS_DRIFT vs A0_none: tie under all 10 seeds; lower bound −0.53 to −0.53, upper bound +0.03 to +0.07.

Criterion: C1: Day-2 paired CI of (A0 - A1) unmet excludes 0 AND C2: faster adaptation after the first shock (evaluation/day2_report.py). The criterion's C1 uses the Day 2 bootstrap (day2_success.csv): COLLAPSE has ci_lo 0.00 there, while the Day 3 table gives 0.03 (WIN). Both are random draws of the same interval (5,000 resamples, one shared generator). Under 10 fixed bootstrap seeds x 20,000 resamples COLLAPSE vs A0 is a WIN every time (lower bound 0.033-0.067), but only just (0.024 of bootstrap means <= 0). Quote '4 of 7, COLLAPSE borderline'. The criterion (2 of 7) is unaffected: COLLAPSE fails C2.

**Quotable:** A1 had significantly fewer unmet requests than A0 (return-home) in 4 of 7 scenarios (Day 3 table; COLLAPSE borderline, lower bound 0.00-0.07 depending on the bootstrap draw) and tied in 3; against A0_none and against NominalPlanner it tied in 6 and lost in 1 (LARGER_SPIKE, borderline, and COLLAPSE respectively). The pre-set success criterion was met in 2 of 7 (TUNING, SHOCK_PLUS_DRIFT) under every bootstrap seed.

## 2. Headroom to the Oracle

OR-Tools, seeds 0-29 (source `results/day3_7scen_table.csv`). Headroom = (A0 − Oracle) / A0; gap closed = (A0 - policy) / (A0 - Oracle), from the means. The Oracle is a clairvoyant heuristic planner, not a guaranteed lower bound per seed.

| Scenario | A0 | A0_none | NominalPlanner | A1 | Oracle | headroom % of A0 | A1 − Oracle | gap closed: A1 | gap closed: A0_none |
|---|---|---|---|---|---|---|---|---|---|
| TUNING | 20.60 | 17.97 | 17.27 | 17.70 | 12.50 | 39.3 | 5.20 | 0.36 | 0.33 |
| LARGER_SPIKE | 40.20 | 39.30 | 39.07 | 40.37 | 31.63 | 21.3 | 8.73 | −0.02 | 0.11 |
| MULTI_ZONE_SIMULTANEOUS | 15.83 | 15.20 | 14.40 | 15.27 | 12.03 | 24.0 | 3.23 | 0.15 | 0.17 |
| COLLAPSE | 13.43 | 11.90 | 10.70 | 11.90 | 7.50 | 44.2 | 4.40 | 0.26 | 0.26 |
| GRADUAL_DRIFT | 41.50 | 37.17 | 36.73 | 37.27 | 33.60 | 19.0 | 3.67 | 0.54 | 0.55 |
| SHOCK_PLUS_DRIFT | 21.53 | 17.20 | 16.83 | 17.43 | 10.50 | 51.2 | 6.93 | 0.37 | 0.39 |
| LONG_HORIZON_REPEATED | 51.07 | 48.50 | 47.90 | 49.17 | 35.23 | 31.0 | 13.93 | 0.12 | 0.16 |

NetworkX, Day 4 run, 4 shock scenarios of the Day 4 design only (source `results/day4_eval/networkx/day4_means.csv`; do not mix with the OR-Tools table):

| Scenario | A0 | A1 | Oracle |
|---|---|---|---|
| TUNING | 20.60 | 17.57 | 12.97 |
| LARGER_SPIKE | 40.20 | 40.37 | 31.77 |
| MULTI_ZONE_SIMULTANEOUS | 15.83 | 15.30 | 11.77 |
| SHOCK_PLUS_DRIFT | 21.53 | 17.43 | 9.93 |

Day 4 OR-Tools Oracle on the same four scenarios: TUNING 12.50, LARGER_SPIKE 31.63, MULTI_ZONE_SIMULTANEOUS 12.03, SHOCK_PLUS_DRIFT 10.50 (equals the Day 3 OR-Tools Oracle; 120 of 120 cells identical run for run (results/day4_eval/day4_backend_comparison.md)). Superseded: `results/headroom.csv` (TUNING Oracle 12.67): Day 2 Stage A check before the Oracle move cost was frozen (move cost 0.03); no solver recorded; TUNING Oracle 12.67 could not be reproduced (results/day4_summary.md stage 0). The whole file is superseded, not only TUNING (e.g. LARGER_SPIKE 30.73 vs 31.63). Not to be quoted.

All five TUNING Oracle values, reconciled (source, solver, seeds, use): `results/oracle_reconciliation.md`.

## 3. Day 3: CUSUM change detection

Backend OR-Tools 9.15.6755, seeds evaluation 0-29, detector `results/a1_frozen_config_v3.json`. Source: `results/day3_detection.csv (identical for A1_cd and Nominal_cd)`.

| Scenario | false alarms / 100 steps (8 zones) | detections / run | spikes detected | spike delay mean (median) | ramps detected | ramp delay mean |
|---|---|---|---|---|---|---|
| TUNING | 0.17 | 3.17 | 100% | 2.23 (2) | 97% | 40.48 |
| LARGER_SPIKE | 0.35 | 2.00 | 100% | 1.60 (2) | – | – |
| MULTI_ZONE_SIMULTANEOUS | 0.37 | 3.83 | 100% | 6.80 (6) | – | – |
| COLLAPSE | 0.18 | 5.63 | 100% | 7.37 (7) | – | – |
| GRADUAL_DRIFT | 0.18 | 4.77 | – | – | 68% | 49.20 |
| SHOCK_PLUS_DRIFT | 0.20 | 3.70 | 100% | 5.83 (6) | 100% | 41.60 |
| LONG_HORIZON_REPEATED | 0.40 | 7.77 | 100% | 2.91 (2) | 100% | 42.43 |

Collapses: collapse branch disabled: 0% detected (COLLAPSE_detected_frac 0.0). No-shock demand (`results/day3_noshock_metrics.csv (A1_cd rows)`): 0.40 false alarms per 100 steps (0.80 per 200-step run); 20 of 30 runs have at least one.

Effect on unmet requests (positive = the change-detection variant had fewer unmet requests). A1_cd vs A1: computed in Step 6 from results/day3_combined_7scen.csv with evaluation.metrics.paired_bootstrap_ci (5000 resamples, rng seed 99); this interval is NOT in a stored file. Nominal_cd vs NominalPlanner: results/day3_7scen_table.csv (row Nominal_cd, vs_NominalPlanner).

| Scenario | A1 | A1_cd | A1 − A1_cd [95% CI] | NominalPlanner | Nominal_cd | NominalPlanner − Nominal_cd [95% CI] |
|---|---|---|---|---|---|---|
| TUNING | 17.70 | 17.87 | −0.17 [−0.53, +0.10] tie | 17.27 | 18.47 | −1.20 [−2.00, −0.47] LOSS |
| LARGER_SPIKE | 40.37 | 40.20 | +0.17 [−0.50, +1.00] tie | 39.07 | 38.17 | +0.90 [−0.50, +2.37] tie |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 15.03 | +0.23 [+0.00, +0.53] tie | 14.40 | 14.97 | −0.57 [−1.30, +0.13] tie |
| COLLAPSE | 11.90 | 12.03 | −0.13 [−0.43, +0.13] tie | 10.70 | 11.70 | −1.00 [−2.10, +0.00] tie |
| GRADUAL_DRIFT | 37.27 | 37.03 | +0.23 [−0.17, +0.70] tie | 36.73 | 36.50 | +0.23 [−1.43, +1.90] tie |
| SHOCK_PLUS_DRIFT | 17.43 | 17.07 | +0.37 [+0.00, +1.00] tie | 16.83 | 16.77 | +0.07 [−1.00, +1.10] tie |
| LONG_HORIZON_REPEATED | 49.17 | 48.90 | +0.27 [−0.73, +1.23] tie | 47.90 | 47.70 | +0.20 [−1.27, +1.60] tie |

### Day 3 diagnostic (perfect current-rate knowledge), TUNING, tuning seeds 1000-1029 (30 seeds), NOT the evaluation seeds

Source `results/diag_current_rate_tuningseeds.csv`, OR-Tools 9.15.6755 (per day4_summary.md stage 0). Mean unmet per run:

| A0 | A0_none | A1 | CROracle(mc=0.05) | CROracle(mc=0.1) | CROracle(mc=0.25) | CROracle(mc=0.5) | NominalPlanner | Oracle |
|---|---|---|---|---|---|---|---|---|
| 22.93 | 20.47 | 20.37 | 19.90 | 20.00 | 19.90 | 20.63 | 20.30 | 14.97 |

CROracle(mc=...) = a planner told the TRUE CURRENT rate (no foresight), run at four move costs; the full Oracle uses move cost 0.1. Share of the A0_none → Oracle gap recovered: CROracle(mc=0.05) 10.3%, CROracle(mc=0.1) 8.5%, CROracle(mc=0.25) 10.3%, CROracle(mc=0.5) -3.0%.
Day 3's 19.90 is the lowest of the four move-cost variants (mc 0.05 and 0.25). At the Oracle's own move cost (0.1) the value is 20.00, i.e. about 8.5% of the gap, not 10%. On tuning seeds 1000-1029 (TUNING, OR-Tools), a planner told the true current rate (no foresight) recovers about 8.5% of the A0_none-to-Oracle gap at the Oracle's own move cost 0.1 (20.00 vs A0_none 20.47 vs full Oracle 14.97); 19.90 (about 10%) is the best of four move costs. The remaining gap also includes the Oracle's knowledge of the realised Poisson noise, so it must not be called shock anticipation without that caveat (results/day4_summary.md line 18; results/errata.md E1).

**The quoted triple 19.90 / 20.47 / 14.97** = current-rate Oracle (best of four move costs) / A0_none / full Oracle, all on tuning seeds 1000-1029, OR-Tools. It is a diagnostic, not an evaluation result. Preferred: **20.00 / 20.47 / 14.97** (move cost 0.1, the Oracle's own), about 8.5% of the gap.

### Which TUNING Oracle value to use

| Value | What | Source | Use |
|---|---|---|---|
| 12.50 | Oracle, TUNING, evaluation seeds 0-29, OR-Tools, frozen move cost 0.1 | `results/day3_7scen_table.csv; Day 4 OR-Tools re-run equal` | the comparable value |
| 12.97 | same, NetworkX (Day 4 run) | `results/day4_eval/networkx/day4_means.csv` | NetworkX only; do not mix |
| 14.97 | Oracle, TUNING, tuning seeds 1000-1029, OR-Tools | `results/diag_current_rate_tuningseeds.csv` | the Day 3 diagnostic only |
| 15.17 | Oracle, TUNING, tuning seeds 1000-1029, NetworkX | `results/a2_frozen_config_v1.json tuning_seed_unmet` | A2 tuning context only |
| 12.67 | Day 2 Stage A headroom check, move cost 0.03, solver not recorded | `results/headroom.csv` | superseded; not reproducible |

## 4. Horizon-1 ablation (Day 2)

Source `results/day2_a1_vs_h1.csv (Day 2 bootstrap, evaluation/day2_report.py)`, OR-Tools, seeds 0-29. Sign: diff = A1_horizon1 - A1 (negative = horizon-1 had fewer unmet). Multiple comparisons: uncorrected: one significant cell among 7 scenarios.

| Scenario | A1 | A1_horizon1 | diff [95% CI] | reading |
|---|---|---|---|---|
| TUNING | 17.70 | 17.97 | +0.27 [−0.30, +0.90] | tie |
| LARGER_SPIKE | 40.37 | 39.30 | −1.07 [−2.23, −0.07] | horizon-1 fewer |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 15.20 | −0.07 [−0.47, +0.40] | tie |
| COLLAPSE | 11.90 | 11.90 | +0.00 [−0.53, +0.40] | tie |
| GRADUAL_DRIFT | 37.27 | 37.17 | −0.10 [−0.70, +0.53] | tie |
| SHOCK_PLUS_DRIFT | 17.43 | 17.20 | −0.23 [−0.53, +0.03] | tie |
| LONG_HORIZON_REPEATED | 49.17 | 48.50 | −0.67 [−1.93, +0.67] | tie |

**Identity check (run in Step 6 on `results/day2_metrics_rerun_ortools.csv`):** A1_horizon1 is identical to A0_none in 210 of 210 runs (unmet, units moved, repositioning trips, served) and made 0 repositioning trips in total; `results/day2_a1_vs_h1.csv` has the same numbers as `results/day2_a1_vs_a0none.csv`. With a one-step horizon, frozen A1 never repositions (0 trips in 210 runs) and is run-for-run identical to A0_none. The '1.07 fewer unmet in LARGER_SPIKE' is therefore the same comparison as A1 vs A0_none; it shows A1's few repositioning trips did not help there. It is not evidence for or against look-ahead (multi-step vs myopic planning), which this ablation does not test (results/errata.md E3).

## 5. Day 4: early warning (A2)

Design: scenarios TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, SHOCK_PLUS_DRIFT, NO_SHOCK; seeds 0-29; presets clean/moderate/poor; leads 0/2/5/10; 6300 runs per backend; primary backend NetworkX, OR-Tools sensitivity; preregistration results/day4_hypotheses.md (commit 0e54504). Reports: `results/day4_eval/*.md`.

### Preregistered hypotheses

| id | test | NetworkX (primary) | OR-Tools (sensitivity) | verdict |
|---|---|---|---|---|
| H1 | A1 - A2 unmet, POOLED moderate lead 5 | +0.42 [−0.54, +1.39] (not supported) | −0.11 [−1.07, +0.84] (not supported) | inconclusive (not supported) on both backends |
| H3 | Nominal_warn - A2 unmet, POOLED moderate lead 5 | +0.28 [−0.58, +1.14] (not supported) | −0.13 [−1.01, +0.69] (not supported) | inconclusive (not supported) on both backends |
| H2a | NO_SHOCK reposition trips, rate 3.0 - rate 0.0 | +32.47 [+28.60, +36.47] (holds) | +31.37 [+27.53, +35.37] (holds) | supported on both backends |
| H2b | pooled shock-scenario unmet, rate 3.0 - rate 0.0 | +1.69 [+0.78, +2.57] (holds) | +1.35 [+0.54, +2.16] (holds) | supported on both backends |
| H2 | H2a and H2b together | – [–, –] (supported) | – [–, –] (supported) | supported on both backends |
| H4 clean | A1 - A2 unmet, POOLED lead 0 | +0.00 [+0.00, +0.00] (tie) | +0.00 [+0.00, +0.00] (tie) | supported (sanity/leak check: lead-0 runs identical) |
| H4 moderate | A1 - A2 unmet, POOLED lead 0 | +0.00 [+0.00, +0.00] (tie) | +0.00 [+0.00, +0.00] (tie) | supported (sanity/leak check: lead-0 runs identical) |
| H4 poor | A1 - A2 unmet, POOLED lead 0 | +0.00 [+0.00, +0.00] (tie) | +0.00 [+0.00, +0.00] (tie) | supported (sanity/leak check: lead-0 runs identical) |
| H4 | no WIN at lead 0 in any preset | – [–, –] (supported) | – [–, –] (supported) | supported (sanity/leak check: lead-0 runs identical) |

`not supported` in the files means *inconclusive*: the interval contains 0. H1 and H3 differences are reference − A2 (positive favours A2); H2 differences are rate 3.0 − rate 0.0 false alarms per zone per 100 steps.

### A2 by preset and lead, pooled over the four shock scenarios

| preset | lead | NetworkX: A2 · A1 − A2 [CI] · vs A1 · vs Nominal_warn | OR-Tools: A2 · A1 − A2 [CI] · vs A1 · vs Nominal_warn |
|---|---|---|---|
| clean | 0 | 22.67 · +0.00 [+0.00, +0.00] · tie · LOSS | 22.69 · +0.00 [+0.00, +0.00] · tie · LOSS |
| clean | 2 | 21.95 · +0.72 [+0.01, +1.44] · WIN · tie | 21.83 · +0.86 [+0.12, +1.57] · WIN · tie |
| clean | 5 | 21.38 · +1.28 [+0.53, +1.98] · WIN · tie | 21.32 · +1.38 [+0.65, +2.06] · WIN · tie |
| clean | 10 | 21.41 · +1.26 [+0.49, +2.01] · WIN · tie | 21.82 · +0.87 [+0.06, +1.65] · WIN · tie |
| moderate | 0 | 22.67 · +0.00 [+0.00, +0.00] · tie · LOSS | 22.69 · +0.00 [+0.00, +0.00] · tie · LOSS |
| moderate | 2 | 21.98 · +0.68 [−0.27, +1.62] · tie · tie | 22.22 · +0.47 [−0.13, +1.12] · tie · tie |
| moderate | 5 | 22.24 · +0.42 [−0.54, +1.39] · tie · tie | 22.80 · −0.11 [−1.07, +0.84] · tie · tie |
| moderate | 10 | 22.19 · +0.47 [−0.31, +1.26] · tie · tie | 21.88 · +0.81 [−0.03, +1.61] · tie · tie |
| poor | 0 | 22.67 · +0.00 [+0.00, +0.00] · tie · LOSS | 22.69 · +0.00 [+0.00, +0.00] · tie · LOSS |
| poor | 2 | 22.67 · +0.00 [+0.00, +0.00] · tie · LOSS | 22.69 · +0.00 [+0.00, +0.00] · tie · LOSS |
| poor | 5 | 22.19 · +0.47 [−0.07, +1.05] · tie · tie | 22.53 · +0.16 [−0.45, +0.79] · tie · tie |
| poor | 10 | 22.11 · +0.56 [−0.08, +1.23] · tie · tie | 22.52 · +0.17 [−0.33, +0.70] · tie · tie |

No multiple-comparison correction; only POOLED moderate lead 5 was preregistered. The clean-preset WINs against A1 are descriptive.

### Pooled means, four shock scenarios (unmet per run)

| policy | NetworkX | OR-Tools |
|---|---|---|
| A0 | 24.54 | 24.54 |
| A0_none | 22.42 | 22.42 |
| A1 | 22.67 | 22.69 |
| A1_cd | 22.52 | 22.54 |
| NominalPlanner | 21.45 | 21.89 |
| Oracle | 16.61 | 16.67 |
| A2 clean lead 5 | 21.38 | 21.32 |
| A2 moderate lead 5 | 22.24 | 22.80 |
| A2 poor lead 5 | 22.19 | 22.53 |
| Nominal_warn moderate lead 5 | 22.52 | 22.67 |

### False-alarm cost (H2)

- NetworkX: extra repositioning trips on NO_SHOCK +32.47 [+28.60, +36.47]; extra unmet in the shock scenarios +1.69 [+0.78, +2.57] (rate 3.0 vs 0.0, lead 5).
- OR-Tools: extra repositioning trips on NO_SHOCK +31.37 [+27.53, +35.37]; extra unmet in the shock scenarios +1.35 [+0.54, +2.16] (rate 3.0 vs 0.0, lead 5).

### Win / tie / loss over the 12 preset × lead settings (per-scenario cells)

Source `results/day4_eval/{networkx,ortools}/day4_win_tie_loss.csv`. NO_SHOCK = 12 cells (1 scenario × 12 settings); shock scenarios = 48 cells (4 scenarios × 12 settings). WIN = the policy had significantly fewer unmet than the reference. Uncorrected for multiple comparisons; descriptive only.

| policy | reference | group | NetworkX W/t/L | OR-Tools W/t/L |
|---|---|---|---|---|
| A2 | A0_none | NO_SHOCK | 1/11/0 | 0/12/0 |
| A2 | A0_none | shock scenarios | 2/42/4 | 2/42/4 |
| A2 | A1 | NO_SHOCK | 1/11/0 | 0/12/0 |
| A2 | A1 | shock scenarios | 3/45/0 | 3/44/1 |
| A2 | A1_cd | NO_SHOCK | 1/11/0 | 0/12/0 |
| A2 | A1_cd | shock scenarios | 3/45/0 | 3/45/0 |
| A2 | NominalPlanner | NO_SHOCK | 0/12/0 | 0/12/0 |
| A2 | NominalPlanner | shock scenarios | 0/39/9 | 1/46/1 |
| A2 | Nominal_warn | NO_SHOCK | 0/12/0 | 1/11/0 |
| A2 | Nominal_warn | shock scenarios | 1/43/4 | 1/47/0 |
| Nominal_warn | A0_none | NO_SHOCK | 0/12/0 | 0/12/0 |
| Nominal_warn | A0_none | shock scenarios | 7/41/0 | 2/46/0 |
| Nominal_warn | A1 | NO_SHOCK | 0/12/0 | 0/12/0 |
| Nominal_warn | A1 | shock scenarios | 8/40/0 | 4/44/0 |
| Nominal_warn | A1_cd | NO_SHOCK | 0/12/0 | 0/12/0 |
| Nominal_warn | A1_cd | shock scenarios | 7/41/0 | 3/45/0 |
| Nominal_warn | NominalPlanner | NO_SHOCK | 0/8/4 | 0/9/3 |
| Nominal_warn | NominalPlanner | shock scenarios | 0/43/5 | 2/44/2 |
| RiskHeuristic | A0_none | NO_SHOCK | 0/12/0 | 0/12/0 |
| RiskHeuristic | A0_none | shock scenarios | 3/44/1 | 3/44/1 |
| RiskHeuristic | A1 | NO_SHOCK | 0/12/0 | 0/12/0 |
| RiskHeuristic | A1 | shock scenarios | 11/36/1 | 11/36/1 |
| RiskHeuristic | A1_cd | NO_SHOCK | 0/12/0 | 0/12/0 |
| RiskHeuristic | A1_cd | shock scenarios | 4/43/1 | 4/44/0 |
| RiskHeuristic | NominalPlanner | NO_SHOCK | 0/12/0 | 0/12/0 |
| RiskHeuristic | NominalPlanner | shock scenarios | 0/37/11 | 0/48/0 |
| RiskHeuristic | Nominal_warn | NO_SHOCK | 0/12/0 | 1/11/0 |
| RiskHeuristic | Nominal_warn | shock scenarios | 1/42/5 | 0/46/2 |

### Coverage

mean per-run ACI interval coverage (cov_calibrated) of A1's 80% intervals, target 0.80, from day4_eval_metrics.csv; this is forecast calibration, not an allocation outcome: LARGER_SPIKE 0.803 (NetworkX) / 0.803 (OR-Tools); MULTI_ZONE_SIMULTANEOUS 0.803 (NetworkX) / 0.803 (OR-Tools); NO_SHOCK 0.802 (NetworkX) / 0.802 (OR-Tools); SHOCK_PLUS_DRIFT 0.804 (NetworkX) / 0.804 (OR-Tools); TUNING 0.803 (NetworkX) / 0.803 (OR-Tools).

Warning-estimator Brier skill at k = 6, maximum over leads (results/day4_calibration_summary.csv (tuning-side data, not the evaluation)): clean / TUNING scenario 0.117; clean / random schedules 0.281; moderate / TUNING scenario 0.015; moderate / random schedules 0.064; poor / TUNING scenario 0.000; poor / random schedules 0.011.

### Backend agreement

Runs with identical unmet on both backends (the two day4_eval_metrics.csv files (unmet incl. pending equal, run by run); equal to the counts in results/day4_eval/day4_backend_comparison.md for every policy): A0 150/150; A0_none 150/150; A1 148/150; A1_cd 148/150; A2 1176/1800; NominalPlanner 45/150; Nominal_warn 468/1800; Oracle 48/150; RiskHeuristic 1800/1800. Every preregistered verdict is the same on both backends.

## 6. Prototype facts (8 December 2026)

**Latency**: time for one /api/step request (one simulation step for every policy in the run, plus the state JSON), TUNING seed 0, 120 steps, laptop on mains power. Page tick floors: 2 policies 200 ms, 3-5 policies 300 ms, NetworkX 350 ms.

| setup | OR-Tools median / p95 / max (ms) | NetworkX median / p95 / max (ms) |
|---|---|---|
| 2 policies | 27.4 / 44.2 / 113.9 | 23.7 / 41.7 / 74.6 |
| 3 policies | 41.2 / 73.3 / 159.3 | 36.2 / 62.6 / 141.6 |
| 5 policies | 42.2 / 71.4 / 212.1 | 45.3 / 74.8 / 151.9 |
| 2 policies + Oracle | 32.7 / 46.7 / 128.9 | 26.6 / 42.3 / 82.2 |
| 3 policies + Oracle | 40.9 / 62.2 / 152.7 | 41.0 / 66.7 / 143.1 |
| 5 policies + Oracle | 47.3 / 71.0 / 173.4 | 48.8 / 86.7 / 163.1 |

Sources: prototype/logs/benchmark_ortools_20261208.md (python -m prototype.benchmark --backends ortools --reference both, run 8 Dec 2026 in Step 6); prototype/logs/benchmark_networkx_20261208.md (Step 5, 8 Dec 2026; overlapped a parity run). prototype/logs/ is not committed (ignored); the figures are also in results/final_tables.md.

**Refit steps**: engine tick (one step for every policy, no HTTP) on the 9 steps of TUNING seed 0 where a forecaster refits; median / p95 / max over those 9 steps.

| setup | OR-Tools median / p95 / max (ms) | NetworkX median / p95 / max (ms) |
|---|---|---|
| 2 policies | 90.3 / 118.3 / 130.8 | 58.3 / 75.3 / 76.0 |
| 3 policies | 129.0 / 207.9 / 215.6 | 119.8 / 149.8 / 150.2 |
| 5 policies | 138.2 / 214.1 / 233.0 | 118.7 / 156.6 / 157.5 |
| 2 policies + Oracle | 73.1 / 103.2 / 104.2 | 64.2 / 85.9 / 86.0 |
| 3 policies + Oracle | 132.9 / 198.0 / 201.2 | 124.4 / 168.6 / 169.5 |
| 5 policies + Oracle | 131.8 / 210.8 / 212.2 | 126.4 / 173.2 / 173.6 |

Sources: prototype/logs/benchmark_ortools_20261208.md (Step 6); prototype/logs/benchmark_networkx_20261208.md (Step 5). Erratum: results/prototype_phase5_report.md:204-207 'Tick on refit steps (median / max)' came from an earlier, unsaved run and does not match the saved NetworkX log; use these rows (results/errata.md E6).

**Parity** (7 scenarios x (A0, A0_none, NominalPlanner, A1, A1_cd, Oracle), one seed each): OR-Tools 42 of 42 cells equal the stored values; NetworkX 32 of 42 (expected: the stored values are OR-Tools runs). 4 of 4 evaluated recordings end on the stored values (results/prototype_phase5_report.md section C).

**Soak**: 8 Dec 2026, Step 4: `python -m prototype.soak --repeat 3` → 15 of 15 case runs passed; 8 Dec 2026, Step 4: `MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py` → 5 passed (557 s); 8 Dec 2026, Step 5: `MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py` → 5 passed (694 s incl. 379 s Modern Standby).

**Test counts, one row per suite** (never add or compare across rows):

| count | suite | date | commit | source |
|---|---|---|---|---|
| 116 tests (1 skip-if-no-OR-Tools) | whole suite, Day 2 | 29 Nov 2026 | not recorded | README.md line 379 |
| 148 passed, 1 skipped | whole suite, Day 3 / before Day 4 | 29 Nov - 3 Dec 2026 | not recorded | README.md line 412; results/day4_summary.md line 24 |
| 180 passed / 202 passed | master / day4b-review-replay before the merge | 6 Dec 2026 | e61ded0 / eb47072 (+ uncommitted work) | results/unification_report.md |
| 233 passed | whole suite | 6 Dec 2026 | 35ba56b (tag integration-v1) | results/submission_verification.md |
| 250 passed | whole suite (no prototype tests existed in it) | 6 Dec 2026 | e2e7987 | results/unification_report.md |
| 286 passed | whole suite incl. 36 prototype tests | 6 Dec 2026 | 0e54504 + uncommitted prototype | results/prototype_phase1_inspection.md |
| 162 passed | prototype tests only (4 files) | 8 Dec 2026 | 0e54504 + uncommitted | results/prototype_phase3_report.md |
| 184 passed, 5 skipped | prototype tests only (soak gated) | 8 Dec 2026 | 0e54504 + uncommitted | results/prototype_phase4_report.md |
| 250 passed | pre-existing (non-prototype) tests | 8 Dec 2026 | 0e54504 + uncommitted | results/prototype_phase5_report.md |
| 203 passed, 5 skipped | prototype tests only (soak gated) | 8 Dec 2026 | 0e54504 + uncommitted | results/prototype_phase5_report.md |
| 250 passed | pre-existing (non-prototype) tests | 8 Dec 2026 (Step 6) | 0e54504 + uncommitted | results/prototype_phase6_report.md |
| 203 passed, 5 skipped | prototype tests only (soak gated) | 8 Dec 2026 (Step 6) | 0e54504 + uncommitted | results/prototype_phase6_report.md |
| 250 passed | pre-existing (non-prototype) tests | 8 Dec 2026 (Step 7) | 0e54504 + uncommitted | results/prototype_phase7_report.md |
| 203 passed, 5 skipped | prototype tests only (soak gated) | 8 Dec 2026 (Step 7) | 0e54504 + uncommitted | results/prototype_phase7_report.md |

Each count is as recorded in its source for that suite, date and commit. Different rows are different suites: never add or compare them as one number.

## 7. Errata and changes since the Step 6 version

Corrections to older documents (`results/errata.md`): E1 '~90% is anticipation' -> current-rate Oracle recovers ~8.5% at move cost 0.1; E2 Day 4 evaluation 'not run' -> run 6 Dec 2026 with the false-alarm sweep; E3 horizon-1 ablation does not test multi-step vs myopic planning; E4 Day 2 'A0_none ties A1 in 5 of 7' -> 6 of 7 (+1 loss); E5 prototype README '0.4 units per run' -> 0.37 repositioning trips per run; E6 Step 5 report refit latency column -> saved log values.

Changes to this file and `results/final_numbers.json` since the Step 6 version (8 Dec 2026, 20:47):

- seven_scenario_comparison: per-cell bootstrap_sensitivity (10 seeds x 20,000 resamples) and 'borderline' flags added; note on COLLAPSE rewritten (was: 'Quote 4 of 7 only with Day 3 table').
- oracle_headroom: pointer to results/oracle_reconciliation.md; headroom.csv marked superseded as a whole.
- day3.diagnostic_current_rate.wording: rewritten to state 8.5% at move cost 0.1 first (was: 'about 8-10%').
- horizon1_ablation.wording: adds that it is not evidence about look-ahead.
- prototype.latency_tick_refit_steps: new (refit-step tick latency from the saved logs).
- prototype.test_counts_by_suite: Step 6 and Step 7 runs added.
- errata, changes_since_step6: new sections.
- No value present in the Step 6 version was changed; generator moved from a scratch folder to results/scripts/.
- Step 6 also fixed a rendering bug before the Step 6 hand-over: the Day 4 win/tie/loss table had dropped the `policy` column (OR-Tools cells came from RiskHeuristic rows); it keys on (policy, reference, group) since then.

