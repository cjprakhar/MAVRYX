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
