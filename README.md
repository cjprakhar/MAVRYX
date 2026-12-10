# MAVRYX — Uncertainty-Aware Multi-Agent Resource Allocation Under Changing Demand

Theme 4, Problem 7 (splitting a shared resource when demand keeps changing).
Scenario: flood/emergency response — repositioning a finite ambulance fleet across 8 zones.
**All demand, travel times and warning signals are synthetic and illustrative.** Nothing here uses real data.

This is the unified project: the Day 1-4 work (`master`) and the Day 4B review and replay work
(`day4b-review-replay`) are merged. See `results/unification_report.md`.

## Layout

```
environment/    simulator, shared dispatch, demand generator, travel matrix, PettingZoo wrapper
forecasting/    NumPy quantile regression, ACI + reliability monitor, Poisson fallback, CUSUM
agents/         zone agents, A1, nominal and oracle planners
optimization/   marginal-value bids, rolling-horizon min-cost-flow coordinator
earlywarn/      synthetic warning signals, shock-probability estimator, A2 and comparators (Day 4)
review/         recommendation cards, summaries, approve/override/reject (Day 4B)
replay/         episode recorder, PNG and HTML renderer (Day 4B)
evaluation/     scenarios, metrics, paired experiments, run metadata
visualization/  Matplotlib figures
results/        recorded outputs and frozen configurations
tests/          pytest suite
```

## What is implemented

1. **Multi-agent environment.** 8 zones, 20 ambulances, Poisson demand with SPIKE / COLLAPSE / RAMP shocks,
   seeded traces shared by all policies. Dispatch lives in the simulator; policies only reposition idle
   vehicles (no recall). A PettingZoo `ParallelEnv` wrapper is provided. The zone agents do not talk to
   each other: each submits bids to one central coordinator.
2. **Quantile forecasting.** A pooled **linear quantile regression written in NumPy** (IRLS on the pinball
   loss, quantiles 0.1/0.25/0.5/0.75/0.9). It is not gradient boosting and does not use scikit-learn, whose
   native extension is blocked on the development machine. Cold start uses a Poisson EWMA.
3. **ACI.** Adaptive Conformal Inference with one state per (zone, horizon), scored with a randomized PIT,
   plus a reliability monitor that blends in the Poisson fallback.
4. **Marginal-value bidding.** The value of the u-th unit in a zone is P(demand + pending > u).
5. **Min-cost flow.** Rolling 6-step time-expanded network. **Two exact backends**: OR-Tools
   `SimpleMinCostFlow` and `networkx.network_simplex`, chosen explicitly with `CoordinatorConfig(backend=...)`
   or `MAVRYX_BACKEND`; there is no silent fallback. They reach the same cost but break ties differently, so
   episode results can differ. Always report the backend.
6. **CUSUM change detection.** Per-zone Poisson CUSUM (surge only in the frozen configuration); on an alarm
   the zone's belief is replaced by a fast Poisson for a hold period (`A1_cd`, `Nominal_cd`).
7. **Early-warning signals.** Synthetic rain, water level, flood flag, road flag and incident counts, with
   `clean` / `moderate` / `poor` quality presets and lead times 0, 2, 5, 10. Only SPIKE shocks have precursors.
8. **A2 shock-probability estimator.** Per-zone logistic regression (NumPy) for P(spike starts within k
   steps), k = 1..6, fitted on seeds 2000-2099.
9. **Anticipatory allocation policies.** `A2` (A1 + warning mixture belief), `Nominal_warn` (the same on the
   nominal planner) and `RiskHeuristic` (no optimisation). Parameters are frozen in
   `results/a2_frozen_config_v1.json`.
10. **Recommendation cards.** One structured card per planning step: zone state, forecast, reliability, each
    proposed move with reason, expected benefit and a hand-set confidence score, plus a templated text summary.
11. **Approve / override / reject.** `ReviewedPolicy(policy, reviewer)` supports approve, reject, modify
    (destination and/or units) and delay, with validation and a JSON-lines decision log. The interactive
    reviewer is a **command-line prompt** that approves or rejects a whole card; per-move override is
    available through the Python API.
12. **Simulated reviewer evaluation.** Scripted reviewers (approve-all, three confidence thresholds, one-step
    delay). They are not models of human behaviour.
13. **Replay.** Per-step trace (JSON), static frames and overview (PNG) and one self-contained interactive
    HTML page. The HTML replay is read-only; it does not take decisions.

### Combining A2 with the review layer

Use `ReviewedPolicy(WarningHarness(a2, signals), reviewer)`. The card then comes from the generic adapter and
lists **moves only**: no A2 forecast, risk score or warning text, because no A2 adapter is registered yet.
A threshold reviewer would reject every such move (confidence unknown). **Do not** wrap the other way round
(`WarningHarness(ReviewedPolicy(a2, ...))`): the warnings would not reach A2 and it would behave like A1.
A2 is also not registered in `evaluation.suite.make_policy`, so `replay.run` and `review.demo` cannot select
it by name.

## Install and run (PowerShell, from the project root)

```powershell
$py = ".\.venv-ortools\Scripts\python.exe"     # or any Python 3.12 with: pip install -r requirements.txt
& $py -m pytest -v
$env:MAVRYX_BACKEND = "networkx"               # backend used for the recorded Day 4 / 4B outputs

# Reviewer interface: moves proposed between --first and --last wait for 'a' (approve) or 'r' (reject)
& $py -m review.demo --policy NominalPlanner --scenario TUNING --seed 1000 --first 130 --last 140

# Replay: open the recorded one, or build a new one under a new prefix
start .\results\day4b_replay.html
& $py -m replay.run --prefix my_replay
& $py -m replay.run --from-trace results\day4b_replay_trace.json --prefix my_rerender

# Simulated reviewers (the default is 720 runs)
& $py -m review.experiment --prefix my_review

# A0 demo run
& $py main.py --output-dir my_run
```

**Several scripts overwrite recorded results when run with their defaults:** `main.py`, `replay.run`,
`review.experiment`, `run_day2.py`, `run_day3.py` and `run_day4.py estimators`. Pass a new `--prefix` or
`--output-dir` where one exists. `run_day4.py tune` refuses to run because the configuration is frozen.

```powershell
& $py run_day4.py eval       # evaluation seeds 0-29. Already run (6 Dec 2026) with results/day4_eval/scripts/run_eval.py; outputs in results/day4_eval/ [corrected 8 Dec 2026, results/errata.md]
& $py run_day4.py fa_sweep   # exploratory false-alarm sweep. Already run (6 Dec 2026) by the same script: results/day4_eval/day4_false_alarm_sweep.md [corrected 8 Dec 2026]
& $py run_day4.py report     # needs the eval output
```

## Experimental results

| Work | Evidence | Result |
|---|---|---|
| Day 2 A1 vs baselines (seeds 0-29) | `results/day2_summary.md` | Passes the predefined criterion in 2/7 scenarios; ties the no-reposition baseline `A0_none` and the nominal planner in most. |
| Day 3 change detection, misspecified demand (partly exploratory), robustness | `results/day3_summary.md` | Detection works but gives no measurable unmet-demand gain. |
| Day 4 estimator calibration (tuning seeds) | `results/day4_calibration_summary.csv` | Brier skill at k = 6 on random schedules: up to 0.28 (clean), at most 0.06 (moderate), at most 0.01 (poor); on the TUNING scenario lower, sometimes below zero. |
| Day 4 A2 parameter tuning (tuning seeds 1000-1029) | `results/day4_tuning_log.csv` | Selected A2: 19.47 unmet, vs A1 20.30 and Oracle 15.17. **Selected on these same seeds, no confidence interval: not evidence that A2 is better.** |
| Day 4 pre-registered evaluation (seeds 0-29) | `results/day4_eval/day4_hypothesis_evaluation.md`, `results/day4_summary.md` | Run 6 Dec 2026, after the hypotheses were committed (0e54504); NetworkX primary, OR-Tools sensitivity, 6300 runs per backend. H1 (A2 vs A1) and H3 (A2 vs Nominal_warn) **inconclusive** on both backends; H2 (false alarms cost extra trips and unmet requests) and H4 (lead-0 sanity check) supported. The exploratory false-alarm sweep was run too. [corrected 8 Dec 2026, results/errata.md] |
| Day 4B simulated reviewers (**exploratory**, seeds 0-29) | `results/day4b_review_table.csv` | Approve-all is identical to no review. On TUNING, rejecting low-confidence moves did not reduce unmet demand; on LARGER_SPIKE it changed it by about -1 request per run, with intervals mostly touching zero. |
| Day 4B replay (one run, illustrative) | `results/day4b_replay.html` | An example, not an evaluation. |

## Open items and known limitations

* The Day 4 evaluation on seeds 0-29 and the false-alarm sweep were run on 6 Dec 2026 (`results/day4_eval/`), after
  the hypotheses were committed in `results/day4_hypotheses.md` (0e54504). [corrected 8 Dec 2026, results/errata.md]
* `a2_frozen_config_v1.json` records "A2 (selected)" = 19.533 tuning-seed unmet, but its own tuning log and a
  re-run both give 19.467 (networkx). The cause is unknown. The other recorded values reproduce exactly, and
  the selected parameters match the log. With OR-Tools the same A2 configuration gives 19.867.
* No A2 adapter for the review layer (see above); replays contain no warnings.
* `WarningHarness` records proposed moves, so `unnecessary_moves` is wrong if a reviewer changes them.
* Card confidence weights and thresholds are hand-set, not fitted. No human-subject evaluation.
* The forecaster is linear; travel times and demand rates are not calibrated to a real city.
* Each warning estimator assumes known warning quality and lead time, and the training shock frequency.

## Future work (not implemented)

Bayesian online change-point detection (BOCPD — CUSUM is what exists), max-min or any other fairness
constraint, gradient-boosted quantile models, real demand or sensor data, a web reviewer dashboard.

---

# Development log (Day 1 to Day 3, kept as written)

Sections 1-16 below are the earlier README. They are history: statements such as "planned", "placeholder" or
old test counts are superseded by the sections above.

> **Status (Day 3, 29 Nov 2026 evening): see section 16 (results, honest framing, abstract mapping). Day-2 status follows.**
>
> **Status (Day 2, 29 Nov 2026): Stages A-D complete (Stage E not done). A1 is implemented and evaluated; see section 15 and `results/day2_summary.md`.
> Sections 1-14 describe Day 1 and are partly superseded (dispatch rule, calibration numbers, A1 'planned') - section 15 is authoritative.**

## 1. Objective and problem statement

Compare two strategies on **identical seeded demand traces**:

* **A0 (baseline, implemented):** place vehicles by historical demand share; nearest-free-vehicle
  dispatch; idle vehicles return to their home zone.
* **A1 (proposed, planned):** quantile forecasting + Adaptive Conformal Inference + reliability
  monitoring + marginal-value bids + rolling-horizon OR-Tools min-cost flow.

Demand changes (spikes, collapses, ramps) and the fleet is finite; the question is how much better
*positioning* under uncertainty can do than a static, history-based plan.

## 2. Architecture

```
environment/   simulation.py (core sim + shared dispatch)  demand_generator.py  travel_matrix.py
               policy.py (AllocationPolicy interface)       pettingzoo_env.py (wrapper, separate)
evaluation/    baseline.py (A0)  metrics.py  experiments.py (run_episode / run_paired)
visualization/ dashboard.py (static Matplotlib)
agents/ forecasting/ optimization/   placeholders for A1 — raise NotImplementedError
calibrate.py   scenario calibration         main.py   CLI runner         tests/
```

Key design decisions (fixed):

* **D1 shared dispatch:** dispatch is implemented once in the simulator. Policies never dispatch;
  they only reposition AVAILABLE vehicles, so any A0/A1 difference comes from positioning.
* **D2 interface** (`environment/policy.py`): `initial_allocation(fleet_size, n_zones) -> list[int]`,
  `reposition(StepObservation) -> list[RepositionOrder(vehicle_id, target_zone)]`.
* **D4 no-recall:** TRAVELLING/SERVING vehicles cannot be redirected, recalled or dispatched; an order
  for a non-AVAILABLE vehicle raises `InvalidOrderError`.
* **D8 randomness:** `numpy.random.default_rng` over `SeedSequence(seed).spawn(...)`; stream 0 = demand.
  The whole `[T, n_zones]` trace is pre-generated per seed, independent of policy actions.
  `Simulator.oracle_demand_trace()` is the named oracle hook for a clairvoyant benchmark (Day 2).

## 3. Zones, demand, travel

* **Zones:** A–H (8). Default fleet 20. Vehicle = id, zone, status (`AVAILABLE`/`TRAVELLING`/`SERVING`),
  home zone, step it becomes free.
* **Demand:** `count[t,z] ~ Poisson(base_rate[z] × multiplier[t,z])`. Shocks:
  `SPIKE` (multiplier > 1), `COLLAPSE` (0 ≤ multiplier < 1), `RAMP` (linear `start_multiplier → end_multiplier`
  over `duration`, then `after="hold"` (default) keeps the end multiplier or `"revert"` returns to 1).
  **Overlapping shocks multiply.** `expected_rate_matrix(config)` returns the true rates `[T, Z]`;
  `DemandTrace` carries both counts and rates.
* **Travel matrix:** 8×8 integer steps (illustratively 1 step ≈ 2 min), generated from a zone grid layout.
  Symmetric by default (an asymmetric matrix is rejected unless `require_symmetric=False`). Validates
  shape, zero diagonal, positive integer off-diagonals. Triangle-inequality violations raise a **warning**.

## 4. Event order within step *t* (D5, identical for all policies)

1. Demand for step *t* arrives (`arrival_step = t`, `deadline_step = t + max_wait`).
2. Vehicles completing travel/service at *t* update status and location.
3. Pending requests with `t > deadline_step` expire → UNMET.
4. Dispatch: match AVAILABLE vehicles to pending requests.
5. Policy observes the state and issues repositioning orders for AVAILABLE vehicles
   (those just dispatched are no longer AVAILABLE).
6. History is recorded; clock advances to *t+1*.

## 5. Dispatch rule (D6)

Among all (available vehicle, pending request) pairs repeatedly pick the smallest travel time; ties break by
(earlier request arrival, lower request id, lower vehicle id). One request per vehicle, one vehicle per request.
A vehicle already in the zone has travel time 0. Dispatch is not deadline-aware (a request may be assigned a
vehicle that arrives after its deadline; it is still SERVED, with a long response time).

## 6. Definitions (D7)

* **Response time** = (step the vehicle reaches the zone) − arrival step (waiting + travel).
* **Waiting time** = (assignment step) − arrival step.
* Service occupies the vehicle `service_duration` (default 3) steps after arrival; afterwards it is AVAILABLE at
  the request's zone — there is no automatic return trip.
* Each request ends **SERVED** (a vehicle was assigned within the horizon), **UNMET** (deadline expired), or
  **PENDING** (still queued at the horizon). **`total = served + unmet + pending_at_end`** is asserted in code and tests.
* `unmet_demand` = UNMET only; `unmet_including_pending` = UNMET + PENDING.
  **A0-vs-A1 comparisons use `unmet_including_pending`.**

## 7. A0 algorithm (`evaluation/baseline.py`)

1. Largest-remainder apportionment of the fleet over the (normalised, validated) historical demand shares →
   initial zone and **home zone** of each vehicle.
2. `rebalance_mode="return_home"` (default): each AVAILABLE vehicle away from home is ordered home. Travel counts as units moved.
   `rebalance_mode="none"`: no repositioning.
3. Nothing else: no forecasting, ML, ACI, bidding or min-cost flow.

*Why this is fair:* without return-home, A0's fleet would simply drift to wherever demand last occurred, making
the baseline a strawman. With it, A0 is a sensible "restore the historical layout" policy, and both variants
are reported.

## 8. Metrics (`evaluation/metrics.py`)

Primary: total requests, served, unmet (and incl. pending), average and 95th-percentile response time,
units moved, zone-wise unmet. Secondary: service rate, unmet rate, utilization, zone-wise served, average
waiting time, worst-zone unmet share.

* **units moved** = dispatch trips with travel time > 0 + repositioning trips (zero-length trips are not counted).
* **utilization** = vehicle-steps in SERVING or TRAVELLING ÷ (fleet × horizon), state recorded at the end of each step.
* **worst-zone unmet share** = max over zones of (unmet + pending)/requests (zones with no requests count as 0).
* Undefined averages (e.g. response time with zero served requests) are `NaN` (`null` in JSON), never 0.
* Helpers (unit-tested on synthetic numbers): `improvement_percent` (A0 = 0 → 0 if A1 = 0, else −inf),
  `adaptation_time` (steps until the smoothed series re-enters ±10 % of its pre-shock level after leaving it;
  `None` if never; 0 if it never left), `gap_closed` (NaN if A0 = clairvoyant), `paired_bootstrap_ci`.

## 9. PettingZoo wrapper (`environment/pettingzoo_env.py`, D9)

`MavryxParallelEnv` (ParallelEnv), 8 agents `zone_A … zone_H`.

* **Action:** `Discrete(fleet_size + 1)` = desired number of units in the agent's own zone. Targets are normalised to sum
  to the fleet size (largest remainder; all-zero → uniform), then AVAILABLE vehicles from surplus zones are matched to
  deficit zones by minimum travel time (ties: lower source zone, lower destination zone, lowest vehicle id).
* **Observation:** `Box(float32, shape=(6,))` = `[own arrivals at this step, own pending, own idle units,
  own units en route to zone, fleet-wide idle units, step/horizon]`.
* **Reward:** minus the number of the zone's requests that expired this step. **Truncation** at the horizon for all
  agents; never terminated. `reset(seed=s)` regenerates the trace from `s`.
* Initial layout: A0 historical-share allocation. The core simulator does not import the wrapper.

## 10. Install, run, test

```bash
pip install -r requirements.txt
python main.py                                   # demo: seed 7, 20 ambulances, 200 steps, A0 return_home
python main.py --policy a0_none --fleet-size 12 --horizon 300 --seed 3
python main.py --shocks my_shocks.json           # or --no-shocks
python calibrate.py --seeds 30                   # writes results/calibration.json
python -m pytest -v
```

Outputs in `results/`: `simulation_history.csv`, `zone_metrics.csv`, `summary_metrics.json`, `demand_unmet.png`
(and `calibration.json` from `calibrate.py`).

## 11. Calibration results (A0 only, 30 seeds 0–29, `python calibrate.py --seeds 30`)

Settings chosen (base rates ×2 of the first draft, `max_wait = 4`, `service_duration = 3`; total base rate
2.64 requests/step): shocks = **SPIKE ×10 in zone E (steps 80–129)** and **RAMP 1→5 in zone C (steps 100–159, then
held)**. The first draft (×3 spike / ×2.5 ramp, `max_wait = 8`) raised A0 unmet demand to < 1 request per run, so the
multipliers were increased and `max_wait` reduced until the shock effect was clearly visible.

| Check | Result |
|---|---|
| No shock: pre-shock (steps 0–79) utilization | 0.545 (target 0.50–0.60) |
| No shock: A0 unmet incl. pending (mean per run) | 0.0 of ≈531 requests |
| Demo shocks: unmet before shock | 0.0 |
| Demo shocks: unmet after shock start | 57.1 (59.1 incl. pending) of ≈852 requests → **6.9 %** |
| Fleet 100: unmet | 0.0 (utilization 0.08) |
| Fleet 1: unmet | 792.9 of 851.8 → **93.1 %** |

**Harness check — `return_home` vs `none`** (30 paired seeds; *not* a result for the proposal):

| metric | return_home | none | diff (rh − none), 95 % bootstrap CI |
|---|---|---|---|
| unmet incl. pending | 59.07 | 57.47 | +1.60 [−0.37, +3.70] (not distinguishable from 0) |
| units moved | 261.7 | 190.8 | +70.9 [+61.7, +80.6] |
| utilization | 0.809 | 0.748 | — |

So under this calibration the return-home rule costs ~71 extra trips per run and does not measurably reduce
unmet demand. Note the average utilization in the shock phase is high (≈0.8), which is the intended stress.

Demo run (seed 7, `python main.py`): 894 requests, 824 served, 70 unmet, 0 pending, mean response 2.02,
p95 response 5.0, 301 units moved (224 dispatch + 77 repositioning), utilization 0.861.

## 12. Implemented vs planned

| Item | Status |
|---|---|
| Travel matrix, Poisson demand + SPIKE/COLLAPSE/RAMP, seeded pre-generated traces | Implemented, tested |
| Core simulator with shared dispatch, no-recall, D5 event order, oracle hook | Implemented, tested |
| `AllocationPolicy` interface | Implemented |
| A0 baseline (`return_home` / `none`) | Implemented, tested |
| Metrics, `improvement_percent`, `adaptation_time`, `gap_closed`, paired bootstrap | Implemented, tested on synthetic data |
| `run_episode`, `run_paired` (30-seed default), calibration, CLI runner, CSV/JSON/PNG | Implemented |
| PettingZoo ParallelEnv wrapper | Implemented; `parallel_api_test` executed and passed |
| Quantile forecaster, ACI calibration, Poisson fallback, reliability monitoring | **Planned (A1), placeholders only** |
| Marginal-value bids, rolling-horizon OR-Tools min-cost-flow coordinator | **Planned (A1), placeholders only** |
| Clairvoyant benchmark (`gap_closed` input) | **TODO Day 2** — hook exists, benchmark not written |
| BOCPD, fairness constraints, NYC taxi data, web dashboard | Out of scope |

## 13. A1 architecture (planned, not built)

Per-zone quantile forecasts of arrivals → ACI-adjusted prediction intervals → reliability monitor that falls back to
a Poisson forecaster when calibration degrades → each zone computes marginal-value bids for extra units → a coordinator
solves a rolling-horizon min-cost flow (OR-Tools) over AVAILABLE vehicles and emits `RepositionOrder`s. A1 only implements
`AllocationPolicy`; it plugs into the same simulator and dispatch rule as A0.

## 14. Known limitations

* **No A1 numbers.** The A0 rebalance comparison is a harness check only.
* Travel times and rates are illustrative, not calibrated to a real city.
* Dispatch ignores deadlines (a far vehicle may be sent to a request that will be late); this is shared by all policies.
* SERVED means "assigned within the horizon"; a service finishing after the horizon is still counted served.
* Utilization counts repositioning travel as busy time.
* `units_moved` treats all trips equally regardless of travel length.
* With a single seed the metrics are noisy; use `run_paired` with ≥ 30 seeds for any comparison.
* `triangle_violations` is O(n³) (fine for 8 zones).
* The PettingZoo wrapper accesses a private simulator field (`_step_expired`) for the reward.
* Clairvoyant benchmark: **TODO (Day 2)**.



## 15. Day 2 (29 Nov 2026) - A1, coordinator, evaluation

### What changed / implemented vs planned
| Item | Status |
|---|---|
| `dispatch_feasible_only` (default True; False = Day-1 behaviour), tests for both | Implemented. **Supersedes section 5**: dispatch is now deadline-aware. A0 numbers in section 11 are Day-1; Day-2 A0 calibration (30 seeds, demo shocks): unmet 72.7 incl. pending (8.5%), no-shock 0.2, fleet 100: 0.0, fleet 1: 792.4 (93%); return_home vs none: 72.7 vs 69.6 (diff +3.07, CI [+0.30, +5.90], return-home is slightly *worse*), units moved 257 vs 167. |
| Public `Simulator.expired_last_step()` (PettingZoo wrapper no longer reads `_step_expired`) | Implemented |
| `StepObservation` gained observable `pending_deadlines`, `service_duration`, `max_wait` (no future demand) | Implemented |
| `evaluation/scenarios.py`: TUNING + 6 held-out families, seed split (tuning 1000-1029, eval 0-29) | Implemented |
| Belief interface (`forecasting/belief.py`): OracleBelief, NominalBelief; leak-guard tests | Implemented |
| Coordinator (`optimization/coordinator.py`): time-expanded min-cost flow, no-recall, greedy fallback + counters, approximate prices | Implemented with both backends: `ortools` `SimpleMinCostFlow` and `networkx.network_simplex` (exact). OR-Tools was blocked by Windows Application Control at the start of Day 2 (early development used networkx) but loaded later in the session; the cross-check test (identical cost on both backends) passes and 8 replayed evaluation cells match exactly. The stored 2,100-run evaluation did **not record** its backend; solve times (1.7-2.5 ms vs ~7 ms for networkx) indicate OR-Tools. Prices are approximate, not duals. |
| Quantile forecaster | Implemented as a **pure-NumPy pooled linear quantile regression (IRLS)**, not scikit-learn (its native extension is blocked here). |
| Poisson EWMA fallback, ACI (per zone x horizon, randomized-PIT coverage), reliability monitor, bids, ZoneAgent, CalibratedQuantileBelief, A1Policy with flags | Implemented |
| NominalPlanner, GreedyDemand, Oracle, ablations (A1_noACI, A1_horizon1, + noReliability, noQuantiles) | Implemented |
| Stage E side-by-side replay | **Not done** |
| BOCPD, fairness, real data, web dashboard | Out of scope |

### Design notes that matter
* **Planner v1 -> v2.** v1 gave each unit one exit arc to the sink valued with an S-step demand window; overlapping windows counted requests up to 3x, and the clairvoyant Oracle was *worse* than A0 on TUNING (-6%). v2 uses *service arcs* `(z,k)->(z,k+S)` valued with that step's demand `P(D>u)`; a unit that serves is busy S steps and then re-enters the flow. This deviates from the "value arcs to a sink" sketch.
* ACI state is unbounded below (standard ACI); the forecast uses `max(alpha,0)` and reported coverage is for the distribution actually used.
* Success criterion (predefined, `evaluation/day2_report.py`): C1 unmet CI excludes 0 AND C2 faster adaptation after first shock (censored).

### Scenario edit log (A0 / Oracle evidence only; sweeps on tuning seeds 1000-1009)
* **TUNING** - SPIKE E x10 -> x6; RAMP C end multiplier 5 -> 3. At x10/x5 the fleet was saturated (~16.5 of 20 units serving, 0.5 idle): oracle headroom 12% (and 6% of A0 unmet gap in the first draft).  At x6/x3 oracle headroom is 33% (A0 24.0 vs oracle 16.1 unmet on tuning seeds 1000-1009).
* **LARGER_SPIKE** - SPIKE D x14 -> x12. x14 saturated the fleet (headroom 17%); x12 gives ~20% headroom with A0 unmet ~40/run, still 2x the TUNING spike intensity.
* **MULTI_ZONE_SIMULTANEOUS** - SPIKE B,F,G x6 -> x4. x6 had 6.3% headroom (< 10%, saturated); x4 gives ~26% headroom, A0 unmet ~19/run.
* **COLLAPSE** - added SPIKE x3.5 on the non-collapsed zones B,D,F,G,H during the collapse. Pure collapse (A,C,E x0.1) left A0 with 0.2 unmet/run: no scarcity, nothing to demonstrate (percent headroom meaningless).  Demand now *relocates*: x3.5 gives A0 ~15 unmet/run, ~42% headroom.
* **GRADUAL_DRIFT** - RAMP H 1->6 became 1->10; added RAMP F 1->6; E ramp down to 0.3 kept. A0 unmet was 2.3/run (trivial).  Stronger drift gives A0 ~45/run, ~28% headroom.
* **SHOCK_PLUS_DRIFT / LONG_HORIZON_REPEATED** - unchanged. Already had 50% / 32% headroom and 20-50 A0 unmet per run.

Initial vs final headroom tables: `results/headroom_initial.csv`, `results/headroom.csv` (final: 21-50% headroom, A0 unmet 13-51 per run).

### Results summary (seeds 0-29; full tables in `results/day2_summary.md`)
A1 passes the predefined criterion in **2/7** scenarios (TUNING, SHOCK_PLUS_DRIFT); fails in LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, COLLAPSE, GRADUAL_DRIFT (C1 ok, C2 fails), LONG_HORIZON_REPEATED. A1 is **not** distinguishable from A0_none (no-return) in most scenarios, and the simpler NominalPlanner is nominally better than A1 in all 7. The gains over A0 are mostly from not returning home. ACI keeps coverage at 0.80-0.82 (target 0.80) but this did not reduce unmet demand. 0 solver fallbacks in 2,100 runs; mean solve time ~1-4 ms (OR-Tools, inferred). scikit-learn is still blocked, so the quantile model remains NumPy linear quantile regression. Tuning (TUNING, seeds 1000-1029) log: `results/a1_frozen_config.json`.

### How to run
```bash
python -m pytest -v                  # 116 tests (1 skipped-if-no-OR-Tools test counts as skipped)
python headroom.py                   # Stage A5 headroom table (A0 vs Oracle)
python stage_b.py                    # Stage B: NominalPlanner vs A0 on TUNING, tuning seeds
python run_day2.py eval              # Stage D: all scenarios x policies x seeds 0-29 (~15 min, 6 workers)
python run_day2.py report            # summary CSVs
python run_day2.py figures           # figures in results/
python make_summary_md.py            # results/day2_summary.md
```


## 16. Day 3 - reproducibility, change detection, misspecified demand, honest framing

Full write-up: **`results/day3_summary.md`** (tables with 95% paired-bootstrap CIs, win/tie/loss, abstract-to-result mapping, suggested abstract/pitch wording, limitations).

**Headline (read this first).** Primary baselines are now **A0_none** (no repositioning) and **NominalPlanner** next to A0 (return-home). After the dispatch-rule change A0 (return-home) is slightly *worse* than A0_none, so "A1 beats A0" must **not** be read as "A1 beats a good simple baseline":
A1 beats A0 significantly in 4/7 scenarios, but ties A0_none in 6/7 (loses in LARGER_SPIKE) and ties NominalPlanner in 6/7 (loses in COLLAPSE). Day-2 numbers are unchanged.

| Stage | Result |
|---|---|
| 1 Reproducibility | Day-2 re-run on OR-Tools 9.15 is identical in all 2,100 cells (the stored run used OR-Tools). OR-Tools vs networkx give different plans in 120/210 planner cells (tie-breaking; aggregate effect within noise; A1 differs in 1/70). Backend/version/Python recorded per episode; explicit backend, no silent fallback; `requirements.txt` pinned; `ENVIRONMENT.md`. |
| 2 Move-penalty diagnostic | On tuning seeds A1 makes ~1.5 repositioning trips/run (almost A0_none) and ties it; the Day-2 loss in LARGER_SPIKE is a few trips changing trajectories. No hyperparameter changed, no v2 file. |
| 3 Change detection (NEW) | Poisson CUSUM; spike delay 1.6-7.4 steps (100% detected), 0.4 false alarms/100 steps on no-shock data; **no gain** in unmet or adaptation (Nominal_cd is worse than NominalPlanner on TUNING). Diagnostic (tuning seeds 1000-1029, OR-Tools): a planner told the true current rate (no foresight) recovers about 8.5% of the A0_none-to-Oracle gap at the Oracle's own move cost 0.1 (20.00 vs A0_none 20.47 vs full Oracle 14.97); 19.90, about 10%, is the best of four move costs. The rest of the gap also includes the Oracle's knowledge of the realised Poisson noise, so it is not all shock anticipation. [corrected 8 Dec 2026, results/errata.md] Frozen in `results/a1_frozen_config_v3.json`. |
| 4 Misspecified demand (**EXPLORATORY, post-hoc**) | OVERDISPERSED / BURSTY / NOISY_RATE: A1, A1_noACI, A1_cd tie NominalPlanner and A0_none; the hypothesis "calibration helps when the model is wrong" is not supported. |
| 5 Robustness | Fleet 14/20/26, travel x0.7/x1.3, max_wait 3/4/6: ranking stable; A1 beats A0_none significantly only at travel x1.3. |
| 6 Framing | `results/day3_summary.md` sections 7-10. The abstract text was not available to me; mapping uses the claims implied by the task/README. |
| 7 Replay figure | `results/fig_replay.png` (static frames, seed 0, TUNING; generated with `MAVRYX_BACKEND=networkx` because OR-Tools was blocked again at that moment). It shows the Oracle stationing units in zone E before the spike while the others react. |

**Environment caveat:** OR-Tools is intermittently blocked by a Windows Application Control policy on this machine. All evaluation CSVs were produced while it was loadable (each row records `ortools 9.15.6755`); the library raises `BackendUnavailableError` instead of silently switching.

Not done / caveats: BOCPD (CUSUM used instead); the collapse branch of the detector is disabled; scikit-learn still blocked (NumPy linear quantile regression).

### Commands
```bash
python -m pytest -v                                   # 149 tests: 148 passed + 1 skipped (OR-Tools cross-check) while OR-Tools is blocked; conftest then selects networkx explicitly
python run_day2.py eval day2_metrics_rerun_ortools.csv           # Stage 1 re-run (~11 min)
MAVRYX_BACKEND=networkx python run_day2.py eval day2_metrics_networkx_planners_seeds0-9.csv 10 NominalPlanner,A1,Oracle
python diag_larger_spike.py                           # Stage 2 (tuning seeds)
python diag_current_rate.py                           # Stage 3 diagnostic (tuning seeds)
python run_day3.py eval_cd; python run_day3.py eval_noshock; python run_day3.py eval_expl; python run_day3.py eval_robust
python headroom_exploratory.py                        # Stage 4 headroom (A0 vs Oracle)
python make_day3_md.py                                # results/day3_summary.md (tables from the CSVs)
python make_replay.py                                 # Stage 7 figure
```

---

# Interactive prototype (added 8 Dec 2026)

A browser demonstration of the research code for the Techfest finals. A local Python server
(`prototype/server.py`) steps the **unchanged** simulator, policies and coordinator. A page in the
browser shows the zones, the ambulances, each policy's unmet requests and repositioning moves as they
happen, and a panel with the stored 30-seed results and their intervals. Several policies (A0, A0_none,
NominalPlanner, A1, A1_cd, and the clairvoyant Oracle as a reference) run in lock-step on one shared demand
trace. Recorded sessions replay saved runs without any solver. Details: `prototype/README.md`. Demo-day
checklist and recovery steps: **`prototype/RUNBOOK_demo.md`**.

## Commands (Windows, from the project root)

| Task | Command |
|---|---|
| Start (opens the browser; port 8765 or the next free one) | `start_demo.bat` (presenter mode: `start_demo.bat --present`), or `python -m prototype` |
| Stop / restart | `demo_stop.bat` / `demo_restart.bat` |
| Self-check (about 15–20 s, must end with `RESULT: PASS`) | `demo_selfcheck.bat`, or `python -m prototype.selfcheck` |
| Recorded mode (saved sessions only, no solver, no numpy) | `demo_recorded.bat`, or `python -m prototype --recorded` |
| Offline install on a new laptop, from the bundle's `wheelhouse/` | `demo_install_offline.bat` (`demo_install_offline.bat tests` also installs pytest) |
| Build the offline bundle (ZIP in `prototype/dist/`, not committed) | `python -m prototype.make_bundle` |
| Pre-existing research tests | `python -m pytest tests --ignore-glob="*test_prototype*"` |
| Prototype tests (headless Edge or Chrome needed for the browser tests) | `python -m pytest tests/test_prototype*.py` |
| Soak tests (about 5 min; skipped unless enabled) | set `MAVRYX_SOAK=1`, then `python -m pytest tests/test_prototype_soak.py` |
| Parity against the stored evaluation (42 cells) | `python -m prototype.parity` (`--backend networkx` for the fallback solver) |

Generated files go to `prototype/logs/`, `prototype/run/`, `prototype/wheelhouse/` and `prototype/dist/`.
They are not committed (see `.gitignore`).

## Scope (what the prototype does and does not show)

The prototype **displays** the research results. It is not new evidence. Every run is a simulation with
synthetic demand; no real data is used. The page's results panel quotes only the stored evaluation, from
`results/final_tables.md`:

- A1 had significantly fewer unmet requests than the return-home baseline A0 in 4 of 7 scenarios (paired 95% bootstrap CI, 30 seeds, Day 3 table) and tied in 3. COLLAPSE is borderline: its lower bound is 0.00-0.07 depending on the bootstrap draw (`results/bootstrap_sensitivity.md`).
- Against no repositioning (A0_none) and against a nominal-forecast planner, it tied in 6 of 7 and lost in 1.
- The pre-set success criterion was met in 2 of 7 scenarios.

A single live run can go either way. Change detection is a Poisson CUSUM (A1_cd); BOCPD was not implemented.
Early warning (A2, Day 4) is not part of the demonstration, and A2 and A1_cd never run together. The per-zone
prices shown are approximate unit prices output by the coordinator, not exact dual prices and not a planning
input. The Oracle is a clairvoyant benchmark, not a guaranteed lower bound. Fairness objectives and
real-data (NYC taxi) replay were not built.

Stored live runs were made with OR-Tools 9.15.6755. If OR-Tools cannot load, the page says
"SOLVER FALLBACK" and uses NetworkX. A NetworkX run can then end a few units away from the stored values:
32 of 42 parity cells matched exactly, against 42 of 42 with OR-Tools.

**Corrections to earlier sections of this file.** Wrong statements in the sections above were corrected in
place on 8 Dec 2026 and are marked "[corrected 8 Dec 2026]": Day 4 "not run", and the "~90% is foresight"
diagnostic. Every erratum, with the original wording and the stored evidence, is in **`results/errata.md`**. The
historical reports in `results/` are left unchanged.
- Every number to quote, with its source, is in **`results/final_tables.md`** (machine-readable: `results/final_numbers.json`).
- Wording problems and conflicting values are listed in `results/claims_audit.md` and `results/consistency_report.md`.
