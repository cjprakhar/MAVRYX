# MAVRYX Day 3 - results summary

All numbers come from runs executed in this workspace. Tuning seeds 1000-1029, evaluation seeds 0-29 (never mixed). Day-2 results are unchanged
(`results/day2_summary.md`); Day-3 additions are labelled NEW, and the misspecified-demand family is labelled **EXPLORATORY (post-hoc)**.
Backend for every Day-3 number: **OR-Tools 9.15.6755, Python 3.12.10** (recorded per episode in the metrics CSVs), frozen A1 = `results/a1_frozen_config.json` (v1, unchanged;
no v2 was created), frozen change detector = `results/a1_frozen_config_v3.json`. Git history: one commit per stage.

## 1. Reproducibility (Stage 1)

* **Day-2 re-run (OR-Tools, 2,100 runs, all 7 scenarios x 10 policies x 30 seeds): identical to the stored Day-2 file in every cell** (0 of 2,100 cells differ in unmet,
  units moved, served, response time or repositioning trips; 0 solver fallbacks). The stored run therefore used OR-Tools (it had not recorded this). Files: `results/day2_metrics.csv` (old),
  `results/day2_metrics_rerun_ortools.csv` (new, with `solver_backend`, `solver_version`, `python_version`).
* **OR-Tools vs networkx give different plans** (both exact; equal-cost optima are broken differently). Planner policies, seeds 0-9, all 7 scenarios (`results/day2_metrics_networkx_planners_seeds0-9.csv`):
  120 of 210 cells differ in unmet (max |diff| 14 in one cell). NominalPlanner differs in 61 of 70 cells, Oracle in 58 of 70, **A1 in only 1 of 70** (its high move penalty leaves few ties to break).
  The aggregate effect is small: policy-mean unmet over those seeds, OR-Tools vs networkx: A1 26.60 vs 26.57, NominalPlanner 25.84 vs 25.57, Oracle 20.27 vs 20.10 (all within noise).
  OR-Tools is ~5x faster (mean solve 1.6 ms vs 8.3 ms). Conclusion: the conclusions do not depend on the backend, but exact trajectories do - always report the backend.
* The backend is now an explicit option (`CoordinatorConfig.backend`, env `MAVRYX_BACKEND`); an unavailable backend raises `BackendUnavailableError` (no silent fallback). `requirements.txt` is pinned; `ENVIRONMENT.md` documents the scikit-learn block
  (`sklearn.__check_build` DLL blocked by an Application Control policy, so the forecaster is a NumPy linear quantile regression).

## 2. A1's move penalty and the LARGER_SPIKE loss to A0_none (Stage 2, tuning seeds 1000-1029 only)

`python diag_larger_spike.py` -> `results/diag_larger_spike_tuningseeds.csv` (LARGER_SPIKE scenario, tuning seeds):

| policy | unmet | units moved | repositioning trips | A0_none - policy |
|---|---|---|---|---|
| A0_none | 41.97 | 148.6 | 0.0 | 0.00 |
| A0 | 41.67 | 216.2 | 75.4 | +0.30 |
| NominalPlanner | 41.37 | 163.8 | 16.1 | +0.60 |
| **A1 (frozen, mc 0.5)** | 41.97 | 151.0 | **1.5** | 0.00 |
| A1 mc=0.1 | 41.57 | 205.4 | 51.1 | +0.40 |
| A1 mc=0.25 | 40.83 | 163.5 | 13.5 | +1.13 |
| A1 mc=1.0 / 2.0 | 41.97 | 148.6 | 0.0 | 0.00 (identical to A0_none) |

Reading: at the frozen penalty A1 makes ~1.5 repositioning trips per run, i.e. it is almost A0_none; on tuning seeds it ties A0_none exactly, so the Day-2 evaluation-seed loss (1.07 unmet, CI [0.07, 2.23], one of 7 scenarios x several comparisons)
is a handful of trips changing chaotic trajectories, not systematic thrashing. A cheaper penalty (0.25) is nominally better here, but on the TUNING scenario 0.25 vs 0.5 were within noise, so **no hyperparameter was changed and no v2 file exists**.
Thrash does appear at mc <= 0.1 (51 repositioning trips, no unmet gain).


## 3. Original 7 scenarios, seeds 0-29 (OR-Tools 9.15, frozen v1 A1, frozen v3 change detector)

`vs X` = paired mean of (X - policy) unmet: **positive = the policy has fewer unmet requests than X**; lo/hi = 95% paired bootstrap CI. A0 / A0_none / NominalPlanner / A1 / Oracle are the stored Day-2 policies (re-run, identical); A1_cd / Nominal_cd are NEW.

| scenario | policy | unmet | repo_trips | vs A0 | vs A0 lo | vs A0 hi | vs A0_none | vs A0_none lo | vs A0_none hi | vs NominalPlanner | vs NominalPlanner lo | vs NominalPlanner hi | gap_closed | adapt_first_censored |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TUNING | A0 | 20.60 | 99.77 | nan | nan | nan | -2.63 | -4.07 | -1.27 | -3.33 | -4.90 | -1.93 | 0.00 | 29.73 |
| TUNING | A0_none | 17.97 | 0.00 | 2.63 | 1.20 | 4.13 | nan | nan | nan | -0.70 | -2.00 | 0.60 | 0.33 | 23.43 |
| TUNING | NominalPlanner | 17.27 | 20.27 | 3.33 | 1.93 | 4.97 | 0.70 | -0.60 | 2.00 | nan | nan | nan | 0.41 | 25.83 |
| TUNING | A1 | 17.70 | 1.43 | 2.90 | 1.60 | 4.27 | 0.27 | -0.27 | 0.90 | -0.43 | -1.70 | 0.90 | 0.36 | 23.07 |
| TUNING | A1_cd | 17.87 | 1.63 | 2.73 | 1.40 | 4.10 | 0.10 | -0.50 | 0.77 | -0.60 | -1.87 | 0.67 | 0.34 | 23.27 |
| TUNING | Nominal_cd | 18.47 | 21.77 | 2.13 | 0.80 | 3.50 | -0.50 | -1.80 | 0.87 | -1.20 | -2.00 | -0.47 | 0.26 | 26.17 |
| TUNING | Oracle | 12.50 | 84.53 | 8.10 | 6.43 | 9.83 | 5.47 | 4.20 | 6.70 | 4.77 | 3.53 | 6.07 | 1.00 | 31.33 |
| LARGER_SPIKE | A0 | 40.20 | 81.07 | nan | nan | nan | -0.90 | -3.00 | 1.30 | -1.13 | -3.37 | 1.33 | 0.00 | 36.07 |
| LARGER_SPIKE | A0_none | 39.30 | 0.00 | 0.90 | -1.33 | 3.10 | nan | nan | nan | -0.23 | -2.30 | 1.60 | 0.11 | 43.30 |
| LARGER_SPIKE | NominalPlanner | 39.07 | 17.40 | 1.13 | -1.33 | 3.23 | 0.23 | -1.63 | 2.23 | nan | nan | nan | 0.13 | 40.83 |
| LARGER_SPIKE | A1 | 40.37 | 1.30 | -0.17 | -2.83 | 2.43 | -1.07 | -2.23 | -0.03 | -1.30 | -3.67 | 1.03 | -0.02 | 43.13 |
| LARGER_SPIKE | A1_cd | 40.20 | 1.53 | 0.00 | -2.67 | 2.73 | -0.90 | -2.23 | 0.37 | -1.13 | -3.60 | 1.23 | 0.00 | 41.80 |
| LARGER_SPIKE | Nominal_cd | 38.17 | 18.23 | 2.03 | -0.07 | 4.23 | 1.13 | -1.13 | 3.33 | 0.90 | -0.50 | 2.37 | 0.24 | 35.70 |
| LARGER_SPIKE | Oracle | 31.63 | 71.00 | 8.57 | 6.73 | 10.37 | 7.67 | 5.30 | 10.00 | 7.43 | 4.93 | 10.03 | 1.00 | 33.60 |
| MULTI_ZONE_SIMULTANEOUS | A0 | 15.83 | 88.37 | nan | nan | nan | -0.63 | -2.17 | 0.93 | -1.43 | -3.07 | 0.13 | 0.00 | 24.53 |
| MULTI_ZONE_SIMULTANEOUS | A0_none | 15.20 | 0.00 | 0.63 | -0.97 | 2.13 | nan | nan | nan | -0.80 | -2.37 | 0.67 | 0.17 | 26.90 |
| MULTI_ZONE_SIMULTANEOUS | NominalPlanner | 14.40 | 17.90 | 1.43 | -0.10 | 2.97 | 0.80 | -0.70 | 2.43 | nan | nan | nan | 0.38 | 27.70 |
| MULTI_ZONE_SIMULTANEOUS | A1 | 15.27 | 0.30 | 0.57 | -1.03 | 2.10 | -0.07 | -0.47 | 0.40 | -0.87 | -2.47 | 0.60 | 0.15 | 27.10 |
| MULTI_ZONE_SIMULTANEOUS | A1_cd | 15.03 | 0.47 | 0.80 | -0.83 | 2.40 | 0.17 | -0.27 | 0.70 | -0.63 | -2.23 | 0.80 | 0.21 | 27.10 |
| MULTI_ZONE_SIMULTANEOUS | Nominal_cd | 14.97 | 18.17 | 0.87 | -0.33 | 2.10 | 0.23 | -0.93 | 1.43 | -0.57 | -1.30 | 0.13 | 0.23 | 27.07 |
| MULTI_ZONE_SIMULTANEOUS | Oracle | 12.03 | 73.30 | 3.80 | 2.47 | 5.20 | 3.17 | 1.73 | 4.63 | 2.37 | 1.13 | 3.67 | 1.00 | 28.57 |
| COLLAPSE | A0 | 13.43 | 90.67 | nan | nan | nan | -1.53 | -2.90 | -0.10 | -2.73 | -4.27 | -1.23 | 0.00 | 27.37 |
| COLLAPSE | A0_none | 11.90 | 0.00 | 1.53 | 0.17 | 2.80 | nan | nan | nan | -1.20 | -2.37 | -0.03 | 0.26 | 29.50 |
| COLLAPSE | NominalPlanner | 10.70 | 19.80 | 2.73 | 1.17 | 4.23 | 1.20 | 0.00 | 2.40 | nan | nan | nan | 0.46 | 31.20 |
| COLLAPSE | A1 | 11.90 | 0.30 | 1.53 | 0.03 | 3.00 | 0.00 | -0.50 | 0.40 | -1.20 | -2.20 | -0.17 | 0.26 | 29.47 |
| COLLAPSE | A1_cd | 12.03 | 0.90 | 1.40 | -0.07 | 2.83 | -0.13 | -0.70 | 0.37 | -1.33 | -2.37 | -0.27 | 0.24 | 29.33 |
| COLLAPSE | Nominal_cd | 11.70 | 21.70 | 1.73 | 0.27 | 3.13 | 0.20 | -1.00 | 1.43 | -1.00 | -2.10 | 0.00 | 0.29 | 30.43 |
| COLLAPSE | Oracle | 7.50 | 78.07 | 5.93 | 4.70 | 7.30 | 4.40 | 3.03 | 5.80 | 3.20 | 1.80 | 4.60 | 1.00 | 30.10 |
| GRADUAL_DRIFT | A0 | 41.50 | 78.07 | nan | nan | nan | -4.33 | -6.90 | -1.90 | -4.77 | -7.73 | -1.90 | 0.00 | 60.73 |
| GRADUAL_DRIFT | A0_none | 37.17 | 0.00 | 4.33 | 1.87 | 6.87 | nan | nan | nan | -0.43 | -2.13 | 1.40 | 0.55 | 74.20 |
| GRADUAL_DRIFT | NominalPlanner | 36.73 | 15.03 | 4.77 | 1.83 | 7.70 | 0.43 | -1.33 | 2.17 | nan | nan | nan | 0.60 | 75.17 |
| GRADUAL_DRIFT | A1 | 37.27 | 0.40 | 4.23 | 2.10 | 6.57 | -0.10 | -0.67 | 0.50 | -0.53 | -2.20 | 1.27 | 0.54 | 75.27 |
| GRADUAL_DRIFT | A1_cd | 37.03 | 0.67 | 4.47 | 2.33 | 6.63 | 0.13 | -0.67 | 0.90 | -0.30 | -2.07 | 1.57 | 0.57 | 75.03 |
| GRADUAL_DRIFT | Nominal_cd | 36.50 | 15.27 | 5.00 | 2.17 | 7.77 | 0.67 | -1.03 | 2.33 | 0.23 | -1.43 | 1.90 | 0.63 | 78.10 |
| GRADUAL_DRIFT | Oracle | 33.60 | 72.00 | 7.90 | 5.07 | 10.77 | 3.57 | 1.53 | 5.67 | 3.13 | 1.23 | 5.10 | 1.00 | 88.27 |
| SHOCK_PLUS_DRIFT | A0 | 21.53 | 100.33 | nan | nan | nan | -4.33 | -6.00 | -2.60 | -4.70 | -6.37 | -2.97 | 0.00 | 64.60 |
| SHOCK_PLUS_DRIFT | A0_none | 17.20 | 0.00 | 4.33 | 2.63 | 5.93 | nan | nan | nan | -0.37 | -1.70 | 0.90 | 0.39 | 66.30 |
| SHOCK_PLUS_DRIFT | NominalPlanner | 16.83 | 17.00 | 4.70 | 3.00 | 6.37 | 0.37 | -0.90 | 1.70 | nan | nan | nan | 0.43 | 62.17 |
| SHOCK_PLUS_DRIFT | A1 | 17.43 | 0.37 | 4.10 | 2.43 | 5.70 | -0.23 | -0.53 | 0.07 | -0.60 | -1.87 | 0.63 | 0.37 | 64.07 |
| SHOCK_PLUS_DRIFT | A1_cd | 17.07 | 0.50 | 4.47 | 2.77 | 6.20 | 0.13 | -0.40 | 0.83 | -0.23 | -1.53 | 1.07 | 0.40 | 64.00 |
| SHOCK_PLUS_DRIFT | Nominal_cd | 16.77 | 17.67 | 4.77 | 3.03 | 6.50 | 0.43 | -1.00 | 2.00 | 0.07 | -1.00 | 1.10 | 0.43 | 63.30 |
| SHOCK_PLUS_DRIFT | Oracle | 10.50 | 88.67 | 11.03 | 9.13 | 12.97 | 6.70 | 4.73 | 8.67 | 6.33 | 4.87 | 8.03 | 1.00 | 68.03 |
| LONG_HORIZON_REPEATED | A0 | 51.07 | 287.43 | nan | nan | nan | -2.57 | -4.57 | -0.53 | -3.17 | -5.77 | -0.50 | 0.00 | 50.67 |
| LONG_HORIZON_REPEATED | A0_none | 48.50 | 0.00 | 2.57 | 0.53 | 4.57 | nan | nan | nan | -0.60 | -2.30 | 1.20 | 0.16 | 33.57 |
| LONG_HORIZON_REPEATED | NominalPlanner | 47.90 | 45.30 | 3.17 | 0.57 | 5.80 | 0.60 | -1.20 | 2.27 | nan | nan | nan | 0.20 | 31.47 |
| LONG_HORIZON_REPEATED | A1 | 49.17 | 4.30 | 1.90 | -0.33 | 4.17 | -0.67 | -2.00 | 0.67 | -1.27 | -2.90 | 0.30 | 0.12 | 32.70 |
| LONG_HORIZON_REPEATED | A1_cd | 48.90 | 5.07 | 2.17 | -0.10 | 4.47 | -0.40 | -1.97 | 1.13 | -1.00 | -2.67 | 0.63 | 0.14 | 32.70 |
| LONG_HORIZON_REPEATED | Nominal_cd | 47.70 | 48.77 | 3.37 | 0.87 | 5.97 | 0.80 | -1.20 | 2.73 | 0.20 | -1.27 | 1.60 | 0.21 | 30.77 |
| LONG_HORIZON_REPEATED | Oracle | 35.23 | 244.20 | 15.83 | 13.40 | 18.13 | 13.27 | 10.77 | 15.77 | 12.67 | 9.47 | 15.70 | 1.00 | 29.13 |

### Win / tie / loss (CI excludes 0), original 7 scenarios


**A1 vs A0**

| scenario | A1 vs A0 | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| TUNING | WIN | 2.90 | 1.60 | 4.27 |
| LARGER_SPIKE | tie | -0.17 | -2.83 | 2.43 |
| MULTI_ZONE_SIMULTANEOUS | tie | 0.57 | -1.03 | 2.10 |
| COLLAPSE | WIN | 1.53 | 0.03 | 3.00 |
| GRADUAL_DRIFT | WIN | 4.23 | 2.10 | 6.57 |
| SHOCK_PLUS_DRIFT | WIN | 4.10 | 2.43 | 5.70 |
| LONG_HORIZON_REPEATED | tie | 1.90 | -0.33 | 4.17 |

**A1 vs A0_none**

| scenario | A1 vs A0_none | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| TUNING | tie | 0.27 | -0.27 | 0.90 |
| LARGER_SPIKE | LOSS | -1.07 | -2.23 | -0.03 |
| MULTI_ZONE_SIMULTANEOUS | tie | -0.07 | -0.47 | 0.40 |
| COLLAPSE | tie | 0.00 | -0.50 | 0.40 |
| GRADUAL_DRIFT | tie | -0.10 | -0.67 | 0.50 |
| SHOCK_PLUS_DRIFT | tie | -0.23 | -0.53 | 0.07 |
| LONG_HORIZON_REPEATED | tie | -0.67 | -2.00 | 0.67 |

**A1 vs NominalPlanner**

| scenario | A1 vs NominalPlanner | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| TUNING | tie | -0.43 | -1.70 | 0.90 |
| LARGER_SPIKE | tie | -1.30 | -3.67 | 1.03 |
| MULTI_ZONE_SIMULTANEOUS | tie | -0.87 | -2.47 | 0.60 |
| COLLAPSE | LOSS | -1.20 | -2.20 | -0.17 |
| GRADUAL_DRIFT | tie | -0.53 | -2.20 | 1.27 |
| SHOCK_PLUS_DRIFT | tie | -0.60 | -1.87 | 0.63 |
| LONG_HORIZON_REPEATED | tie | -1.27 | -2.90 | 0.30 |

**A1_cd vs A0_none**

| scenario | A1_cd vs A0_none | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| TUNING | tie | 0.10 | -0.50 | 0.77 |
| LARGER_SPIKE | tie | -0.90 | -2.23 | 0.37 |
| MULTI_ZONE_SIMULTANEOUS | tie | 0.17 | -0.27 | 0.70 |
| COLLAPSE | tie | -0.13 | -0.70 | 0.37 |
| GRADUAL_DRIFT | tie | 0.13 | -0.67 | 0.90 |
| SHOCK_PLUS_DRIFT | tie | 0.13 | -0.40 | 0.83 |
| LONG_HORIZON_REPEATED | tie | -0.40 | -1.97 | 1.13 |

**Nominal_cd vs NominalPlanner**

| scenario | Nominal_cd vs NominalPlanner | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| TUNING | LOSS | -1.20 | -2.00 | -0.47 |
| LARGER_SPIKE | tie | 0.90 | -0.50 | 2.37 |
| MULTI_ZONE_SIMULTANEOUS | tie | -0.57 | -1.30 | 0.13 |
| COLLAPSE | tie | -1.00 | -2.10 | 0.00 |
| GRADUAL_DRIFT | tie | 0.23 | -1.43 | 1.90 |
| SHOCK_PLUS_DRIFT | tie | 0.07 | -1.00 | 1.10 |
| LONG_HORIZON_REPEATED | tie | 0.20 | -1.27 | 1.60 |

## 4. Change-detection statistics (seeds 0-29; detector is identical in A1_cd and Nominal_cd)

| scenario | false_alarms_per_100_steps_all_zones | detections_per_episode | SPIKE_detected_frac | SPIKE_delay_mean | SPIKE_delay_median | RAMP_detected_frac | RAMP_delay_mean |
|---|---|---|---|---|---|---|---|
| TUNING | 0.17 | 3.17 | 1.00 | 2.23 | 2.00 | 0.97 | 40.48 |
| LARGER_SPIKE | 0.35 | 2.00 | 1.00 | 1.60 | 2.00 | nan | nan |
| MULTI_ZONE_SIMULTANEOUS | 0.37 | 3.83 | 1.00 | 6.80 | 6.00 | nan | nan |
| COLLAPSE | 0.18 | 5.63 | 1.00 | 7.37 | 7.00 | nan | nan |
| GRADUAL_DRIFT | 0.18 | 4.77 | nan | nan | nan | 0.68 | 49.20 |
| SHOCK_PLUS_DRIFT | 0.20 | 3.70 | 1.00 | 5.83 | 6.00 | 1.00 | 41.60 |
| LONG_HORIZON_REPEATED | 0.40 | 7.77 | 1.00 | 2.91 | 2.00 | 1.00 | 42.43 |

**Detector** (`forecasting/change_detection.py`): one-sided Poisson CUSUM per zone (surge ratio 3, threshold h=8, slow EWMA baseline, 20-step warm-up). On alarm the zone's belief is replaced for 20 steps by a fast Poisson rate
(mean since the estimated onset, last 5 steps); every detection is logged. Collapse detection is implemented but disabled (too slow/noisy at these sparse rates; a ratio-2 / h=4 detector produced ~19 false alarms per 200 steps in synthetic checks).
Settings were chosen on tuning seeds (`results/a1_frozen_config_v3.json`, tuning log inside).

* **Detection delay (spike shocks, steps after true start): 1.6-7.4 mean across scenarios, 100% of spikes detected** (TUNING 2.2, LARGER_SPIKE 1.6, LONG 2.9, MULTI_ZONE 6.8, SHOCK_PLUS 5.8, COLLAPSE's relocation spike 7.4). Slower where the post-shock rate is low
  (a x4 spike on a 0.24/step zone is only ~1 request/step). Ramps are detected ~40 steps after their start (as expected for slow drifts; 68% in GRADUAL_DRIFT). Collapses: 0% (detector disabled).
* **False alarms:** 0.17-0.40 per 100 steps (all 8 zones pooled) in shock scenarios; **0.40 per 100 steps (0.8 per 200-step run) on no-shock demand, 20 of 30 runs have at least one** (`results/day3_noshock_metrics.csv`).
* **Effect on unmet / adaptation:** none distinguishable from zero, and one small harm. A1_cd vs A1: unmet changes between -0.4 and +0.2 (all ties); first-shock adaptation time 23.07 -> 23.27 (TUNING), 43.1 -> 41.8 (LARGER_SPIKE), others within 0.3.
  Nominal_cd vs NominalPlanner: TUNING **worse** by 1.2 (17.27 -> 18.47; CI [0.47, 2.00] in Nominal's favour), all other scenarios ties. Lowering the move penalty during an alert made things worse (tuning log in the v3 file).
* **Why - diagnostic on tuning seeds** (`python diag_current_rate.py`, `results/diag_current_rate_tuningseeds.csv`): a diagnostic oracle that knows the TRUE CURRENT rate (zero detection delay, no foresight) reaches **19.90** unmet vs A0_none 20.47, A1 20.37 and the full-foresight Oracle **14.97**.
  Perfect instantaneous detection closes ~10% of the A0_none -> Oracle gap; **~90% of the Oracle's advantage is anticipating the shock before it starts**, which no detector or forecaster trained on past demand can do (travel of 3-6 steps vs max_wait 4 makes any reaction after onset structurally late).
  The Day-2 interpretation "the remaining headroom is detection and reaction speed" is therefore **not supported** in this simulator.


## 5. EXPLORATORY (post-hoc) misspecified-demand family, seeds 0-29


**EXPLORATORY - added after seeing the Day-2 results.** Motivation: under exact Poisson demand a Poisson belief is correctly specified, so calibration cannot be expected to help; the hypothesis tested here is that A1's calibrated quantile model + ACI helps when the demand model is wrong.
Same shock pattern as TUNING; only the count distribution changes (mean preserved; `environment/demand_generator.py`, `evaluation/scenarios.py::exploratory_scenarios`):
OVERDISPERSED = negative binomial via Gamma-mixed Poisson (k=1.5, variance = mean + mean^2/1.5); BURSTY = 2-state Markov-modulated Poisson per zone (burst x3 for 20% of the time, mean burst length 5, calm x0.5);
NOISY_RATE = lognormal rate noise (sigma 0.6) per 10-step block and zone. Parameters are illustrative, chosen once, not tuned. Frozen A1 (v1) and detector (v3) reused unchanged; no retuning.

Conclusion: **the hypothesis was not supported** - A1, A1_noACI and A1_cd tie NominalPlanner and A0_none in all three families (A1 beats A0 only in OVERDISPERSED).
ACI does what it is designed to do on calibration (the Poisson-base ablation `A1_noQuantiles` goes from 0.74-0.76 nominal coverage to 0.80 with ACI; the quantile model itself is already ~0.81 because it is trained on observed data), but better coverage did not reduce unmet demand.
BURSTY has the most headroom (Oracle 55.5 vs A0 73.0) and the least capture (A1 gap closed 0.08).


**Headroom (A0 vs Oracle) - checked before evaluating, no scenario edits were needed:**

| scenario | requests | A0 | Oracle | headroom_pct | A0_none |
|---|---|---|---|---|---|
| BURSTY | 731.13 | 72.97 | 55.53 | 23.89 | 71.90 |
| NOISY_RATE | 693.27 | 31.83 | 22.57 | 29.11 | 32.43 |
| OVERDISPERSED | 704.97 | 35.97 | 25.10 | 30.21 | 32.07 |

**EXPLORATORY results:**

| scenario | policy | unmet | repo_trips | vs A0 | vs A0 lo | vs A0 hi | vs A0_none | vs A0_none lo | vs A0_none hi | vs NominalPlanner | vs NominalPlanner lo | vs NominalPlanner hi | gap_closed | adapt_first_censored |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OVERDISPERSED | A0 | 35.97 | 109.87 | nan | nan | nan | -3.90 | -5.90 | -1.87 | -3.80 | -5.97 | -1.87 | 0.00 | 33.40 |
| OVERDISPERSED | A0_none | 32.07 | 0.00 | 3.90 | 1.90 | 5.93 | nan | nan | nan | 0.10 | -1.20 | 1.43 | 0.36 | 31.50 |
| OVERDISPERSED | NominalPlanner | 32.17 | 22.07 | 3.80 | 1.73 | 5.93 | -0.10 | -1.47 | 1.20 | nan | nan | nan | 0.35 | 28.17 |
| OVERDISPERSED | A1 | 32.17 | 1.50 | 3.80 | 1.63 | 5.80 | -0.10 | -0.63 | 0.40 | 0.00 | -1.30 | 1.37 | 0.35 | 31.27 |
| OVERDISPERSED | A1_noACI | 32.23 | 1.53 | 3.73 | 1.63 | 5.83 | -0.17 | -0.77 | 0.37 | -0.07 | -1.40 | 1.33 | 0.34 | 31.27 |
| OVERDISPERSED | A1_noQuantiles | 32.23 | 4.17 | 3.73 | 1.63 | 5.80 | -0.17 | -1.13 | 0.77 | -0.07 | -1.33 | 1.23 | 0.34 | 32.13 |
| OVERDISPERSED | A1_cd | 32.53 | 2.40 | 3.43 | 1.37 | 5.47 | -0.47 | -1.53 | 0.50 | -0.37 | -1.70 | 1.03 | 0.32 | 30.63 |
| OVERDISPERSED | Nominal_cd | 32.93 | 25.67 | 3.03 | 1.10 | 5.20 | -0.87 | -2.43 | 0.70 | -0.77 | -1.93 | 0.57 | 0.28 | 28.77 |
| OVERDISPERSED | Oracle | 25.10 | 96.67 | 10.87 | 8.97 | 12.77 | 6.97 | 5.47 | 8.53 | 7.07 | 5.43 | 8.73 | 1.00 | 27.93 |
| BURSTY | A0 | 72.97 | 116.73 | nan | nan | nan | -1.07 | -3.87 | 1.67 | -2.30 | -5.33 | 0.57 | 0.00 | 52.80 |
| BURSTY | A0_none | 71.90 | 0.00 | 1.07 | -1.63 | 3.83 | nan | nan | nan | -1.23 | -2.77 | 0.30 | 0.06 | 53.07 |
| BURSTY | NominalPlanner | 70.67 | 27.43 | 2.30 | -0.60 | 5.40 | 1.23 | -0.30 | 2.80 | nan | nan | nan | 0.13 | 55.60 |
| BURSTY | A1 | 71.53 | 1.10 | 1.43 | -1.20 | 4.23 | 0.37 | -0.57 | 1.27 | -0.87 | -2.50 | 0.67 | 0.08 | 51.00 |
| BURSTY | A1_noACI | 71.60 | 1.07 | 1.37 | -1.30 | 4.20 | 0.30 | -0.60 | 1.13 | -0.93 | -2.57 | 0.63 | 0.08 | 51.00 |
| BURSTY | A1_noQuantiles | 72.03 | 5.43 | 0.93 | -1.97 | 3.83 | -0.13 | -1.90 | 1.53 | -1.37 | -2.87 | 0.03 | 0.05 | 51.27 |
| BURSTY | A1_cd | 70.87 | 2.80 | 2.10 | -0.33 | 4.87 | 1.03 | -0.27 | 2.27 | -0.20 | -1.93 | 1.43 | 0.12 | 51.40 |
| BURSTY | Nominal_cd | 70.33 | 33.63 | 2.63 | -0.50 | 5.63 | 1.57 | -0.23 | 3.40 | 0.33 | -1.00 | 1.67 | 0.15 | 59.20 |
| BURSTY | Oracle | 55.53 | 116.73 | 17.43 | 15.03 | 19.90 | 16.37 | 14.00 | 19.03 | 15.13 | 12.97 | 17.50 | 1.00 | 42.57 |
| NOISY_RATE | A0 | 31.83 | 106.60 | nan | nan | nan | 0.60 | -1.27 | 2.43 | 0.07 | -1.80 | 1.83 | 0.00 | 44.90 |
| NOISY_RATE | A0_none | 32.43 | 0.00 | -0.60 | -2.47 | 1.30 | nan | nan | nan | -0.53 | -2.07 | 1.17 | -0.06 | 39.93 |
| NOISY_RATE | NominalPlanner | 31.90 | 24.47 | -0.07 | -1.83 | 1.70 | 0.53 | -1.13 | 2.17 | nan | nan | nan | -0.01 | 41.93 |
| NOISY_RATE | A1 | 32.17 | 2.23 | -0.33 | -2.23 | 1.57 | 0.27 | -0.37 | 0.97 | -0.27 | -1.60 | 1.13 | -0.04 | 40.47 |
| NOISY_RATE | A1_noACI | 32.00 | 2.20 | -0.17 | -2.03 | 1.67 | 0.43 | -0.17 | 1.07 | -0.10 | -1.53 | 1.33 | -0.02 | 40.47 |
| NOISY_RATE | A1_noQuantiles | 32.93 | 4.90 | -1.10 | -3.03 | 0.83 | -0.50 | -1.50 | 0.50 | -1.03 | -2.70 | 0.67 | -0.12 | 45.00 |
| NOISY_RATE | A1_cd | 32.13 | 3.13 | -0.30 | -2.17 | 1.57 | 0.30 | -0.33 | 1.00 | -0.23 | -1.57 | 1.23 | -0.03 | 40.80 |
| NOISY_RATE | Nominal_cd | 32.50 | 26.83 | -0.67 | -2.23 | 0.97 | -0.07 | -1.80 | 1.80 | -0.60 | -2.17 | 0.80 | -0.07 | 45.80 |
| NOISY_RATE | Oracle | 22.57 | 101.93 | 9.27 | 6.70 | 12.10 | 9.87 | 7.37 | 12.53 | 9.33 | 6.83 | 11.93 | 1.00 | 35.10 |

**EXPLORATORY: A1 vs NominalPlanner**

| scenario | A1 vs NominalPlanner | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| OVERDISPERSED | tie | 0.00 | -1.30 | 1.37 |
| BURSTY | tie | -0.87 | -2.50 | 0.67 |
| NOISY_RATE | tie | -0.27 | -1.60 | 1.13 |

**EXPLORATORY: A1 vs A0_none**

| scenario | A1 vs A0_none | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| OVERDISPERSED | tie | -0.10 | -0.63 | 0.40 |
| BURSTY | tie | 0.37 | -0.57 | 1.27 |
| NOISY_RATE | tie | 0.27 | -0.37 | 0.97 |

**EXPLORATORY: A1_cd vs NominalPlanner**

| scenario | A1_cd vs NominalPlanner | mean diff (ref - pol) | ci_lo | ci_hi |
|---|---|---|---|---|
| OVERDISPERSED | tie | -0.37 | -1.70 | 1.03 |
| BURSTY | tie | -0.20 | -1.93 | 1.43 |
| NOISY_RATE | tie | -0.23 | -1.57 | 1.23 |

## 6. Robustness (TUNING scenario, seeds 0-29, no re-tuning; one factor at a time)

| scenario | A0 | A0_none | NominalPlanner | A1 | A1_cd | Oracle |
|---|---|---|---|---|---|---|
| baseline | 20.60 | 17.97 | 17.27 | 17.70 | 17.87 | 12.50 |
| fleet=14 | 97.43 | 90.77 | 92.73 | 91.03 | 91.17 | 85.33 |
| fleet=26 | 3.20 | 1.20 | 1.33 | 1.17 | 1.30 | 0.30 |
| max_wait=3 | 29.23 | 27.37 | 26.40 | 27.10 | 26.97 | 16.87 |
| max_wait=6 | 10.03 | 9.50 | 8.37 | 9.47 | 9.40 | 6.83 |
| travel_x0.7 | 8.60 | 7.10 | 7.17 | 7.27 | 7.53 | 5.20 |
| travel_x1.3 | 35.87 | 31.47 | 31.97 | 31.03 | 30.70 | 20.63 |

Paired differences vs A0_none (positive = policy better):

| scenario | policy | vs_A0_none | vs_A0_none_lo | vs_A0_none_hi |
|---|---|---|---|---|
| fleet=14 | NominalPlanner | -1.97 | -4.20 | 0.47 |
| fleet=14 | A1 | -0.27 | -0.77 | 0.10 |
| fleet=14 | A1_cd | -0.40 | -0.93 | 0.03 |
| fleet=26 | NominalPlanner | -0.13 | -0.60 | 0.27 |
| fleet=26 | A1 | 0.03 | 0.00 | 0.10 |
| fleet=26 | A1_cd | -0.10 | -0.33 | 0.07 |
| travel_x0.7 | NominalPlanner | -0.07 | -0.77 | 0.63 |
| travel_x0.7 | A1 | -0.17 | -0.97 | 0.60 |
| travel_x0.7 | A1_cd | -0.43 | -1.23 | 0.33 |
| travel_x1.3 | NominalPlanner | -0.50 | -2.10 | 1.07 |
| travel_x1.3 | A1 | 0.43 | 0.07 | 0.80 |
| travel_x1.3 | A1_cd | 0.77 | 0.27 | 1.33 |
| max_wait=3 | NominalPlanner | 0.97 | -0.57 | 2.57 |
| max_wait=3 | A1 | 0.27 | -0.23 | 0.83 |
| max_wait=3 | A1_cd | 0.40 | -0.13 | 1.00 |
| max_wait=6 | NominalPlanner | 1.13 | 0.20 | 2.10 |
| max_wait=6 | A1 | 0.03 | -0.33 | 0.50 |
| max_wait=6 | A1_cd | 0.10 | -0.37 | 0.63 |
| baseline | NominalPlanner | 0.70 | -0.57 | 2.03 |
| baseline | A1 | 0.27 | -0.27 | 0.93 |
| baseline | A1_cd | 0.10 | -0.50 | 0.77 |

Reading: the ranking is stable across fleet size, travel scale and max_wait - A0 (return-home) is nearly always worst; A0_none, NominalPlanner, A1 and A1_cd stay within ~1 unmet of each other; the Oracle is always far ahead.
A1 / A1_cd beat A0_none significantly only at travel x1.3 (A1 +0.43 [0.07, 0.80]; A1_cd +0.77 [0.27, 1.33]); NominalPlanner beats A0_none only at max_wait=6 (+1.13 [0.20, 2.10]). With 7 settings x several comparisons, these isolated wins should not be over-read. No re-tuning was done.

## 7. What this does and does not show

**Shows (in this simulator, with these illustrative parameters):**
* Planned repositioning with the min-cost-flow coordinator beats the return-home baseline A0 in most settings (A1 vs A0: significant win in 4/7 scenarios, tie in 3; never a loss).
* **But most of that gain is simply "do not send idle vehicles home".** `A0_none` (no repositioning at all) is a strong, simple baseline: A1 ties it in 6/7 scenarios and loses in 1 (LARGER_SPIKE); the Poisson-belief NominalPlanner ties A1 in 6/7 and beats it in 1 (COLLAPSE).
* ACI keeps interval coverage at the target (0.80-0.82 across all scenarios, including misspecified demand). Calibration works as a calibration tool.
* Detection works (2-7 step delay on spikes, ~0.4 false alarms per 100 steps) but, like calibration, does not translate into fewer unmet requests.
* The Oracle shows large headroom (21-50% vs A0) and ~90% of it is foresight of the shock.

**Does not show:** that quantile forecasting, ACI, reliability monitoring, zone-agent bidding or change detection improve outcomes over a simple Poisson planner or a no-return baseline; that A1 helps under misspecified demand (tested post-hoc: no); that results transfer to other cities (one simulator, illustrative travel times and rates, simulated demand, no real data).
Also not tested: BOCPD (a CUSUM was used), fairness constraints, time-varying travel times, multiple resource types.

## 8. Abstract-to-result mapping

**Note:** the text of the submitted abstract was not available to me (only the task descriptions and README). The rows below are the claims implied by those documents; please paste the abstract so the wording can be matched exactly.

| Claim (as implied) | Verdict | Evidence |
|---|---|---|
| A multi-agent system of zone agents with min-cost-flow coordination can allocate a shared fleet | **Supported** (implemented and run; 0 solver fallbacks in all 3,630 planner episodes recorded with the backend) | `results/day2_summary.md`, `agents/zone_agent.py`, `optimization/coordinator.py` |
| Quantile forecasting with ACI gives calibrated uncertainty | **Supported** | coverage 0.80-0.82 vs target 0.80 in all 7 scenarios + 3 exploratory (`day2_summary.md` s3, `day3_exploratory_table.csv`); ACI unit tests; `fig_long_horizon.png` |
| Uncertainty-aware A1 reduces unmet demand vs the baseline (A0) | **Partly supported** | significant in 4/7 scenarios (TUNING, COLLAPSE (borderline: CI lower bound 0.03 here, 0.00 in the Day-2 bootstrap), GRADUAL_DRIFT, SHOCK_PLUS_DRIFT), ties in 3; the Day-2 criterion incl. faster recovery passed in 2/7 (`day2_success.csv`). The gain is mostly attributable to not returning home |
| A1 outperforms a good simple baseline / a nominal-forecast planner | **Not supported** | vs A0_none: 6 ties + 1 loss; vs NominalPlanner: 6 ties + 1 loss (`day3_7scen_table.csv`) |
| Uncertainty/calibration matters when demand is misspecified or volatile | **Not supported** (post-hoc, exploratory) | OVERDISPERSED / BURSTY / NOISY_RATE: ties with NominalPlanner and A0_none (`day3_exploratory_table.csv`) |
| Reliability monitoring improves robustness | **Not supported / not distinguishable** | A1_noReliability within noise in all scenarios (`day2_summary.md`) |
| Fast adaptation to abrupt shocks (change detection) | **Not supported** | detection works but no unmet/adaptation gain (`day3_cd_metrics.csv`); perfect-detection diagnostic: 19.90 vs 20.47 vs Oracle 14.97 |
| Multi-step (rolling-horizon) planning beats myopic planning | **Not supported** | A1 vs A1_horizon1: ties in 6/7, the longer horizon loses 1 (`results/day2_a1_vs_h1.csv`) |
| Results hold across conditions | **Partly supported** | ranking stable across fleet/travel/max_wait (`day3_robust_table.csv`); single demand family, illustrative parameters |
| BOCPD, fairness | **Not tested** | a CUSUM was used; no fairness objective |

## 9. Suggested wording

*Instead of* "A1 outperforms the baseline", say: "In a simulator of 8 zones and 20 ambulances, rolling-horizon min-cost-flow repositioning reduced unmet requests versus a return-to-home policy by about 1.5-4.2 requests per 200 steps (statistically significant in 4 of 7 shock scenarios); a no-repositioning baseline and a simple Poisson-forecast planner achieved statistically indistinguishable results."

*Instead of* "uncertainty-aware allocation adapts to changing demand", say: "ACI-calibrated quantile forecasts kept 80% interval coverage within 0.80-0.82 under shocks, drift and misspecified demand, but better calibration did not translate into fewer unmet requests; about 90% of the achievable improvement required foresight of the shock, which no online method has."

Pitch: lead with the honest finding - a clean, reproducible testbed that separates *how much headroom exists* (Oracle), *how much is easy* (do not recall vehicles home) and *what sophistication adds* (here: calibration, but not outcomes) - and present the diagnostics (perfect-detection bound, misspecification test, backend cross-check) as the contribution.

## 10. Known limitations

One simulator with illustrative travel times and rates (nothing calibrated to a real city); fleet size varied only in the robustness check (14/20/26); purely simulated demand, no real data; one-service-opportunity bid approximation;
linear (NumPy) quantile model because scikit-learn cannot be loaded on this machine (a gradient-boosted model might behave differently); Poisson shock scenarios favour the Poisson belief; the exploratory scenarios and their parameters were chosen after seeing Day-2 results;
robustness tables use 7 settings x several comparisons without multiplicity correction; CIs are percentile bootstrap over 30 paired seeds (borderline verdicts such as COLLAPSE depend on the bootstrap seed); OR-Tools/networkx tie-breaking changes exact trajectories; the CUSUM thresholds were tuned on a single scenario.
