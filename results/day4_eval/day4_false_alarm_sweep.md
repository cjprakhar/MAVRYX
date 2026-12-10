# Day 4 false-alarm sweep report

Written for: the team, to see what false warnings cost A2.

Design: lead 5, the **clean** preset (at rate 0.1 the sweep reproduces the evaluation's A2 clean lead 5 exactly), estimator re-fitted for each rate, false-alarm rates 0, 0.1, 0.5, 1.5 and 3.0 per zone per 100 steps, 150 cells (5 scenarios x seeds 0-29), 750 runs per backend. The run is labelled **EXPLORATORY** in its metadata. In the sweep one estimator is refitted per false-alarm rate, so the estimator knows the rate it is being tested at; this is a different question from a fixed estimator meeting unexpected false alarms.

Sign convention: `diff = reference - A2` in unmet requests including pending, per run (lower is better), so a POSITIVE difference means A2 has fewer unmet requests. Intervals are 95 % paired percentile bootstrap (5000 resamples, seed 2026, 30 paired seeds). WIN = interval entirely above 0, LOSS = entirely below 0, otherwise tie. POOLED_4_SHOCK = per seed, the mean over TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS and SHOCK_PLUS_DRIFT.

## networkx (primary backend)

Reference A1 (no warning): pooled shock unmet 22.67; NO_SHOCK unmet 0.47, repositioning trips 0.20.

| false alarms / zone / 100 steps | pooled shock unmet | NO_SHOCK unmet | NO_SHOCK repositioning trips | NO_SHOCK unnecessary moves |
|---|---|---|---|---|
| 0.00 | 20.90 | 0.40 | 0.73 | 0.73 |
| 0.10 | 21.38 | 0.73 | 12.60 | 12.60 |
| 0.50 | 22.27 | 0.33 | 45.80 | 45.80 |
| 1.50 | 23.28 | 0.73 | 60.40 | 60.40 |
| 3.00 | 22.59 | 0.27 | 33.20 | 33.20 |

### A2 against A1 by scenario and rate

| scenario | rate | A2 unmet | A1 unmet | A1 - A2 | verdict | extra moves vs A1 |
|---|---|---|---|---|---|---|
| TUNING | 0.00 | 17.00 | 17.57 | +0.57 [-0.73, +1.87] | tie | 10.20 |
| TUNING | 0.10 | 17.57 | 17.57 | +0.00 [-1.27, +1.30] | tie | 18.70 |
| TUNING | 0.50 | 18.10 | 17.57 | -0.53 [-1.57, +0.53] | tie | 41.83 |
| TUNING | 1.50 | 19.77 | 17.57 | -2.20 [-3.20, -1.17] | LOSS | 52.37 |
| TUNING | 3.00 | 18.17 | 17.57 | -0.60 [-1.83, +0.63] | tie | 30.17 |
| LARGER_SPIKE | 0.00 | 34.80 | 40.37 | +5.57 [+3.23, +7.97] | WIN | 7.40 |
| LARGER_SPIKE | 0.10 | 35.60 | 40.37 | +4.77 [+2.70, +6.93] | WIN | 16.17 |
| LARGER_SPIKE | 0.50 | 38.20 | 40.37 | +2.17 [+0.13, +4.40] | WIN | 40.20 |
| LARGER_SPIKE | 1.50 | 39.87 | 40.37 | +0.50 [-1.93, +3.07] | tie | 53.77 |
| LARGER_SPIKE | 3.00 | 40.03 | 40.37 | +0.33 [-1.57, +2.33] | tie | 30.30 |
| MULTI_ZONE_SIMULTANEOUS | 0.00 | 14.73 | 15.30 | +0.57 [-0.83, +1.80] | tie | 10.47 |
| MULTI_ZONE_SIMULTANEOUS | 0.10 | 15.13 | 15.30 | +0.17 [-1.33, +1.57] | tie | 18.70 |
| MULTI_ZONE_SIMULTANEOUS | 0.50 | 14.90 | 15.30 | +0.40 [-0.87, +1.63] | tie | 42.50 |
| MULTI_ZONE_SIMULTANEOUS | 1.50 | 14.33 | 15.30 | +0.97 [-0.43, +2.60] | tie | 53.43 |
| MULTI_ZONE_SIMULTANEOUS | 3.00 | 14.30 | 15.30 | +1.00 [-0.50, +2.47] | tie | 30.20 |
| SHOCK_PLUS_DRIFT | 0.00 | 17.07 | 17.43 | +0.37 [-1.10, +1.93] | tie | 6.83 |
| SHOCK_PLUS_DRIFT | 0.10 | 17.23 | 17.43 | +0.20 [-1.13, +1.60] | tie | 15.10 |
| SHOCK_PLUS_DRIFT | 0.50 | 17.90 | 17.43 | -0.47 [-1.67, +0.80] | tie | 37.23 |
| SHOCK_PLUS_DRIFT | 1.50 | 19.17 | 17.43 | -1.73 [-3.63, +0.23] | tie | 47.70 |
| SHOCK_PLUS_DRIFT | 3.00 | 17.87 | 17.43 | -0.43 [-2.00, +1.20] | tie | 26.70 |
| NO_SHOCK | 0.00 | 0.40 | 0.47 | +0.07 [+0.00, +0.17] | tie | 0.53 |
| NO_SHOCK | 0.10 | 0.73 | 0.47 | -0.27 [-0.70, +0.03] | tie | 12.40 |
| NO_SHOCK | 0.50 | 0.33 | 0.47 | +0.13 [-0.13, +0.43] | tie | 45.60 |
| NO_SHOCK | 1.50 | 0.73 | 0.47 | -0.27 [-0.70, +0.13] | tie | 60.20 |
| NO_SHOCK | 3.00 | 0.27 | 0.47 | +0.20 [-0.17, +0.60] | tie | 33.00 |

### H2 as preregistered

| id | test | result | outcome |
|---|---|---|---|
| H2a | NO_SHOCK reposition trips, rate 3.0 - rate 0.0 | +32.47 [+28.60, +36.47] | holds |
| H2b | pooled shock-scenario unmet, rate 3.0 - rate 0.0 | +1.69 [+0.78, +2.57] | holds |
| H2 | H2a and H2b together |  | supported |

### Cost of false alarms on NO_SHOCK across the full presets and leads (evaluation run)

`extra_*` = the warned policy minus its unwarned base on NO_SHOCK (A2 - A1, Nominal_warn - NominalPlanner, RiskHeuristic - A0_none), 30 seeds, 95 % interval.

| preset | lead | policy | base | extra unmet | lo | hi | extra moves | moves lo | moves hi |
|---|---|---|---|---|---|---|---|---|---|
| clean | 2 | A2 | A1 | 0.07 | -0.13 | 0.33 | 10.33 | 7.17 | 13.60 |
| clean | 2 | Nominal_warn | NominalPlanner | 0.33 | 0.07 | 0.63 | 12.63 | 8.63 | 16.77 |
| clean | 2 | RiskHeuristic | A0_none | -0.03 | -0.10 | 0.00 | 0.53 | 0.23 | 0.87 |
| clean | 5 | A2 | A1 | 0.27 | -0.03 | 0.70 | 12.40 | 8.57 | 16.43 |
| clean | 5 | Nominal_warn | NominalPlanner | 0.53 | 0.17 | 0.97 | 14.20 | 9.73 | 18.83 |
| clean | 5 | RiskHeuristic | A0_none | -0.03 | -0.10 | 0.00 | 0.77 | 0.37 | 1.23 |
| clean | 10 | A2 | A1 | 0.17 | -0.03 | 0.40 | 12.00 | 8.03 | 16.23 |
| clean | 10 | Nominal_warn | NominalPlanner | 0.27 | 0.03 | 0.57 | 14.47 | 9.93 | 19.30 |
| clean | 10 | RiskHeuristic | A0_none | 0.00 | -0.10 | 0.10 | 1.40 | 0.73 | 2.17 |
| moderate | 2 | A2 | A1 | -0.30 | -0.67 | -0.03 | 14.60 | 11.77 | 17.57 |
| moderate | 2 | Nominal_warn | NominalPlanner | 0.10 | -0.03 | 0.30 | 14.30 | 12.20 | 16.43 |
| moderate | 2 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.10 |
| moderate | 5 | A2 | A1 | 0.03 | -0.27 | 0.30 | 34.33 | 30.30 | 38.80 |
| moderate | 5 | Nominal_warn | NominalPlanner | 0.40 | 0.17 | 0.70 | 32.63 | 28.57 | 37.07 |
| moderate | 5 | RiskHeuristic | A0_none | -0.03 | -0.10 | 0.00 | 0.47 | 0.23 | 0.73 |
| moderate | 10 | A2 | A1 | 0.00 | -0.37 | 0.43 | 38.97 | 34.50 | 43.87 |
| moderate | 10 | Nominal_warn | NominalPlanner | 0.10 | -0.03 | 0.23 | 36.27 | 31.63 | 41.07 |
| moderate | 10 | RiskHeuristic | A0_none | 0.07 | 0.00 | 0.20 | 0.17 | 0.00 | 0.37 |
| poor | 2 | A2 | A1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 2 | Nominal_warn | NominalPlanner | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 2 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 5 | A2 | A1 | -0.13 | -0.50 | 0.17 | 8.37 | 6.43 | 10.37 |
| poor | 5 | Nominal_warn | NominalPlanner | 0.07 | 0.00 | 0.17 | 6.83 | 5.23 | 8.53 |
| poor | 5 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 10 | A2 | A1 | -0.20 | -0.43 | 0.00 | 13.47 | 11.47 | 15.50 |
| poor | 10 | Nominal_warn | NominalPlanner | 0.07 | -0.07 | 0.20 | 13.23 | 10.97 | 15.53 |
| poor | 10 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

## ortools (sensitivity run)

Reference A1 (no warning): pooled shock unmet 22.69; NO_SHOCK unmet 0.47, repositioning trips 0.20.

| false alarms / zone / 100 steps | pooled shock unmet | NO_SHOCK unmet | NO_SHOCK repositioning trips | NO_SHOCK unnecessary moves |
|---|---|---|---|---|
| 0.00 | 21.15 | 0.43 | 0.67 | 0.67 |
| 0.10 | 21.32 | 0.67 | 12.67 | 12.67 |
| 0.50 | 22.02 | 0.47 | 43.67 | 43.67 |
| 1.50 | 22.41 | 0.40 | 57.57 | 57.57 |
| 3.00 | 22.50 | 0.23 | 32.03 | 32.03 |

### A2 against A1 by scenario and rate

| scenario | rate | A2 unmet | A1 unmet | A1 - A2 | verdict | extra moves vs A1 |
|---|---|---|---|---|---|---|
| TUNING | 0.00 | 16.97 | 17.70 | +0.73 [-0.67, +2.23] | tie | 9.83 |
| TUNING | 0.10 | 17.60 | 17.70 | +0.10 [-1.20, +1.40] | tie | 18.30 |
| TUNING | 0.50 | 17.77 | 17.70 | -0.07 [-1.40, +1.27] | tie | 39.97 |
| TUNING | 1.50 | 18.13 | 17.70 | -0.43 [-1.47, +0.63] | tie | 50.73 |
| TUNING | 3.00 | 18.20 | 17.70 | -0.50 [-1.80, +0.80] | tie | 27.30 |
| LARGER_SPIKE | 0.00 | 36.00 | 40.37 | +4.37 [+2.13, +6.67] | WIN | 7.17 |
| LARGER_SPIKE | 0.10 | 35.43 | 40.37 | +4.93 [+2.40, +7.57] | WIN | 15.90 |
| LARGER_SPIKE | 0.50 | 38.50 | 40.37 | +1.87 [-0.27, +4.03] | tie | 38.03 |
| LARGER_SPIKE | 1.50 | 39.13 | 40.37 | +1.23 [-0.70, +3.37] | tie | 50.60 |
| LARGER_SPIKE | 3.00 | 39.37 | 40.37 | +1.00 [-1.00, +3.03] | tie | 28.60 |
| MULTI_ZONE_SIMULTANEOUS | 0.00 | 14.90 | 15.27 | +0.37 [-1.23, +1.93] | tie | 10.00 |
| MULTI_ZONE_SIMULTANEOUS | 0.10 | 15.10 | 15.27 | +0.17 [-1.13, +1.40] | tie | 18.13 |
| MULTI_ZONE_SIMULTANEOUS | 0.50 | 14.43 | 15.27 | +0.83 [-0.60, +2.27] | tie | 40.77 |
| MULTI_ZONE_SIMULTANEOUS | 1.50 | 14.77 | 15.27 | +0.50 [-1.07, +2.03] | tie | 51.00 |
| MULTI_ZONE_SIMULTANEOUS | 3.00 | 15.20 | 15.27 | +0.07 [-1.57, +1.67] | tie | 28.77 |
| SHOCK_PLUS_DRIFT | 0.00 | 16.73 | 17.43 | +0.70 [-0.50, +1.90] | tie | 6.47 |
| SHOCK_PLUS_DRIFT | 0.10 | 17.13 | 17.43 | +0.30 [-0.90, +1.57] | tie | 14.93 |
| SHOCK_PLUS_DRIFT | 0.50 | 17.40 | 17.43 | +0.03 [-1.40, +1.47] | tie | 35.33 |
| SHOCK_PLUS_DRIFT | 1.50 | 17.60 | 17.43 | -0.17 [-1.60, +1.23] | tie | 45.00 |
| SHOCK_PLUS_DRIFT | 3.00 | 17.23 | 17.43 | +0.20 [-0.93, +1.43] | tie | 24.57 |
| NO_SHOCK | 0.00 | 0.43 | 0.47 | +0.03 [+0.00, +0.10] | tie | 0.47 |
| NO_SHOCK | 0.10 | 0.67 | 0.47 | -0.20 [-0.63, +0.10] | tie | 12.47 |
| NO_SHOCK | 0.50 | 0.47 | 0.47 | +0.00 [-0.37, +0.37] | tie | 43.47 |
| NO_SHOCK | 1.50 | 0.40 | 0.47 | +0.07 [-0.33, +0.47] | tie | 57.37 |
| NO_SHOCK | 3.00 | 0.23 | 0.47 | +0.23 [-0.10, +0.63] | tie | 31.83 |

### H2 as preregistered

| id | test | result | outcome |
|---|---|---|---|
| H2a | NO_SHOCK reposition trips, rate 3.0 - rate 0.0 | +31.37 [+27.53, +35.37] | holds |
| H2b | pooled shock-scenario unmet, rate 3.0 - rate 0.0 | +1.35 [+0.54, +2.16] | holds |
| H2 | H2a and H2b together |  | supported |

### Cost of false alarms on NO_SHOCK across the full presets and leads (evaluation run)

`extra_*` = the warned policy minus its unwarned base on NO_SHOCK (A2 - A1, Nominal_warn - NominalPlanner, RiskHeuristic - A0_none), 30 seeds, 95 % interval.

| preset | lead | policy | base | extra unmet | lo | hi | extra moves | moves lo | moves hi |
|---|---|---|---|---|---|---|---|---|---|
| clean | 2 | A2 | A1 | 0.00 | -0.20 | 0.27 | 9.80 | 6.73 | 13.00 |
| clean | 2 | Nominal_warn | NominalPlanner | 0.17 | -0.07 | 0.47 | 11.80 | 8.27 | 15.40 |
| clean | 2 | RiskHeuristic | A0_none | -0.03 | -0.10 | 0.00 | 0.53 | 0.23 | 0.87 |
| clean | 5 | A2 | A1 | 0.20 | -0.10 | 0.63 | 12.47 | 8.63 | 16.50 |
| clean | 5 | Nominal_warn | NominalPlanner | 0.63 | 0.13 | 1.30 | 14.13 | 9.90 | 18.40 |
| clean | 5 | RiskHeuristic | A0_none | -0.03 | -0.10 | 0.00 | 0.77 | 0.37 | 1.23 |
| clean | 10 | A2 | A1 | 0.13 | -0.03 | 0.37 | 11.53 | 7.73 | 15.63 |
| clean | 10 | Nominal_warn | NominalPlanner | 0.30 | 0.07 | 0.60 | 14.23 | 9.90 | 18.70 |
| clean | 10 | RiskHeuristic | A0_none | 0.00 | -0.10 | 0.10 | 1.40 | 0.73 | 2.17 |
| moderate | 2 | A2 | A1 | -0.27 | -0.57 | 0.00 | 13.10 | 10.77 | 15.60 |
| moderate | 2 | Nominal_warn | NominalPlanner | 0.13 | -0.07 | 0.33 | 12.63 | 10.47 | 14.90 |
| moderate | 2 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.10 |
| moderate | 5 | A2 | A1 | 0.03 | -0.23 | 0.30 | 33.23 | 28.93 | 37.90 |
| moderate | 5 | Nominal_warn | NominalPlanner | 0.33 | 0.03 | 0.70 | 31.70 | 27.30 | 36.43 |
| moderate | 5 | RiskHeuristic | A0_none | -0.03 | -0.10 | 0.00 | 0.47 | 0.23 | 0.73 |
| moderate | 10 | A2 | A1 | 0.03 | -0.33 | 0.47 | 37.70 | 33.57 | 42.03 |
| moderate | 10 | Nominal_warn | NominalPlanner | 0.07 | -0.13 | 0.27 | 34.73 | 30.67 | 39.17 |
| moderate | 10 | RiskHeuristic | A0_none | 0.07 | 0.00 | 0.20 | 0.17 | 0.00 | 0.37 |
| poor | 2 | A2 | A1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 2 | Nominal_warn | NominalPlanner | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 2 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 5 | A2 | A1 | -0.20 | -0.53 | 0.03 | 7.70 | 5.93 | 9.57 |
| poor | 5 | Nominal_warn | NominalPlanner | 0.10 | -0.10 | 0.37 | 6.07 | 4.30 | 7.90 |
| poor | 5 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| poor | 10 | A2 | A1 | -0.17 | -0.37 | 0.00 | 12.47 | 10.40 | 14.67 |
| poor | 10 | Nominal_warn | NominalPlanner | 0.00 | -0.13 | 0.13 | 11.93 | 9.77 | 14.27 |
| poor | 10 | RiskHeuristic | A0_none | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

## Reading

* **Moves: a clear cost.** Raising false alarms from 0 to 3.0 adds about 30 repositioning trips per NO_SHOCK run on both backends, interval far above 0 (H2a holds).
* **The move count is not monotone in the rate.** NO_SHOCK trips peak at rate 1.5 on NetworkX (60.4) and 1.5 on OR-Tools (57.6), against 33.2 and 32.0 at 3.0; the estimator is refitted per rate and learns to discount a noisy signal. The preregistered comparison (3.0 against 0.0) therefore understates the worst case. Do not read the five points as a dose-response curve.
* **Unmet requests: a small cost in the pooled shock scenarios** (H2b holds on both backends; about 1.4 to 1.7 more unmet per run, 3.0 against 0.0). On NO_SHOCK the unmet differences are ties in every sweep row.
* **A2 against A1 by scenario.** LARGER_SPIKE is the scenario where A2 beats A1 at low rates (WIN at rates 0.0, 0.1, 0.5 on NetworkX; 0.0, 0.1 on OR-Tools); the advantage is gone at higher rates. The only LOSS against A1 in the sweep is networkx: TUNING at rate 1.5; ortools: none.
* The sweep is labelled EXPLORATORY and is not corrected for multiplicity.

