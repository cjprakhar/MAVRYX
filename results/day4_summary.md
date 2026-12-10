# MAVRYX Day 4 - results summary

Work in progress: sections are added stage by stage.

## Stage 0 - the two full-Oracle numbers for TUNING (12.7 vs 14.97)

They are measured on **different seed sets**. Both use the current TUNING scenario (SPIKE E x6 steps 80-129, RAMP C 1->3 from step 100), horizon 200.

| value | file | seeds | Oracle move cost | solver | code |
|---|---|---|---|---|---|
| 12.67 ("12.7") | `results/headroom.csv` | evaluation 0-29 | 0.03 (class default then) | not recorded | commit 6272348 (Stage A) |
| 12.50 | `results/day2_metrics.csv`, `day2_metrics_rerun_ortools.csv`, `day3_combined_7scen.csv` | evaluation 0-29 | 0.1 (frozen) | OR-Tools 9.15 | commit 5672aa2 (rerun) |
| 14.97 | `results/diag_current_rate_tuningseeds.csv` (quoted in `day3_summary.md`) | tuning 1000-1029 | 0.1 | OR-Tools 9.15 | commit 54b32f3 |

* **Main cause (12.x vs 14.97): the seeds.** A0 also differs between the two sets (20.60 on 0-29, 22.93 on 1000-1029). Re-run today with networkx: Oracle 12.97 on 0-29 and 15.17 on 1000-1029.
* **Correct value for the paired evaluation:** the one from the same seeds, backend and run as the policies it is compared with. For Days 2-3 that is **12.50**. The 19.90 vs 20.47 vs 14.97 comparison is internally consistent (all tuning seeds) but is a tuning-seed diagnostic, not an evaluation result.
* **12.67 vs 12.50:** `headroom.csv` predates the frozen Oracle move cost and did not record a solver. Re-running the committed Stage A code today (networkx) gives 12.97, not 12.67, so **12.67 could not be reproduced**. A solver tie-breaking difference (OR-Tools vs networkx) is the likely reason but could not be verified, because OR-Tools is blocked on this machine today. `headroom.csv` was only used to check scenario headroom; no paired result depends on it.
* **On the "~90% is anticipation" wording of Day 3:** (20.47 - 19.90) / (20.47 - 14.97) = 10% is what knowing the current rate recovers. The other 90% is **not** all anticipation: the full Oracle also knows the realised Poisson counts, including in zones and steps with no shock. Day 4 treats "how much of the headroom can imperfect warning recover" as an open question.

## Environment for all Day-4 numbers

OR-Tools import is blocked by the Windows Application Control policy today (`DLL load failed while importing min_cost_flow`). **All Day-4 runs request `backend=networkx` explicitly** (`MAVRYX_BACKEND=networkx`), and every comparator is re-run on it, so Day-4 comparisons are internally paired. Day-4 numbers for NominalPlanner and the Oracle are therefore **not** cell-for-cell comparable with Days 2-3 (see `day3_summary.md` section 1). Python 3.12.10, numpy 2.5.2, networkx 3.6.1, matplotlib 3.11.2. Each new results file has a `.meta.json` sidecar.

Baseline test run before any change: **148 passed, 1 skipped**.


## Day 4 evaluation: completed (full design, both backends)

Written for: the team. Details and per-test tables are in the five reports in `results/day4_eval/`; raw outputs, logs and scripts are there too.

**Completion.** `run_eval.py networkx` then `ortools`, both exit 0: 150 cells x 42 runs (6300 rows) and 150 sweep cells (750 rows) per backend, no missing, failed or duplicated cell, no solver fallback, no cross-backend overwrite. All integrity checks pass (`analyze.py`), and a separate recomputation from the raw CSVs agrees with every figure.

**Preregistered tests** (`results/day4_hypotheses.md`; primary backend NetworkX, OR-Tools as sensitivity; same verdicts on both). Differences are reference minus A2 in unmet requests per run (H1: A1 - A2, H3: Nominal_warn - A2), so positive favours A2; H2 differences are rate 3.0 minus rate 0.0:

| id | outcome | NetworkX | OR-Tools |
|---|---|---|---|
| H1 A2 beats A1 (POOLED, moderate, lead 5) | **inconclusive** | +0.42 [-0.54, +1.39] | -0.11 [-1.07, +0.84] |
| H2 false alarms cost | **supported** (a and b) | trips +32.5, unmet +1.69 | trips +31.4, unmet +1.35 |
| H3 A2 beats Nominal_warn | **inconclusive** | +0.28 [-0.58, +1.14] | -0.13 [-1.01, +0.69] |
| H4 no gain at lead 0 | **supported** (identical runs) | 0.00 | 0.00 |

**What the data say.**
* Pooled over the four shock scenarios (unmet per run, NetworkX / OR-Tools): A0 24.54 / 24.54, A0_none 22.42 / 22.42, A1 22.67 / 22.69, NominalPlanner 21.45 / 21.89, A2 clean lead 5 21.38 / 21.32, A2 moderate lead 5 22.24 / 22.80, Oracle 16.61 / 16.67.
* Pooled over the four shock scenarios, A2 beats A1 (WIN) only with the *clean* warning preset (leads 2, 5, 10); moderate and poor presets are ties at every lead. The preregistered primary cell used the moderate preset, so H1 is inconclusive; the clean-preset WINs are uncorrected for multiplicity and descriptive.
* The nominal planner, with no warning at all, already scores better than A1 pooled (interval excludes 0 on both backends), and A2 never beats Nominal_warn pooled: the data do not show that calibrated uncertainty adds value over the nominal forecast here (H3).
* False alarms cost vehicle moves clearly (about 30 extra trips per NO_SHOCK run at rate 3.0) and unmet requests slightly in shock scenarios.
* Even the best A2 setting is far from the Oracle (about 21.3 to 21.4 against 16.6 to 16.7 unmet pooled).
* No claim of general superiority of A1 or A2 is supported.

**Oracle 12.50 (open question from Stage 0).** On TUNING, seeds 0-29, the Day-4 OR-Tools Oracle is exactly 12.50 (NetworkX 12.97): same scenario, seeds, backend and frozen move cost as the Day 2-3 file, so 12.50 is the comparable value. OR-Tools Day-4 runs of A0, A0_none, A1, A1_cd, NominalPlanner and Oracle equal the stored Day 2-3 results run for run (120 of 120 cells each).

**Reports** (all in `results/day4_eval/`): `day4_lead_time_table.md`, `day4_backend_comparison.md`, `day4_false_alarm_sweep.md`, `day4_hypothesis_evaluation.md`, `day4_reproducibility_report.md`. Tables as CSV are in `results/day4_eval/networkx/` and `results/day4_eval/ortools/`.

**Kept separate.** The Day 2 horizon-1 ablation (`results/day2_a1_vs_h1.csv`) is a different experiment and is reported only as its own section in `day4_hypothesis_evaluation.md`, not mixed with any Day-4 test.
