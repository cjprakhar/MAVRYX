# Day 4 hypothesis evaluation

Written for: the team and reviewers, to see which preregistered claims survived.

Source of the hypotheses and criteria: `results/day4_hypotheses.md` (commit 0e54504). **Provenance caveat from that file:** it was written on 6 December 2026, after the A2 parameters were frozen and before any evaluation-seed outcome of A2, Nominal_warn or RiskHeuristic existed, by the AI assistant at the project owner's request; it is not a Day-4-era document. Nothing was retuned after the results arrived.

Sign convention: `diff = reference - A2` in unmet requests including pending, per run (lower is better), so a POSITIVE difference means A2 has fewer unmet requests. Intervals are 95 % paired percentile bootstrap (5000 resamples, seed 2026, 30 paired seeds). WIN = interval entirely above 0, LOSS = entirely below 0, otherwise tie. POOLED_4_SHOCK = per seed, the mean over TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS and SHOCK_PLUS_DRIFT.

Primary backend NetworkX; OR-Tools is the sensitivity run. Outcome wording: *supported* = the preregistered support rule was met; *contradicted* = the contradiction rule was met; *inconclusive* = neither (interval includes 0). The analysis tables call an inconclusive result `not supported`.

## Summary

| id | claim | primary-cell result (networkx) | ortools | outcome |
|---|---|---|---|---|
| H1 | Advance warning helps: A2 beats A1 | +0.42 [-0.54, +1.39] | -0.11 [-1.07, +0.84] | **Inconclusive** (not supported) |
| H2 | False alarms have a cost | trips +32.47 [+28.60, +36.47]; unmet +1.69 [+0.78, +2.57] | trips +31.37 [+27.53, +35.37]; unmet +1.35 [+0.54, +2.16] | **Supported** (both parts) |
| H3 | Uncertainty-aware bidding adds to the warning: A2 beats Nominal_warn | +0.28 [-0.58, +1.14] | -0.13 [-1.01, +0.69] | **Inconclusive** (not supported) |
| H4 | No gain without lead time (sanity and leak check) | difference exactly 0.00 in all three presets | difference exactly 0.00 in all three presets | **Supported** |

## H1: advance warning helps

* **Original hypothesis.** A2 has fewer unmet requests than A1.
* **Preregistered criterion.** Supported if A2 against A1 is a WIN in POOLED, moderate preset, lead 5; contradicted if it is a LOSS.
* **Observed.** NetworkX: A2 22.24, A1 22.67, A1 - A2 = +0.42 [-0.54, +1.39]. OR-Tools: A2 22.80, A1 22.69, A1 - A2 = -0.11 [-1.07, +0.84] (A2 is *worse* than A1 on that backend, not significantly).
* **Result: inconclusive.** The interval contains 0 on both backends, so neither rule is met.
* **What the other cells say.** With the *clean* estimator A2 is a WIN against A1 at leads 2, 5 and 10 on both backends (see `day4_lead_time_table.md`), but moderate and poor presets are ties at every lead. The benefit depends on the quality of the warning, and the preregistered primary cell used the less favourable preset.
* **Limits.** 30 seeds; the interval is wide (about 2 requests) compared with the effect (0 to 1.4); the scenarios and the warning model are synthetic and were designed by the project; the clean/moderate/poor presets are assumed noise levels, not measured ones; 12 settings were examined and the clean-preset WINs are not corrected for multiplicity, so they are descriptive.

## H2: false alarms have a cost

* **Original hypothesis.** False alarms have a cost (sweep at lead 5, rates 0, 0.1, 0.5, 1.5, 3.0 per zone per 100 steps).
* **Preregistered criterion.** Supported if (a) on NO_SHOCK A2 makes more repositioning trips at rate 3.0 than at 0.0 (interval above 0) **and** (b) pooled over the shock scenarios A2 has more unmet at 3.0 than at 0.0 (interval above 0); contradicted if both intervals are below 0; partly supported if exactly one holds.
* **Observed.** (a) NetworkX +32.47 [+28.60, +36.47] trips, OR-Tools +31.37 [+27.53, +35.37]. (b) NetworkX +1.69 [+0.78, +2.57] unmet, OR-Tools +1.35 [+0.54, +2.16].
* **Result: supported on both backends.**
* **Limits.** Exploratory sweep with one refitted estimator per rate (the estimator knows the rate), a single lead (5), five rates, non-monotone response (see `day4_false_alarm_sweep.md`). Part (b) is a small effect (1.4 to 1.7 requests on about 22) whose interval lower bound is 0.5 to 0.8. On NO_SHOCK, the unmet requests themselves do not change significantly: the demonstrated cost there is in vehicle moves.

## H3: uncertainty-aware bidding adds to the warning

* **Original hypothesis.** A2 (warning + calibrated quantile bids) has fewer unmet requests than Nominal_warn (same warning, Poisson recent-rate forecast).
* **Preregistered criterion.** WIN in the primary cell = supported; LOSS = contradicted.
* **Observed.** NetworkX: Nominal_warn 22.52, A2 22.24, Nominal_warn - A2 = +0.28 [-0.58, +1.14]. OR-Tools: Nominal_warn 22.67, A2 22.80, -0.13 [-1.01, +0.69].
* **Result: inconclusive.** Not a WIN, not a LOSS, on either backend.
* **What the other cells say.** Against Nominal_warn A2 has no pooled WIN at any lead. At lead 0 (no warning) A2 = A1 is a LOSS against the nominal planner on both backends (Nominal_warn - A2 -1.22 [-2.06, -0.39] NetworkX; -0.80 [-1.53, -0.10] OR-Tools), i.e. the **nominal planner without any warning already beats A1 pooled**. The data give no support for the claim that calibrated uncertainty adds value over the nominal forecast in these scenarios.
* **Limits.** As H1; additionally the nominal planner and A1 differ in several ways at once (forecast model, bids), so a difference could not be attributed to one component even if it had been significant.

## H4: no gain without lead time

* **Original hypothesis.** At lead 0, A2 does not beat A1.
* **Preregistered criterion.** Supported if A2 against A1 is not a WIN in POOLED lead 0 for all three presets; contradicted if it is a WIN for any.
* **Observed.** Difference 0.00 [0.00, 0.00] in all three presets on both backends: the A2 and A1 runs are identical, run for run.
* **Result: supported.** This is a sanity and leak check rather than evidence about warnings: at lead 0 the warning arrives with the shock, so the policy cannot differ. It rules out information leaking from the warning pipeline into A2 at lead 0.
* **Limits.** The check is designed to pass if the code is correct; passing says nothing about performance.

## All comparisons, not only the favourable ones

Counts of WIN / tie / LOSS for A2 against each reference over the 12 preset x lead settings in each group (shock scenarios = 4 scenarios x 12 = 48 settings; NO_SHOCK = 12):

**networkx**

| reference | group | WIN | tie | LOSS |
|---|---|---|---|---|
| A0_none | NO_SHOCK | 1 | 11 | 0 |
| A0_none | shock scenarios | 2 | 42 | 4 |
| A1 | NO_SHOCK | 1 | 11 | 0 |
| A1 | shock scenarios | 3 | 45 | 0 |
| A1_cd | NO_SHOCK | 1 | 11 | 0 |
| A1_cd | shock scenarios | 3 | 45 | 0 |
| NominalPlanner | NO_SHOCK | 0 | 12 | 0 |
| NominalPlanner | shock scenarios | 0 | 39 | 9 |
| Nominal_warn | NO_SHOCK | 0 | 12 | 0 |
| Nominal_warn | shock scenarios | 1 | 43 | 4 |

**ortools**

| reference | group | WIN | tie | LOSS |
|---|---|---|---|---|
| A0_none | NO_SHOCK | 0 | 12 | 0 |
| A0_none | shock scenarios | 2 | 42 | 4 |
| A1 | NO_SHOCK | 0 | 12 | 0 |
| A1 | shock scenarios | 3 | 44 | 1 |
| A1_cd | NO_SHOCK | 0 | 12 | 0 |
| A1_cd | shock scenarios | 3 | 45 | 0 |
| NominalPlanner | NO_SHOCK | 0 | 12 | 0 |
| NominalPlanner | shock scenarios | 1 | 46 | 1 |
| Nominal_warn | NO_SHOCK | 1 | 11 | 0 |
| Nominal_warn | shock scenarios | 1 | 47 | 0 |

Base policies on the pooled shock scenarios (unmet per run, mean of 30 paired seeds):

| policy | networkx | ortools |
|---|---|---|
| A0 | 24.54 | 24.54 |
| A0_none | 22.42 | 22.42 |
| A1 | 22.67 | 22.69 |
| A1_cd | 22.52 | 22.54 |
| NominalPlanner | 21.45 | 21.89 |
| Oracle | 16.61 | 16.67 |
| A2 clean lead 5 (best setting) | 21.38 | 21.32 |
| A2 moderate lead 5 (primary cell) | 22.24 | 22.80 |

* A2 with the clean estimator at lead 5 is the best A2 setting and closes about a fifth at most of the gap from A0_none to the Oracle (column `gap_closed_A0none_to_Oracle` in `day4_means.csv`: 0.18 and 0.19); the moderate and poor presets close under a tenth.
* Shock scenarios, 48 settings each (WIN / tie / LOSS of A2). Against **A1**: networkx 3 WIN / 45 tie / 0 LOSS; ortools 3 WIN / 44 tie / 1 LOSS. Against **A0_none** (idle units stay put): networkx 2 WIN / 42 tie / 4 LOSS; ortools 2 WIN / 42 tie / 4 LOSS. Against **NominalPlanner**: networkx 0 WIN / 39 tie / 9 LOSS; ortools 1 WIN / 46 tie / 1 LOSS. Against **Nominal_warn**: networkx 1 WIN / 43 tie / 4 LOSS; ortools 1 WIN / 47 tie / 0 LOSS.
* Neither A1 nor A2 is shown to be better than the simple unwarned baselines: A2 has LOSSes as well as WINs against A0_none, and the two backends disagree about NominalPlanner (the nominal-planner runs are the least stable between solvers, see `day4_backend_comparison.md`).
* Scenario-level WINs of A2 against A1 (leads 2, 5, 10), per backend: networkx: LARGER_SPIKE/clean/lead 5, LARGER_SPIKE/clean/lead 10, MULTI_ZONE_SIMULTANEOUS/poor/lead 10, NO_SHOCK/moderate/lead 2; ortools: LARGER_SPIKE/clean/lead 2, LARGER_SPIKE/clean/lead 5, LARGER_SPIKE/clean/lead 10. LARGER_SPIKE with the clean estimator appears on both; the others are isolated cells among 54 and should be treated as chance-compatible. No claim of general superiority is supported.

## Separate: Day 2 horizon-1 ablation (not a Day 4 result)

`results/day2_a1_vs_h1.csv` compares A1 with a horizon-1 variant of A1 on the Day 2-3 scenarios. It is a different experiment, on different policies, produced before Day 4, and is **not** pooled with or used to support any Day-4 hypothesis. Its content, unchanged (shown to two decimals):

| scenario | A1_unmet | A1_horizon1_unmet | diff (A1_horizon1 - A1) | ci_lo | ci_hi |
|---|---|---|---|---|---|
| TUNING | 17.70 | 17.97 | 0.27 | -0.30 | 0.90 |
| LARGER_SPIKE | 40.37 | 39.30 | -1.07 | -2.23 | -0.07 |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 15.20 | -0.07 | -0.47 | 0.40 |
| COLLAPSE | 11.90 | 11.90 | 0.00 | -0.53 | 0.40 |
| GRADUAL_DRIFT | 37.27 | 37.17 | -0.10 | -0.70 | 0.53 |
| SHOCK_PLUS_DRIFT | 17.43 | 17.20 | -0.23 | -0.53 | 0.03 |
| LONG_HORIZON_REPEATED | 49.17 | 48.50 | -0.67 | -1.93 | 0.67 |

