# The five TUNING Oracle values: reconciliation (Step 7, 8 December 2026)

Five different "Oracle on TUNING" values appear in the repository. All five are correct for what they measure.
They differ in **seed set**, **solver backend** and **Oracle move cost**. Each mean below was recomputed in
Step 7 from the stored per-run file named (Oracle rows, scenario TUNING, `unmet_including_pending`, mean over
30 runs). For 12.67, `headroom.csv` stores only the mean.

The Oracle is the clairvoyant benchmark (`Oracle`): it sees the realised future demand of the run, including the
Poisson noise. It is a heuristic planner, not a guaranteed lower bound per seed. Same TUNING scenario in all
rows: SPIKE E ×6 steps 80-129, RAMP C 1→3 from step 100, horizon 200, 8 zones, 20 ambulances.

| Value | Source file (recomputed in Step 7) | Solver | Seeds | Oracle move cost | Belongs to | Comparable with the paired Days 2-3 and Day 4 tables? |
|---|---|---|---|---|---|---|
| **12.50** | `results/day2_metrics_rerun_ortools.csv`, `results/day3_combined_7scen.csv` (solver column: `ortools 9.15.6755`); `results/day2_metrics.csv` (no solver column; identical in all 2,100 cells to the OR-Tools re-run, README Day 3 stage 1); `results/day4_eval/ortools/day4_eval_metrics.csv` (`ortools 9.15.6755`) | OR-Tools 9.15.6755 | evaluation 0-29 | 0.1 (frozen) | The Oracle reference policy of the Day 2, Day 3 and Day 4 (OR-Tools) evaluations | **Yes.** Same seeds, backend and run as the OR-Tools policy numbers. The Day 4 OR-Tools run reproduces it exactly (120 of 120 cells identical, `results/day4_eval/day4_backend_comparison.md`). |
| **12.97** (12.9667) | `results/day4_eval/networkx/day4_eval_metrics.csv` (`networkx 3.6.1`) | NetworkX 3.6.1 | evaluation 0-29 | 0.1 | The Oracle reference of the Day 4 evaluation on its **primary** backend | **Only with NetworkX numbers** (the Day 4 NetworkX tables). Not with the Days 2-3 tables, which are OR-Tools. Differs from 12.50 only through solver tie-breaking between equally good plans. |
| **12.67** (12.6667) | `results/headroom.csv` (written by `headroom.py`, commit 6272348, 29 Nov 2026, Day 2 Stage A) | **not recorded** | evaluation 0-29 | 0.03 (the class default before the move cost was frozen) | Day 2 Stage A check that each scenario has headroom, before the Oracle was frozen | **No.** Different move cost, solver unknown, **not reproducible**: re-running the Stage A code gives 12.97 with NetworkX (`results/day4_summary.md:17`). The whole file is superseded, not only TUNING: e.g. LARGER_SPIKE Oracle 30.73 there vs 31.63 in the evaluation, SHOCK_PLUS_DRIFT 10.67 vs 10.50. |
| **14.97** (14.9667) | `results/diag_current_rate_tuningseeds.csv` (`ortools 9.15.6755`) | OR-Tools 9.15.6755 | **tuning 1000-1029** | 0.1 | The full Oracle in the Day 3 current-rate diagnostic (`diag_current_rate.py`), next to A0 22.93, A0_none 20.47, A1 20.37, NominalPlanner 20.30 and the current-rate Oracles 19.90 / 20.00 / 19.90 / 20.63 (move cost 0.05 / 0.1 / 0.25 / 0.5) | **No.** Different seed set: A0 is also different there (22.93 vs 20.60 on 0-29). It is comparable only with the other rows of the same diagnostic file. |
| **15.17** (15.167) | `results/a2_frozen_config_v1.json` → `tuning_seed_unmet.Oracle` (`solver_backend: networkx`) | NetworkX 3.6.1 | **tuning 1000-1029** | 0.1 | The tuning context in which A2's parameters were frozen (next to A0_none 20.467, A1 20.3, NominalPlanner 21.167, A2 19.533 recorded / 19.467 reproduced, Nominal_warn 19.8) | **No.** Tuning seeds and NetworkX. Comparable only with the other values in that JSON or `results/day4_tuning_log.csv`. |

## Which value to quote

| Purpose | Quote | Never use instead |
|---|---|---|
| Oracle headroom on TUNING in the paired evaluation (OR-Tools, seeds 0-29; Days 2-3 tables, Day 4 OR-Tools sensitivity tables) | **12.50** (headroom = (20.60 − 12.50) / 20.60 = 39.3% of A0) | 12.67, 14.97, 15.17 |
| The same on NetworkX (Day 4 primary-backend tables) | **12.97** | 12.50 next to NetworkX policy numbers |
| The Day 3 current-rate diagnostic (tuning seeds 1000-1029, OR-Tools) | **14.97**, always quoted with A0_none 20.47 and the current-rate Oracle 20.00 at move cost 0.1 (19.90 is the best of four move costs) and with the seed set named | 12.50 (different seeds) |
| A2 tuning context (tuning seeds, NetworkX) | 15.17, with "tuning seeds, NetworkX, no confidence interval" | – |
| Anything | – | **12.67: do not quote** (superseded and not reproducible). |

Two rules that prevent a recurrence:
1. An Oracle value is only quoted next to policy numbers from the **same file**, which means the same seeds, backend and run.
2. Every Oracle value is labelled with its seed set and backend.

The values are also in `results/final_numbers.json` → `oracle_headroom` and `day3.tuning_oracle_reconciliation`, and
`results/final_tables.md` §2-3.
