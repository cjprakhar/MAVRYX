# Day 4 hypotheses and analysis plan

## Provenance (read this first)

* Written **6 December 2026**, during Day 5 integration, by the AI assistant (Claude) at the project owner's
  request. **This is not a Day-4 document.** No earlier hypotheses file was found in the repository or its
  history, although `run_day4.py` and `earlywarn/fa_sweep.py` refer to one (including an "H2" about false alarms).
* Committed **before** the Day-4 evaluation (`run_day4.py eval`, `fa_sweep`) was run on seeds 0-29.
* Written **after** the A2 parameters were frozen, and with this knowledge: tuning-seed unmet (A2 19.47, A1 20.30,
  Nominal_warn 19.80, Oracle 15.17), the estimator calibration table, and Days 2-3 results on seeds 0-29 for the
  warning-free policies. No evaluation-seed outcome of A2, Nominal_warn or RiskHeuristic had been produced or seen.
  Unit tests had run these policies on short 60-step episodes (seed 3), where no shock has started.

## Design (as implemented; nothing is retuned)

* Config: `results/a2_frozen_config_v1.json`, `results/day4_estimators.json`.
* Scenarios: TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, SHOCK_PLUS_DRIFT, NO_SHOCK. Seeds 0-29, paired.
* Presets clean / moderate / poor; lead times 0, 2, 5, 10.
* POOLED = per seed, the mean over the four shock scenarios.
* Primary metric: unmet requests including pending. `diff = reference - A2`, so positive favours A2.
* Paired bootstrap 95 % CI, 5000 resamples, seed 2026 (`earlywarn/report.py`). **WIN** = CI entirely above 0,
  **LOSS** = entirely below 0, otherwise **tie**.
* Primary backend: **networkx** (used for tuning). A second complete run with OR-Tools is a sensitivity check;
  it is reported but does not change any verdict below.
* Primary cell: **POOLED, moderate preset, lead 5** (one of the two tuning settings; the less favourable preset).

## Hypotheses

| id | statement | supported if | contradicted if |
|---|---|---|---|
| H1 | Advance warning helps: A2 has fewer unmet requests than A1. | A2 vs A1 is a WIN in the primary cell | it is a LOSS |
| H2 | False alarms have a cost. Sweep at lead 5, rates 0, 0.1, 0.5, 1.5, 3.0 per zone per 100 steps. | (a) on NO_SHOCK, A2 makes more repositioning trips at rate 3.0 than at 0.0 (paired CI above 0) **and** (b) pooled over shock scenarios, A2 has more unmet at rate 3.0 than at 0.0 (paired CI above 0) | both differences have CIs entirely below 0 |
| H3 | Uncertainty-aware bidding adds to the warning: A2 has fewer unmet requests than Nominal_warn. | A2 vs Nominal_warn is a WIN in the primary cell | it is a LOSS |
| H4 | Without lead time there is no gain (sanity and leak check): at lead 0 A2 does not beat A1. | A2 vs A1 is not a WIN in POOLED lead 0 for any of the three presets | it is a WIN for any preset |

H2 is "partly supported" if exactly one of (a) and (b) holds. Any other outcome is "not supported".
In the sweep one estimator is refitted per false-alarm rate, so the estimator knows the rate.

## Lead-time question (descriptive)

For each preset and scenario (and POOLED): the smallest lead above 0 at which A2 is a WIN against A1, and against
Nominal_warn; also any LOSS. Twelve preset x lead settings are examined and **no multiple-comparison correction is
applied**, so an isolated WIN outside the primary cell is weak evidence and must be reported as such.

## Also reported whatever the outcome

Win/tie/loss counts; unmet in the 20 steps after a spike; repositioning and unnecessary moves; false-alarm cost on
NO_SHOCK (extra unmet and moves); RiskHeuristic against A0_none; share of the A0-to-Oracle gap; solver fallbacks.
