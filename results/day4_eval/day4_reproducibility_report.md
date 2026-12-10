# Day 4 reproducibility report

Written for: anyone re-running or auditing the Day-4 evaluation.

## What was run

* Design: scenarios TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, SHOCK_PLUS_DRIFT, NO_SHOCK; evaluation seeds 0-29 (`EVAL_SEEDS` = 0-29); 42 runs per cell; 150 cells; 6300 evaluation rows per backend.
* Estimator training seeds: 2000-2099; A2 tuning seeds: 1000-1029. Both are disjoint from the evaluation seeds.
* Warning presets: `{'clean': {'miss_rate': 0.05, 'false_alarm_rate': 0.1, 'noise_sd': 0.1, 'spatial_leak': 0.1}, 'moderate': {'miss_rate': 0.2, 'false_alarm_rate': 0.5, 'noise_sd': 0.3, 'spatial_leak': 0.25}, 'poor': {'miss_rate': 0.4, 'false_alarm_rate': 1.5, 'noise_sd': 0.6, 'spatial_leak': 0.4}}`; lead times [0, 2, 5, 10].
* False-alarm sweep: lead 5, rates [0.0, 0.1, 0.5, 1.5, 3.0], label EXPLORATORY.
* Statistics: paired percentile bootstrap, 5000 resamples, seed 2026, 95 % interval; primary metric unmet requests including pending; no multiplicity correction.
* Frozen inputs: `results/a2_frozen_config_v1.json`, `results/day4_estimators.json` (nothing retuned).
* Code: commit `0e54504` (`uncommitted_py_changes`: False for both runs).

## Commands

```
python results/day4_eval/scripts/run_eval.py networkx   # primary
python results/day4_eval/scripts/run_eval.py ortools    # sensitivity
python results/day4_eval/scripts/analyze.py                     # checks + tables
python results/day4_eval/scripts/make_reports.py             # these reports
```

`run_eval.py` refuses to overwrite an existing output, never reuses a checkpoint directory, and writes only below `results/day4_eval/`. The two backends ran one after the other (NetworkX first), 10 worker processes each.

## Environment

Python 3.12.10; numpy 2.5.2, pandas 3.0.6, matplotlib 3.11.2, networkx 3.6.1, ortools 9.15.6755, pytest 9.2.0. Windows 11. OR-Tools importable at run time: networkx run True, ortools run True (Windows Application Control has blocked it at other times). `MAVRYX_BACKEND` was `networkx` and `ortools` respectively.

## Completion and integrity

| backend | evaluation | sweep | checkpoint files (eval / sweep) |
|---|---|---|---|
| networkx | eval: 150/150 cells completed, 0 failed, 2352 s | fa_sweep: 150/150 cells completed, 0 failed, 678 s | 150 / 150 |
| ortools | eval: 150/150 cells completed, 0 failed, 1881 s | fa_sweep: 150/150 cells completed, 0 failed, 365 s | 150 / 150 |

Both runs exited with code 0. `analyze.py` passed all eleven integrity checks on both backends: 150 cells, 5 scenarios x seeds 0-29, 42 runs per cell and 6300 rows, no duplicate runs, no missing primary metric, identical demand across the runs of a cell, total = served + unmet + pending on every row, every planner run used the backend of its directory, the sweep has 150 cells and 750 rows, the sweep rate 0.1 reproduces the evaluation A2 clean lead 5 exactly, and an independent re-implementation of the bootstrap equals `earlywarn.report`. Solver fallbacks: 0 in evaluation and sweep on both backends.

Tests and other jobs (the prototype's test suite, browser tests) ran on the same machine while the OR-Tools pass was running; the fallback count of 0 shows the 0.5 s solver budget was never exceeded.

## Independent recomputation

A separate script (pandas and numpy only, none of the `earlywarn` code) recomputed from the raw CSVs: row, cell and duplicate counts, the primary cell, H1-H4 statistics, pooled means and the backend agreement. All values equal the tables in this directory.

## Determinism re-run

Five cells (three OR-Tools, two NetworkX) were run again from scratch and compared column by column with the stored rows (timing columns excluded):

```
ortools TUNING seed 0: rows new 42 old 42, 39 columns compared, differing columns: none, fallbacks 0
ortools SHOCK_PLUS_DRIFT seed 17: rows new 42 old 42, 39 columns compared, differing columns: none, fallbacks 0
ortools NO_SHOCK seed 29: rows new 42 old 42, 39 columns compared, differing columns: none, fallbacks 0
networkx LARGER_SPIKE seed 3: rows new 42 old 42, 39 columns compared, differing columns: none, fallbacks 0
networkx MULTI_ZONE_SIMULTANEOUS seed 12: rows new 42 old 42, 39 columns compared, differing columns: none, fallbacks 0
elapsed 138 s
```

## Frozen and historical files

| file | sha256 (LF-normalised, first 16) | git blob (first 10) | unchanged since HEAD |
|---|---|---|---|
| results/a1_frozen_config.json | b50b664ccaeb4b21 | 2eb1db128c | True |
| results/a1_frozen_config_v3.json | 2254640cec247ae9 | 1eebaa8d07 | True |
| results/a2_frozen_config_v1.json | 99d0d052a4211a35 | ece3788e6a | True |
| results/day4_estimators.json | 71a4d44e2de68020 | ed3ffd1f92 | True |
| results/day4_hypotheses.md | 623dd83fc86d9233 | 6d241ea373 | True |

Working copies on this machine use CRLF line endings (`core.autocrlf`); the hashes above are of the LF-normalised content, which equals the committed blob. No earlier results file, frozen configuration or branch was changed.

## Raw outputs

| file | rows | sha256 (first 16) |
|---|---|---|
| results/day4_eval/networkx/day4_eval_metrics.csv | 6300 | a17764114e97bc7f |
| results/day4_eval/networkx/day4_fa_sweep_metrics.csv | 750 | e1dff144cd4a0ec1 |
| results/day4_eval/ortools/day4_eval_metrics.csv | 6300 | fb1c9cfe8772f912 |
| results/day4_eval/ortools/day4_fa_sweep_metrics.csv | 750 | d8b3f7aa45aeb90a |

Rows differ between backends only in solver-dependent policies (see `day4_backend_comparison.md`), so the two evaluation files are expected to have different hashes.

