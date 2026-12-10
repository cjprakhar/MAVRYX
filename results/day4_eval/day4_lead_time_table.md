# Day 4 lead-time table

Written for: the team, to read what advance warning bought, and where.

Sign convention: `diff = reference - A2` in unmet requests including pending, per run (lower is better), so a POSITIVE difference means A2 has fewer unmet requests. Intervals are 95 % paired percentile bootstrap (5000 resamples, seed 2026, 30 paired seeds). WIN = interval entirely above 0, LOSS = entirely below 0, otherwise tie. POOLED_4_SHOCK = per seed, the mean over TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS and SHOCK_PLUS_DRIFT.

**No multiple-comparison correction is applied.** Twelve preset x lead settings, five scenario groups and two references are examined; with that many 95 % intervals, a few isolated WINs are expected by chance. Only the primary cell (POOLED, moderate, lead 5) was preregistered as a test (`results/day4_hypotheses.md`); everything here is descriptive.

## networkx (primary backend)

### Pooled over the four shock scenarios: A2 against A1 and against Nominal_warn

| preset | lead | A2 | A1 | A1 - A2 (vs A1) | vs A1 | Nominal_warn | Nominal_warn - A2 | vs Nominal_warn |
|---|---|---|---|---|---|---|---|---|
| clean | 0 | 22.67 | 22.67 | +0.00 [+0.00, +0.00] | tie | 21.45 | -1.22 [-2.06, -0.39] | LOSS |
| clean | 2 | 21.95 | 22.67 | +0.72 [+0.01, +1.44] | WIN | 21.93 | -0.02 [-0.81, +0.79] | tie |
| clean | 5 | 21.38 | 22.67 | +1.28 [+0.53, +1.98] | WIN | 21.23 | -0.15 [-0.94, +0.62] | tie |
| clean | 10 | 21.41 | 22.67 | +1.26 [+0.49, +2.01] | WIN | 21.44 | +0.03 [-0.76, +0.84] | tie |
| moderate | 0 | 22.67 | 22.67 | +0.00 [+0.00, +0.00] | tie | 21.45 | -1.22 [-2.06, -0.39] | LOSS |
| moderate | 2 | 21.98 | 22.67 | +0.68 [-0.27, +1.62] | tie | 22.32 | +0.34 [-0.52, +1.21] | tie |
| moderate | 5 | 22.24 | 22.67 | +0.42 [-0.54, +1.39] | tie | 22.52 | +0.28 [-0.58, +1.14] | tie |
| moderate | 10 | 22.19 | 22.67 | +0.47 [-0.31, +1.26] | tie | 22.11 | -0.08 [-0.83, +0.66] | tie |
| poor | 0 | 22.67 | 22.67 | +0.00 [+0.00, +0.00] | tie | 21.45 | -1.22 [-2.06, -0.39] | LOSS |
| poor | 2 | 22.67 | 22.67 | +0.00 [+0.00, +0.00] | tie | 21.45 | -1.22 [-2.06, -0.39] | LOSS |
| poor | 5 | 22.19 | 22.67 | +0.47 [-0.07, +1.05] | tie | 22.20 | +0.01 [-0.67, +0.66] | tie |
| poor | 10 | 22.11 | 22.67 | +0.56 [-0.08, +1.23] | tie | 22.31 | +0.20 [-0.78, +1.26] | tie |

Against A1: 3 of 12 settings are WINs (presets: ['clean']), 0 LOSS. Against Nominal_warn: 0 WIN, 4 LOSS (at clean lead 0, moderate lead 0, poor lead 0, poor lead 2). In those settings A2 produces no alarms or no usable lead and is run for run identical to A1 (difference exactly 0 on every seed), so the LOSS is really **A1 against the nominal planner**, which has no warning at all.

### Smallest lead above 0 at which A2 is a WIN, by scenario

Blank = no WIN at any lead 2, 5, 10. `losing leads` lists leads where A2 is a LOSS.

**A2 vs A1**

| scenario | preset | smallest winning lead | all winning leads | losing leads |
|---|---|---|---|---|
| TUNING | clean |  |  |  |
| TUNING | moderate |  |  |  |
| TUNING | poor |  |  |  |
| LARGER_SPIKE | clean | 5 | 5,10 |  |
| LARGER_SPIKE | moderate |  |  |  |
| LARGER_SPIKE | poor |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | clean |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | moderate |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | poor | 10 | 10 |  |
| SHOCK_PLUS_DRIFT | clean |  |  |  |
| SHOCK_PLUS_DRIFT | moderate |  |  |  |
| SHOCK_PLUS_DRIFT | poor |  |  |  |
| NO_SHOCK | clean |  |  |  |
| NO_SHOCK | moderate | 2 | 2 |  |
| NO_SHOCK | poor |  |  |  |
| POOLED_4_SHOCK | clean | 2 | 2,5,10 |  |
| POOLED_4_SHOCK | moderate |  |  |  |
| POOLED_4_SHOCK | poor |  |  |  |

**A2 vs Nominal_warn**

| scenario | preset | smallest winning lead | all winning leads | losing leads |
|---|---|---|---|---|
| TUNING | clean | 2 | 2 |  |
| TUNING | moderate |  |  |  |
| TUNING | poor |  |  |  |
| LARGER_SPIKE | clean |  |  | 0 |
| LARGER_SPIKE | moderate |  |  | 0 |
| LARGER_SPIKE | poor |  |  | 0,2 |
| MULTI_ZONE_SIMULTANEOUS | clean |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | moderate |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | poor |  |  |  |
| SHOCK_PLUS_DRIFT | clean |  |  |  |
| SHOCK_PLUS_DRIFT | moderate |  |  |  |
| SHOCK_PLUS_DRIFT | poor |  |  |  |
| NO_SHOCK | clean |  |  |  |
| NO_SHOCK | moderate |  |  |  |
| NO_SHOCK | poor |  |  |  |
| POOLED_4_SHOCK | clean |  |  | 0 |
| POOLED_4_SHOCK | moderate |  |  | 0 |
| POOLED_4_SHOCK | poor |  |  | 0,2 |

### Scenario by scenario at lead 5 (A2 against A1)

| scenario | preset | A2 | A1 | A1 - A2 | verdict |
|---|---|---|---|---|---|
| TUNING | clean | 17.57 | 17.57 | +0.00 [-1.27, +1.30] | tie |
| TUNING | moderate | 17.77 | 17.57 | -0.20 [-1.57, +1.10] | tie |
| TUNING | poor | 17.37 | 17.57 | +0.20 [-0.57, +1.00] | tie |
| LARGER_SPIKE | clean | 35.60 | 40.37 | +4.77 [+2.70, +6.93] | WIN |
| LARGER_SPIKE | moderate | 38.83 | 40.37 | +1.53 [-0.93, +4.13] | tie |
| LARGER_SPIKE | poor | 39.07 | 40.37 | +1.30 [-0.13, +2.87] | tie |
| MULTI_ZONE_SIMULTANEOUS | clean | 15.13 | 15.30 | +0.17 [-1.33, +1.57] | tie |
| MULTI_ZONE_SIMULTANEOUS | moderate | 14.50 | 15.30 | +0.80 [-0.57, +2.20] | tie |
| MULTI_ZONE_SIMULTANEOUS | poor | 15.03 | 15.30 | +0.27 [-0.50, +1.03] | tie |
| SHOCK_PLUS_DRIFT | clean | 17.23 | 17.43 | +0.20 [-1.13, +1.60] | tie |
| SHOCK_PLUS_DRIFT | moderate | 17.87 | 17.43 | -0.43 [-1.67, +1.07] | tie |
| SHOCK_PLUS_DRIFT | poor | 17.30 | 17.43 | +0.13 [-1.23, +1.60] | tie |
| NO_SHOCK | clean | 0.73 | 0.47 | -0.27 [-0.70, +0.03] | tie |
| NO_SHOCK | moderate | 0.50 | 0.47 | -0.03 [-0.30, +0.27] | tie |
| NO_SHOCK | poor | 0.33 | 0.47 | +0.13 [-0.17, +0.50] | tie |
| POOLED_4_SHOCK | clean | 21.38 | 22.67 | +1.28 [+0.53, +1.98] | WIN |
| POOLED_4_SHOCK | moderate | 22.24 | 22.67 | +0.42 [-0.54, +1.39] | tie |
| POOLED_4_SHOCK | poor | 22.19 | 22.67 | +0.47 [-0.07, +1.05] | tie |

All 7 WIN cells against A1 (scenario groups x presets x leads 2, 5, 10; 6 x 9 = 54 cells examined): POOLED_4_SHOCK/clean/lead 2, POOLED_4_SHOCK/clean/lead 5, POOLED_4_SHOCK/clean/lead 10, LARGER_SPIKE/clean/lead 5, LARGER_SPIKE/clean/lead 10, MULTI_ZONE_SIMULTANEOUS/poor/lead 10, NO_SHOCK/moderate/lead 2.

## ortools (sensitivity run)

### Pooled over the four shock scenarios: A2 against A1 and against Nominal_warn

| preset | lead | A2 | A1 | A1 - A2 (vs A1) | vs A1 | Nominal_warn | Nominal_warn - A2 | vs Nominal_warn |
|---|---|---|---|---|---|---|---|---|
| clean | 0 | 22.69 | 22.69 | +0.00 [+0.00, +0.00] | tie | 21.89 | -0.80 [-1.53, -0.10] | LOSS |
| clean | 2 | 21.83 | 22.69 | +0.86 [+0.12, +1.57] | WIN | 21.70 | -0.13 [-1.04, +0.79] | tie |
| clean | 5 | 21.32 | 22.69 | +1.38 [+0.65, +2.06] | WIN | 21.54 | +0.23 [-0.67, +1.08] | tie |
| clean | 10 | 21.82 | 22.69 | +0.87 [+0.06, +1.65] | WIN | 21.50 | -0.33 [-1.34, +0.70] | tie |
| moderate | 0 | 22.69 | 22.69 | +0.00 [+0.00, +0.00] | tie | 21.89 | -0.80 [-1.53, -0.10] | LOSS |
| moderate | 2 | 22.22 | 22.69 | +0.47 [-0.13, +1.12] | tie | 22.02 | -0.20 [-1.02, +0.70] | tie |
| moderate | 5 | 22.80 | 22.69 | -0.11 [-1.07, +0.84] | tie | 22.67 | -0.13 [-1.01, +0.69] | tie |
| moderate | 10 | 21.88 | 22.69 | +0.81 [-0.03, +1.61] | tie | 22.19 | +0.31 [-0.56, +1.23] | tie |
| poor | 0 | 22.69 | 22.69 | +0.00 [+0.00, +0.00] | tie | 21.89 | -0.80 [-1.53, -0.10] | LOSS |
| poor | 2 | 22.69 | 22.69 | +0.00 [+0.00, +0.00] | tie | 21.89 | -0.80 [-1.53, -0.10] | LOSS |
| poor | 5 | 22.53 | 22.69 | +0.16 [-0.45, +0.79] | tie | 22.00 | -0.53 [-1.29, +0.23] | tie |
| poor | 10 | 22.52 | 22.69 | +0.17 [-0.33, +0.70] | tie | 22.11 | -0.41 [-1.15, +0.33] | tie |

Against A1: 3 of 12 settings are WINs (presets: ['clean']), 0 LOSS. Against Nominal_warn: 0 WIN, 4 LOSS (at clean lead 0, moderate lead 0, poor lead 0, poor lead 2). In those settings A2 produces no alarms or no usable lead and is run for run identical to A1 (difference exactly 0 on every seed), so the LOSS is really **A1 against the nominal planner**, which has no warning at all.

### Smallest lead above 0 at which A2 is a WIN, by scenario

Blank = no WIN at any lead 2, 5, 10. `losing leads` lists leads where A2 is a LOSS.

**A2 vs A1**

| scenario | preset | smallest winning lead | all winning leads | losing leads |
|---|---|---|---|---|
| TUNING | clean |  |  |  |
| TUNING | moderate |  |  |  |
| TUNING | poor |  |  | 10 |
| LARGER_SPIKE | clean | 2 | 2,5,10 |  |
| LARGER_SPIKE | moderate |  |  |  |
| LARGER_SPIKE | poor |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | clean |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | moderate |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | poor |  |  |  |
| SHOCK_PLUS_DRIFT | clean |  |  |  |
| SHOCK_PLUS_DRIFT | moderate |  |  |  |
| SHOCK_PLUS_DRIFT | poor |  |  |  |
| NO_SHOCK | clean |  |  |  |
| NO_SHOCK | moderate |  |  |  |
| NO_SHOCK | poor |  |  |  |
| POOLED_4_SHOCK | clean | 2 | 2,5,10 |  |
| POOLED_4_SHOCK | moderate |  |  |  |
| POOLED_4_SHOCK | poor |  |  |  |

**A2 vs Nominal_warn**

| scenario | preset | smallest winning lead | all winning leads | losing leads |
|---|---|---|---|---|
| TUNING | clean | 2 | 2 |  |
| TUNING | moderate |  |  |  |
| TUNING | poor |  |  |  |
| LARGER_SPIKE | clean |  |  |  |
| LARGER_SPIKE | moderate |  |  |  |
| LARGER_SPIKE | poor |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | clean |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | moderate |  |  |  |
| MULTI_ZONE_SIMULTANEOUS | poor |  |  |  |
| SHOCK_PLUS_DRIFT | clean |  |  |  |
| SHOCK_PLUS_DRIFT | moderate |  |  |  |
| SHOCK_PLUS_DRIFT | poor |  |  |  |
| NO_SHOCK | clean |  |  |  |
| NO_SHOCK | moderate | 2 | 2 |  |
| NO_SHOCK | poor |  |  |  |
| POOLED_4_SHOCK | clean |  |  | 0 |
| POOLED_4_SHOCK | moderate |  |  | 0 |
| POOLED_4_SHOCK | poor |  |  | 0,2 |

### Scenario by scenario at lead 5 (A2 against A1)

| scenario | preset | A2 | A1 | A1 - A2 | verdict |
|---|---|---|---|---|---|
| TUNING | clean | 17.60 | 17.70 | +0.10 [-1.20, +1.40] | tie |
| TUNING | moderate | 17.87 | 17.70 | -0.17 [-1.40, +1.13] | tie |
| TUNING | poor | 18.10 | 17.70 | -0.40 [-1.07, +0.30] | tie |
| LARGER_SPIKE | clean | 35.43 | 40.37 | +4.93 [+2.40, +7.57] | WIN |
| LARGER_SPIKE | moderate | 40.20 | 40.37 | +0.17 [-2.17, +2.63] | tie |
| LARGER_SPIKE | poor | 40.03 | 40.37 | +0.33 [-1.60, +2.23] | tie |
| MULTI_ZONE_SIMULTANEOUS | clean | 15.10 | 15.27 | +0.17 [-1.13, +1.40] | tie |
| MULTI_ZONE_SIMULTANEOUS | moderate | 15.37 | 15.27 | -0.10 [-1.40, +1.17] | tie |
| MULTI_ZONE_SIMULTANEOUS | poor | 14.60 | 15.27 | +0.67 [-0.20, +1.57] | tie |
| SHOCK_PLUS_DRIFT | clean | 17.13 | 17.43 | +0.30 [-0.90, +1.57] | tie |
| SHOCK_PLUS_DRIFT | moderate | 17.77 | 17.43 | -0.33 [-1.77, +1.20] | tie |
| SHOCK_PLUS_DRIFT | poor | 17.40 | 17.43 | +0.03 [-1.17, +1.37] | tie |
| NO_SHOCK | clean | 0.67 | 0.47 | -0.20 [-0.63, +0.10] | tie |
| NO_SHOCK | moderate | 0.50 | 0.47 | -0.03 [-0.30, +0.23] | tie |
| NO_SHOCK | poor | 0.27 | 0.47 | +0.20 [-0.03, +0.53] | tie |
| POOLED_4_SHOCK | clean | 21.32 | 22.69 | +1.38 [+0.65, +2.06] | WIN |
| POOLED_4_SHOCK | moderate | 22.80 | 22.69 | -0.11 [-1.07, +0.84] | tie |
| POOLED_4_SHOCK | poor | 22.53 | 22.69 | +0.16 [-0.45, +0.79] | tie |

All 6 WIN cells against A1 (scenario groups x presets x leads 2, 5, 10; 6 x 9 = 54 cells examined): POOLED_4_SHOCK/clean/lead 2, POOLED_4_SHOCK/clean/lead 5, POOLED_4_SHOCK/clean/lead 10, LARGER_SPIKE/clean/lead 2, LARGER_SPIKE/clean/lead 5, LARGER_SPIKE/clean/lead 10.

