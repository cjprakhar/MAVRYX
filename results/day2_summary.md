# MAVRYX Day 2 - results summary

Evaluation seeds 0-29 (paired traces), A1 configuration frozen in `results/a1_frozen_config.json` on TUNING / seeds 1000-1029. Solver backend: not recorded for this run; solve times indicate OR-Tools (networkx and OR-Tools gave identical results on 8 replayed cells). 2,100 runs, 0 solver fallbacks. TUNING = tuning *scenario* on held-out *seeds*; the other six are held-out scenario families. All parameters are illustrative.

## 1. Headroom (A0 vs clairvoyant Oracle, seeds 0-29)

Final scenarios:

| scenario | requests | A0 | Oracle | headroom_pct |
|---|---|---|---|---|
| COLLAPSE | 667.70 | 13.43 | 7.47 | 44.42 |
| GRADUAL_DRIFT | 836.90 | 41.50 | 32.57 | 21.53 |
| LARGER_SPIKE | 730.40 | 40.20 | 30.73 | 23.55 |
| LONG_HORIZON_REPEATED | 1894.80 | 51.07 | 34.77 | 31.92 |
| MULTI_ZONE_SIMULTANEOUS | 654.40 | 15.83 | 11.90 | 24.84 |
| SHOCK_PLUS_DRIFT | 726.17 | 21.53 | 10.67 | 50.46 |
| TUNING | 703.87 | 20.60 | 12.67 | 38.51 |

Initial scenarios (before the A0/oracle-only edits, planner v2):

| scenario | requests | A0 | Oracle | headroom_pct |
|---|---|---|---|---|
| COLLAPSE | 463.73 | 0.20 | 0.00 | 100.00 |
| GRADUAL_DRIFT | 618.23 | 2.27 | 0.53 | 76.47 |
| LARGER_SPIKE | 767.60 | 59.63 | 49.57 | 16.88 |
| LONG_HORIZON_REPEATED | 1894.80 | 51.07 | 34.77 | 31.92 |
| MULTI_ZONE_SIMULTANEOUS | 740.60 | 52.33 | 49.03 | 6.31 |
| SHOCK_PLUS_DRIFT | 726.17 | 21.53 | 10.67 | 50.46 |
| TUNING | 851.80 | 72.67 | 63.70 | 12.34 |

## 2. Predefined success criterion (A1 vs A0)

PASS = (C1) lower unmet with paired-bootstrap 95% CI of (A0-A1) excluding 0, AND (C2) faster mean adaptation after the first shock (never-recovers censored at horizon-onset). Defined before evaluation; see `evaluation/day2_report.py`.

| scenario | A0_unmet | A1_unmet | diff_A0_minus_A1 | ci_lo | ci_hi | C1_unmet_ci_excludes_0 | adapt_A0_minus_A1 | C2_recovers_faster | PASS |
|---|---|---|---|---|---|---|---|---|---|
| TUNING | 20.60 | 17.70 | 2.90 | 1.60 | 4.27 | True | 6.67 | True | True |
| LARGER_SPIKE | 40.20 | 40.37 | -0.17 | -2.83 | 2.30 | False | -7.07 | False | False |
| MULTI_ZONE_SIMULTANEOUS | 15.83 | 15.27 | 0.57 | -1.00 | 2.13 | False | -2.57 | False | False |
| COLLAPSE | 13.43 | 11.90 | 1.53 | 0.00 | 2.97 | False | -2.10 | False | False |
| GRADUAL_DRIFT | 41.50 | 37.27 | 4.23 | 2.07 | 6.60 | True | -14.53 | False | False |
| SHOCK_PLUS_DRIFT | 21.53 | 17.43 | 4.10 | 2.40 | 5.80 | True | 0.53 | True | True |
| LONG_HORIZON_REPEATED | 51.07 | 49.17 | 1.90 | -0.40 | 4.20 | False | 17.97 | True | False |

### TUNING

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 20.60 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.17 | 4.00 | 295.53 | 0.10 | 29.73 | 0.33 |
| A0_none | 17.97 | 2.63 | 1.27 | 4.10 | 12.78 | 0.33 | 1.07 | 3.91 | 185.07 | 0.09 | 23.43 | 0.37 |
| GreedyDemand | 24.60 | -4.00 | -5.80 | -2.23 | -19.42 | -0.49 | 1.41 | 4.00 | 412.90 | 0.12 | 32.13 | 0.42 |
| NominalPlanner | 17.27 | 3.33 | 1.93 | 5.00 | 16.18 | 0.41 | 1.08 | 3.93 | 209.13 | 0.09 | 25.83 | 0.32 |
| A1 | 17.70 | 2.90 | 1.60 | 4.27 | 14.08 | 0.36 | 1.08 | 3.88 | 187.40 | 0.09 | 23.07 | 0.40 |
| A1_noACI | 17.57 | 3.03 | 1.70 | 4.40 | 14.72 | 0.37 | 1.07 | 3.93 | 187.00 | 0.09 | 23.07 | 0.40 |
| A1_horizon1 | 17.97 | 2.63 | 1.23 | 4.17 | 12.78 | 0.33 | 1.07 | 3.91 | 185.07 | 0.09 | 23.43 | 0.37 |
| A1_noReliability | 17.90 | 2.70 | 1.30 | 4.10 | 13.11 | 0.33 | 1.07 | 3.88 | 187.97 | 0.09 | 22.87 | 0.40 |
| A1_noQuantiles | 17.87 | 2.73 | 1.27 | 4.20 | 13.27 | 0.34 | 1.09 | 3.93 | 192.70 | 0.09 | 29.10 | 0.42 |
| Oracle | 12.50 | 8.10 | 6.43 | 9.87 | 39.32 | 1.00 | 0.51 | 3.40 | 161.17 | 0.07 | 31.33 | 0.23 |

### LARGER_SPIKE

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 40.20 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.21 | 4.00 | 227.23 | 0.16 | 36.07 | 0.03 |
| A0_none | 39.30 | 0.90 | -1.43 | 3.07 | 2.24 | 0.11 | 1.18 | 3.96 | 155.90 | 0.18 | 43.30 | 0.07 |
| GreedyDemand | 44.83 | -4.63 | -7.40 | -1.87 | -11.53 | -0.54 | 1.49 | 4.00 | 391.50 | 0.19 | 50.87 | 0.17 |
| NominalPlanner | 39.07 | 1.13 | -1.20 | 3.37 | 2.82 | 0.13 | 1.18 | 3.95 | 176.63 | 0.18 | 40.83 | 0.03 |
| A1 | 40.37 | -0.17 | -2.83 | 2.30 | -0.41 | -0.02 | 1.18 | 3.96 | 157.07 | 0.18 | 43.13 | 0.07 |
| A1_noACI | 40.30 | -0.10 | -2.63 | 2.37 | -0.25 | -0.01 | 1.18 | 3.96 | 156.63 | 0.18 | 43.13 | 0.07 |
| A1_horizon1 | 39.30 | 0.90 | -1.40 | 3.10 | 2.24 | 0.11 | 1.18 | 3.96 | 155.90 | 0.18 | 43.30 | 0.07 |
| A1_noReliability | 40.23 | -0.03 | -2.60 | 2.50 | -0.08 | -0.00 | 1.20 | 3.96 | 160.43 | 0.18 | 43.13 | 0.07 |
| A1_noQuantiles | 39.33 | 0.87 | -2.07 | 3.77 | 2.16 | 0.10 | 1.21 | 3.93 | 162.80 | 0.18 | 37.80 | 0.03 |
| Oracle | 31.63 | 8.57 | 6.70 | 10.33 | 21.31 | 1.00 | 0.66 | 3.53 | 139.30 | 0.16 | 33.60 | 0.00 |

### MULTI_ZONE_SIMULTANEOUS

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 15.83 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.12 | 3.99 | 251.77 | 0.08 | 24.53 | 0.03 |
| A0_none | 15.20 | 0.63 | -0.97 | 2.23 | 4.00 | 0.17 | 1.05 | 3.88 | 162.33 | 0.08 | 26.90 | 0.03 |
| GreedyDemand | 21.90 | -6.07 | -7.87 | -4.17 | -38.32 | -1.60 | 1.49 | 4.00 | 420.47 | 0.10 | 32.73 | 0.10 |
| NominalPlanner | 14.40 | 1.43 | -0.10 | 3.07 | 9.05 | 0.38 | 1.10 | 3.87 | 185.80 | 0.08 | 27.70 | 0.03 |
| A1 | 15.27 | 0.57 | -1.00 | 2.13 | 3.58 | 0.15 | 1.05 | 3.83 | 163.20 | 0.08 | 27.10 | 0.03 |
| A1_noACI | 15.23 | 0.60 | -1.03 | 2.17 | 3.79 | 0.16 | 1.05 | 3.83 | 162.73 | 0.08 | 27.10 | 0.03 |
| A1_horizon1 | 15.20 | 0.63 | -0.97 | 2.17 | 4.00 | 0.17 | 1.05 | 3.88 | 162.33 | 0.08 | 26.90 | 0.03 |
| A1_noReliability | 15.47 | 0.37 | -1.17 | 1.93 | 2.32 | 0.10 | 1.05 | 3.83 | 163.10 | 0.08 | 26.67 | 0.03 |
| A1_noQuantiles | 14.90 | 0.93 | -0.63 | 2.50 | 5.89 | 0.25 | 1.07 | 3.87 | 168.60 | 0.08 | 27.67 | 0.03 |
| Oracle | 12.03 | 3.80 | 2.47 | 5.23 | 24.00 | 1.00 | 0.60 | 3.60 | 146.57 | 0.06 | 28.57 | 0.00 |

### COLLAPSE

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 13.43 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.13 | 4.00 | 255.57 | 0.06 | 27.37 | 0.03 |
| A0_none | 11.90 | 1.53 | 0.13 | 2.87 | 11.41 | 0.26 | 1.07 | 3.91 | 166.47 | 0.06 | 29.50 | 0.03 |
| GreedyDemand | 17.43 | -4.00 | -6.37 | -1.73 | -29.78 | -0.67 | 1.47 | 4.00 | 411.10 | 0.08 | 35.20 | 0.10 |
| NominalPlanner | 10.70 | 2.73 | 1.20 | 4.27 | 20.35 | 0.46 | 1.08 | 3.97 | 187.50 | 0.06 | 31.20 | 0.03 |
| A1 | 11.90 | 1.53 | 0.00 | 2.97 | 11.41 | 0.26 | 1.06 | 3.91 | 164.33 | 0.06 | 29.47 | 0.03 |
| A1_noACI | 11.90 | 1.53 | 0.03 | 2.97 | 11.41 | 0.26 | 1.06 | 3.91 | 164.30 | 0.06 | 29.47 | 0.03 |
| A1_horizon1 | 11.90 | 1.53 | 0.13 | 2.87 | 11.41 | 0.26 | 1.07 | 3.91 | 166.47 | 0.06 | 29.50 | 0.03 |
| A1_noReliability | 11.70 | 1.73 | 0.30 | 3.07 | 12.90 | 0.29 | 1.06 | 3.90 | 164.80 | 0.06 | 29.47 | 0.03 |
| A1_noQuantiles | 11.90 | 1.53 | -0.10 | 3.13 | 11.41 | 0.26 | 1.08 | 3.92 | 170.80 | 0.07 | 29.30 | 0.03 |
| Oracle | 7.50 | 5.93 | 4.67 | 7.20 | 44.17 | 1.00 | 0.56 | 3.54 | 147.60 | 0.05 | 30.10 | 0.00 |

### GRADUAL_DRIFT

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 41.50 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.36 | 4.00 | 289.40 | 0.15 | 60.73 | 0.00 |
| A0_none | 37.17 | 4.33 | 1.87 | 6.93 | 10.44 | 0.55 | 1.25 | 4.00 | 206.93 | 0.14 | 74.20 | 0.00 |
| GreedyDemand | 47.47 | -5.97 | -9.50 | -2.30 | -14.38 | -0.76 | 1.56 | 4.00 | 385.27 | 0.16 | 66.67 | 0.13 |
| NominalPlanner | 36.73 | 4.77 | 1.77 | 7.70 | 11.49 | 0.60 | 1.28 | 4.00 | 227.07 | 0.15 | 75.17 | 0.00 |
| A1 | 37.27 | 4.23 | 2.07 | 6.60 | 10.20 | 0.54 | 1.25 | 4.00 | 207.37 | 0.14 | 75.27 | 0.00 |
| A1_noACI | 37.00 | 4.50 | 2.37 | 6.83 | 10.84 | 0.57 | 1.25 | 4.00 | 207.30 | 0.14 | 75.10 | 0.00 |
| A1_horizon1 | 37.17 | 4.33 | 1.77 | 6.93 | 10.44 | 0.55 | 1.25 | 4.00 | 206.93 | 0.14 | 74.20 | 0.00 |
| A1_noReliability | 37.33 | 4.17 | 1.80 | 6.60 | 10.04 | 0.53 | 1.25 | 4.00 | 207.43 | 0.14 | 75.27 | 0.00 |
| A1_noQuantiles | 38.27 | 3.23 | 0.57 | 5.97 | 7.79 | 0.41 | 1.26 | 4.00 | 210.30 | 0.15 | 76.63 | 0.03 |
| Oracle | 33.60 | 7.90 | 5.00 | 10.60 | 19.04 | 1.00 | 0.89 | 3.90 | 194.17 | 0.13 | 88.27 | 0.00 |

### SHOCK_PLUS_DRIFT

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 21.53 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.26 | 3.97 | 313.80 | 0.09 | 64.60 | 0.02 |
| A0_none | 17.20 | 4.33 | 2.60 | 5.93 | 20.12 | 0.39 | 1.12 | 3.88 | 198.17 | 0.09 | 66.30 | 0.03 |
| GreedyDemand | 25.57 | -4.03 | -6.13 | -2.00 | -18.73 | -0.37 | 1.44 | 4.00 | 413.77 | 0.12 | 64.53 | 0.20 |
| NominalPlanner | 16.83 | 4.70 | 2.90 | 6.33 | 21.83 | 0.43 | 1.12 | 3.87 | 216.03 | 0.09 | 62.17 | 0.02 |
| A1 | 17.43 | 4.10 | 2.40 | 5.80 | 19.04 | 0.37 | 1.13 | 3.90 | 199.73 | 0.09 | 64.07 | 0.05 |
| A1_noACI | 17.30 | 4.23 | 2.57 | 5.87 | 19.66 | 0.38 | 1.12 | 3.90 | 198.90 | 0.09 | 64.07 | 0.05 |
| A1_horizon1 | 17.20 | 4.33 | 2.60 | 6.00 | 20.12 | 0.39 | 1.12 | 3.88 | 198.17 | 0.09 | 66.30 | 0.03 |
| A1_noReliability | 17.30 | 4.23 | 2.53 | 5.80 | 19.66 | 0.38 | 1.12 | 3.90 | 199.03 | 0.09 | 64.07 | 0.05 |
| A1_noQuantiles | 16.53 | 5.00 | 3.43 | 6.57 | 23.22 | 0.45 | 1.12 | 3.90 | 202.13 | 0.09 | 64.67 | 0.02 |
| Oracle | 10.50 | 11.03 | 9.13 | 13.00 | 51.24 | 1.00 | 0.57 | 3.30 | 179.53 | 0.07 | 68.03 | 0.00 |

### LONG_HORIZON_REPEATED

| policy | unmet | A0-pol | CI lo | CI hi | impr % | gap closed | resp mean | resp p95 | moved | worst-zone share | adapt (1st shock, cens.) | never-recover frac |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 51.07 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.05 | 3.90 | 756.77 | 0.07 | 50.67 | 0.06 |
| A0_none | 48.50 | 2.57 | 0.50 | 4.53 | 5.03 | 0.16 | 1.00 | 3.57 | 460.53 | 0.07 | 33.57 | 0.07 |
| GreedyDemand | 59.47 | -8.40 | -11.53 | -5.30 | -16.45 | -0.53 | 1.37 | 4.00 | 1218.23 | 0.08 | 64.53 | 0.14 |
| NominalPlanner | 47.90 | 3.17 | 0.53 | 5.80 | 6.20 | 0.20 | 1.00 | 3.57 | 509.27 | 0.07 | 31.47 | 0.08 |
| A1 | 49.17 | 1.90 | -0.40 | 4.20 | 3.72 | 0.12 | 1.01 | 3.64 | 474.10 | 0.07 | 32.70 | 0.07 |
| A1_noACI | 48.63 | 2.43 | 0.20 | 4.70 | 4.77 | 0.15 | 1.01 | 3.64 | 470.87 | 0.07 | 32.70 | 0.07 |
| A1_horizon1 | 48.50 | 2.57 | 0.57 | 4.60 | 5.03 | 0.16 | 1.00 | 3.57 | 460.53 | 0.07 | 33.57 | 0.07 |
| A1_noReliability | 49.47 | 1.60 | -0.77 | 3.93 | 3.13 | 0.10 | 1.02 | 3.58 | 478.77 | 0.07 | 32.70 | 0.08 |
| A1_noQuantiles | 49.43 | 1.63 | -1.07 | 4.40 | 3.20 | 0.10 | 1.01 | 3.63 | 472.70 | 0.07 | 67.63 | 0.08 |
| Oracle | 35.23 | 15.83 | 13.40 | 18.10 | 31.01 | 1.00 | 0.41 | 3.00 | 390.20 | 0.06 | 29.13 | 0.01 |

## 3. A1 calibration and solver statistics

Coverage = randomized-PIT coverage of the 80% central interval, all horizons h=1..6, pooled zones/steps. 'nominal' = same quantile model without ACI. Solve times in seconds (networkx).

| scenario | cov_calibrated | cov_nominal | solve_time_mean | solve_time_max | solver_fallbacks |
|---|---|---|---|---|---|
| TUNING | 0.8035 | 0.8112 | 0.0018 | 0.0044 | 0.0000 |
| LARGER_SPIKE | 0.8033 | 0.8024 | 0.0018 | 0.0064 | 0.0000 |
| MULTI_ZONE_SIMULTANEOUS | 0.8032 | 0.7999 | 0.0022 | 0.0141 | 0.0000 |
| COLLAPSE | 0.8039 | 0.8043 | 0.0021 | 0.0132 | 0.0000 |
| GRADUAL_DRIFT | 0.8049 | 0.8115 | 0.0023 | 0.0146 | 0.0000 |
| SHOCK_PLUS_DRIFT | 0.8037 | 0.8027 | 0.0021 | 0.0256 | 0.0000 |
| LONG_HORIZON_REPEATED | 0.8007 | 0.8191 | 0.0027 | 0.0481 | 0.0000 |

### A1 vs NominalPlanner (paired; positive diff = A1 better)

| scenario | A1_unmet | NominalPlanner_unmet | diff (NominalPlanner - A1) | ci_lo | ci_hi |
|---|---|---|---|---|---|
| TUNING | 17.70 | 17.27 | -0.43 | -1.77 | 0.93 |
| LARGER_SPIKE | 40.37 | 39.07 | -1.30 | -3.70 | 1.03 |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 14.40 | -0.87 | -2.43 | 0.63 |
| COLLAPSE | 11.90 | 10.70 | -1.20 | -2.27 | -0.20 |
| GRADUAL_DRIFT | 37.27 | 36.73 | -0.53 | -2.17 | 1.20 |
| SHOCK_PLUS_DRIFT | 17.43 | 16.83 | -0.60 | -1.90 | 0.60 |
| LONG_HORIZON_REPEATED | 49.17 | 47.90 | -1.27 | -2.90 | 0.37 |

### A1 vs A0_none (paired; positive diff = A1 better)

| scenario | A1_unmet | A0_none_unmet | diff (A0_none - A1) | ci_lo | ci_hi |
|---|---|---|---|---|---|
| TUNING | 17.70 | 17.97 | 0.27 | -0.30 | 0.90 |
| LARGER_SPIKE | 40.37 | 39.30 | -1.07 | -2.23 | -0.07 |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 15.20 | -0.07 | -0.47 | 0.40 |
| COLLAPSE | 11.90 | 11.90 | 0.00 | -0.53 | 0.40 |
| GRADUAL_DRIFT | 37.27 | 37.17 | -0.10 | -0.70 | 0.53 |
| SHOCK_PLUS_DRIFT | 17.43 | 17.20 | -0.23 | -0.53 | 0.03 |
| LONG_HORIZON_REPEATED | 49.17 | 48.50 | -0.67 | -1.93 | 0.67 |

### A1 vs A1_noACI (paired; positive diff = A1 better)

| scenario | A1_unmet | A1_noACI_unmet | diff (A1_noACI - A1) | ci_lo | ci_hi |
|---|---|---|---|---|---|
| TUNING | 17.70 | 17.57 | -0.13 | -0.47 | 0.13 |
| LARGER_SPIKE | 40.37 | 40.30 | -0.07 | -0.30 | 0.10 |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 15.23 | -0.03 | -0.10 | 0.00 |
| COLLAPSE | 11.90 | 11.90 | 0.00 | 0.00 | 0.00 |
| GRADUAL_DRIFT | 37.27 | 37.00 | -0.27 | -0.67 | 0.00 |
| SHOCK_PLUS_DRIFT | 17.43 | 17.30 | -0.13 | -0.37 | 0.00 |
| LONG_HORIZON_REPEATED | 49.17 | 48.63 | -0.53 | -1.43 | 0.37 |

### A1 vs A1_horizon1 (paired; positive diff = A1 better)

| scenario | A1_unmet | A1_horizon1_unmet | diff (A1_horizon1 - A1) | ci_lo | ci_hi |
|---|---|---|---|---|---|
| TUNING | 17.70 | 17.97 | 0.27 | -0.30 | 0.90 |
| LARGER_SPIKE | 40.37 | 39.30 | -1.07 | -2.23 | -0.07 |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | 15.20 | -0.07 | -0.47 | 0.40 |
| COLLAPSE | 11.90 | 11.90 | 0.00 | -0.53 | 0.40 |
| GRADUAL_DRIFT | 37.27 | 37.17 | -0.10 | -0.70 | 0.53 |
| SHOCK_PLUS_DRIFT | 17.43 | 17.20 | -0.23 | -0.53 | 0.03 |
| LONG_HORIZON_REPEATED | 49.17 | 48.50 | -0.67 | -1.93 | 0.67 |

## 4. Interpretation (honest reading)

**Predefined criterion: A1 passes in 2 of 7 scenarios (TUNING, SHOCK_PLUS_DRIFT) and fails in 5.**
GRADUAL_DRIFT passes C1 (unmet down 4.2, CI [2.1, 6.6]) but fails C2; LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, COLLAPSE (CI lower bound 0.00) and LONG_HORIZON_REPEATED fail C1 (the last two are borderline: CIs [0.00, 2.97] and [-0.40, 4.20]). The criterion was not redefined.

**But the passes do not show that forecasting helps.** A1's improvement over A0 is almost entirely the effect of *not returning home*:
* A0_none (no repositioning, vehicles stay where their last service ended) is statistically indistinguishable from A1 in 5 of 7 scenarios; it is nominally better in LARGER_SPIKE (A1 worse by 1.07, CI [0.07, 2.23] excludes 0 in A0_none's favour) and in the rest within +-0.7.
* `A1_horizon1` reproduces A0_none exactly on TUNING (identical unit moves, 185.07): with a 1-step horizon the planner never finds a profitable move.
* With the frozen move cost 0.5, A1 moves almost the same number of units as A0_none (1-14 more units moved per run than A0_none).
* **The simpler NominalPlanner (Poisson window rate + same coordinator) is nominally better than A1 in all 7 scenarios** (A1 - Nominal difference 0.4-1.3 unmet), CI excluding 0 only in COLLAPSE. So the quantile forecaster + ACI + reliability did not add value over a Poisson belief here.
* Ablations: removing ACI changes unmet by <= 0.5 (never significant); removing reliability or quantiles also within noise. ACI works as a *calibration* tool (coverage 0.80-0.82 vs target 0.80 across all scenarios, and rolling calibration error ~0.01 vs up to 0.08 without ACI in the long-horizon run - see fig_long_horizon.png) but better calibration did not translate to fewer unmet requests.
* The clairvoyant Oracle closes the gap to far lower unmet (headroom 21-50% vs A0), and A1/Nominal close only 0-0.6 of the A0->Oracle gap (mostly via no-return). Diagnosis (tuning seeds, TUNING): the Oracle's advantage over reactive policies sits almost entirely in the ~20 steps after the abrupt onset (unmet in steps 90-100: Oracle 3.2 vs ~7.2 for A0/A0_none/Nominal/A1). A model trained on pre-shock history cannot anticipate an abrupt, unforecastable jump; after detection, dispatch itself already drags the no-return fleet toward the spike, leaving little for planned repositioning to add.
* GreedyDemand (reactive reposition toward recent demand) is significantly *worse* than A0 everywhere (thrashing: ~400 moves).
* Return-home (A0) is itself the weakest sensible baseline under the new dispatch rule (A0_none beats it by 0.6-4.3 unmet in every scenario, CI excluding 0 in TUNING, COLLAPSE, GRADUAL_DRIFT, SHOCK_PLUS_DRIFT, LONG_HORIZON). Reporting A1 vs A0 alone would overstate A1.
* Adaptation time: after-shock recovery is rarely reached while a shock persists (ramps hold; adaptation mostly censored). A1 vs A0 differences in adaptation time follow the unmet differences and are not separate evidence.

**Limitations of this evidence**: one fleet size/travel matrix; illustrative parameters; Poisson demand (a Poisson-calibrated nominal belief is the *correct* model here, which structurally favours NominalPlanner); one-service-opportunity bid approximation; tuning surface is flat so tuned values are on a plateau; quantile model is linear (scikit-learn gradient boosting could not be loaded); linear quantile model instead of gradient boosting. Model/scenario edits made along the way: planner v1 (sink value arcs) was replaced after the Oracle lost to A0 on TUNING; scenarios were edited using only A0 and Oracle results (README changelog).
