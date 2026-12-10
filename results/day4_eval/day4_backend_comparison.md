# Day 4: NetworkX against OR-Tools

Written for: the team, to judge whether the Day-4 conclusions depend on the solver.

Both backends solve the same min-cost-flow problem. When several optimal plans exist they can pick different ones, which changes which units move and therefore later steps. Each backend was run on the full design (150 cells x 42 runs, plus the false-alarm sweep), separately, in its own directory. The preregistered primary backend is NetworkX (it was used for tuning); OR-Tools is a sensitivity check.

## Integrity

* Rows per backend: 6300 / 6300; matched on (scenario, seed, policy, preset, lead): 6300.
* Solver fallbacks (evaluation + sweep): networkx 0, ortools 0.
* Every planner row records its own backend, and it equals the directory it is in (networkx rows: ['networkx']; ortools rows: ['ortools']).
* Files of the two runs are in separate directories (`results/day4_eval/networkx`, `results/day4_eval/ortools`); neither run wrote to the other's directory.

## Run-by-run agreement

| policy | role | runs | identical | share identical |
|---|---|---|---|---|
| A0 | no solver | 150 | 150 | 100.0% |
| A0_none | no solver | 150 | 150 | 100.0% |
| A1 | min-cost-flow solver | 150 | 148 | 98.7% |
| A1_cd | min-cost-flow solver | 150 | 148 | 98.7% |
| A2 | min-cost-flow solver | 1800 | 1176 | 65.3% |
| NominalPlanner | min-cost-flow solver | 150 | 45 | 30.0% |
| Nominal_warn | min-cost-flow solver | 1800 | 468 | 26.0% |
| Oracle | min-cost-flow solver | 150 | 48 | 32.0% |
| RiskHeuristic | no solver | 1800 | 1800 | 100.0% |

Policies that do not use the solver (A0, A0_none, RiskHeuristic) are identical on every run: True. Over all rows the unmet count differs in 2167 of 6300; mean difference (networkx - ortools) -0.068, largest 16 requests in one run. The differences come from tie-breaking between equally good plans. The nominal-planner and Oracle runs differ most (about 70 % of runs).

## Pooled means (unmet requests per run, four shock scenarios)

| policy | networkx | ortools | ortools - networkx |
|---|---|---|---|
| A0 | 24.54 | 24.54 | 0.00 |
| A0_none | 22.42 | 22.42 | 0.00 |
| A1 | 22.67 | 22.69 | 0.02 |
| NominalPlanner | 21.45 | 21.89 | 0.44 |
| Oracle | 16.61 | 16.67 | 0.06 |
| A2 clean, lead 5 | 21.38 | 21.32 | -0.07 |
| A2 moderate, lead 5 | 22.24 | 22.80 | 0.56 |
| A2 poor, lead 5 | 22.19 | 22.53 | 0.34 |
| Nominal_warn moderate, lead 5 | 22.52 | 22.67 | 0.14 |

## Preregistered tests on both backends

| id | test | networkx | networkx outcome | ortools | ortools outcome |
|---|---|---|---|---|---|
| H1 | A1 - A2 unmet, POOLED moderate lead 5 | +0.42 [-0.54, +1.39] | not supported | -0.11 [-1.07, +0.84] | not supported |
| H3 | Nominal_warn - A2 unmet, POOLED moderate lead 5 | +0.28 [-0.58, +1.14] | not supported | -0.13 [-1.01, +0.69] | not supported |
| H2a | NO_SHOCK reposition trips, rate 3.0 - rate 0.0 | +32.47 [+28.60, +36.47] | holds | +31.37 [+27.53, +35.37] | holds |
| H2b | pooled shock-scenario unmet, rate 3.0 - rate 0.0 | +1.69 [+0.78, +2.57] | holds | +1.35 [+0.54, +2.16] | holds |
| H2 | H2a and H2b together |  | supported |  | supported |
| H4 clean | A1 - A2 unmet, POOLED lead 0 | +0.00 [+0.00, +0.00] | tie | +0.00 [+0.00, +0.00] | tie |
| H4 moderate | A1 - A2 unmet, POOLED lead 0 | +0.00 [+0.00, +0.00] | tie | +0.00 [+0.00, +0.00] | tie |
| H4 poor | A1 - A2 unmet, POOLED lead 0 | +0.00 [+0.00, +0.00] | tie | +0.00 [+0.00, +0.00] | tie |
| H4 | no WIN at lead 0 in any preset |  | supported |  | supported |

Outcomes labelled `not supported` in the table are *inconclusive* in the sense of the preregistration: the interval contains 0, so the primary cell is neither a WIN nor a LOSS. The verdict is the same on both backends for every hypothesis.

## Agreement of the lead-time verdicts

Across scenario groups x presets x leads 2, 5, 10 (54 cells): verdict against A1 agrees in 50, against Nominal_warn in 52. Disagreements against A1: TUNING/poor/lead 10 (networkx tie, ortools LOSS); LARGER_SPIKE/clean/lead 2 (networkx tie, ortools WIN); MULTI_ZONE_SIMULTANEOUS/poor/lead 10 (networkx WIN, ortools tie); NO_SHOCK/moderate/lead 2 (networkx WIN, ortools tie).

## Oracle and the stored Day 2-3 results

* Oracle on TUNING, seeds 0-29: OR-Tools **12.50**, NetworkX **12.97**.
* The OR-Tools value equals the 12.50 in `results/day2_metrics.csv` / `day2_metrics_rerun_ortools.csv`: same scenario, same seeds (0-29), same backend, same frozen Oracle move cost. This resolves the open question in Stage 0 of `day4_summary.md`: **12.50 is the comparable value; 12.97 is the same run with the other solver.**
* OR-Tools Day-4 runs of A0, A0_none, A1, A1_cd, NominalPlanner and Oracle on the four shock scenarios were compared run by run with the stored Day 2-3 files (`analyze.py`, last section): see below.

```
policy  cells_compared  identical
            A0             120        120
       A0_none             120        120
            A1             120        120
         A1_cd             120        120
NominalPlanner             120        120
        Oracle             120        120
```

(Stored file used: `results/day2_metrics_rerun_ortools.csv`, 2100 rows.)

