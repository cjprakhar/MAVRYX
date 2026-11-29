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
