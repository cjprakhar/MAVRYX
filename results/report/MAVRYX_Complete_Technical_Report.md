# MAVRYX: Uncertainty-Aware Multi-Agent Resource Allocation Under Changing Demand

**Complete technical report.** Theme 4, Problem 7: "Splitting a Shared Resource When Demand Keeps Changing". Team MAVRYX. IIT Bombay Techfest, Perceptron Hackathon 2026 (finals 15–18 December 2026).

Report written 9 December 2026 from the repository `D:\iitb project\MAVRYX` at git HEAD `0e54504` (master, 6 Dec 2026) plus the uncommitted prototype and Step 6–7 files present in the working tree on that date. No experiment was rerun for this report. The figures in `results/report/figures/` were regenerated from stored files by `results/report/scripts/make_report_figures.py`, which only reads stored data.

**How to read the numbers.**
- "Unmet" is unmet requests **including those still pending** at the end of a run (`unmet_including_pending`), mean per run over 30 paired seeds, unless stated otherwise.
- Every number is given with its solver backend, seed set and scenario.
- Differences are written as *reference − policy*, so a **positive** difference means the policy had **fewer** unmet requests.
- WIN / tie / LOSS means the 95% paired percentile bootstrap interval lies entirely above 0 / contains 0 / lies entirely below 0.
- Where something could not be checked, the text says **NOT VERIFIED** and names what is missing.

Single sources of numbers: `results/final_numbers.json` and `results/final_tables.md`. Corrections to older documents: `results/errata.md` (E1–E6). Appendix D maps every number in this report to its source file.

---

## Contents

0. One-page summary
1. Problem and scenario; proposal versus what was built
2. System architecture
3. The simulator
4. Policies
5. Human-review layer and replay (Day 4B)
6. Evaluation methodology
7. Results by stage
8. The interactive prototype
9. Verification and reproducibility
10. Limitations and honest scope
11. Project history
12. Appendices A–D

---

## 0. One-page summary

**What the project is.** MAVRYX studies how a finite fleet (20 ambulances) should be repositioned across 8 zones when demand changes suddenly (spikes, collapses) or gradually (ramps). Dispatch to requests is identical for every policy. Policies only decide where **idle** vehicles wait. Everything is simulated, with illustrative parameters and no real data.

**What was built.**
- A discrete-time simulator with shared dispatch, a no-recall rule and pre-generated, policy-independent demand traces, plus a PettingZoo `ParallelEnv` wrapper.
- Baselines: **A0** (historical layout, idle units return home), **A0_none** (no repositioning), **GreedyDemand**, **NominalPlanner** (Poisson recent-rate forecast + the same coordinator) and a clairvoyant **Oracle**.
- **A1**, the proposed agent: a pooled linear quantile forecaster written in NumPy; Adaptive Conformal Inference (ACI) per zone and horizon; a reliability monitor that blends towards a Poisson fallback; per-zone marginal-value bids V_u = P(demand + pending > u); and a rolling 6-step time-expanded min-cost-flow coordinator with OR-Tools or NetworkX as solver.
- **A1_cd**: A1 with a per-zone Poisson CUSUM change detector. BOCPD was **not** implemented.
- **A2**: A1 with synthetic early-warning signals, a logistic shock-probability estimator and a warning-mixture belief, with comparators `Nominal_warn` and `RiskHeuristic`. A1_cd and A2 are separate variants; no configuration runs both.
- A recommendation-card and approve / modify / delay / reject review layer, a replay renderer, and an interactive browser prototype that runs the unchanged research code.

**Main results (corrected wording).**
- **A1 vs A0 (return-home), 7 scenarios, OR-Tools 9.15.6755, evaluation seeds 0–29.** A1 had significantly fewer unmet requests than A0 in **4 of 7** scenarios (TUNING, COLLAPSE, GRADUAL_DRIFT, SHOCK_PLUS_DRIFT) and tied in 3. COLLAPSE is **borderline**: its lower bound is 0.00–0.07 depending on the bootstrap draw.
- **The pre-set success criterion** (paired CI against A0 excludes 0 **and** faster adaptation after the first shock) was met in **2 of 7** scenarios (TUNING, SHOCK_PLUS_DRIFT).
- **Against the stronger baselines A1 mostly ties.** Against `A0_none` it tied in 6 of 7 and lost in 1 (LARGER_SPIKE, −1.07 [−2.23, −0.03], borderline). Against `NominalPlanner` it tied in 6 and lost in 1 (COLLAPSE, −1.20 [−2.20, −0.17]). Most of A1's gain over A0 comes from not sending idle units home.
- **ACI** kept interval coverage at 0.80–0.82 against a 0.80 target. Removing ACI did not change unmet demand significantly in any scenario.
- **CUSUM (Day 3)** detected every spike, 1.6–7.4 steps after onset on average, with 0.17–0.40 false alarms per 100 steps. It gave no measurable gain in unmet demand.
- **Early warning (Day 4, preregistered, seeds 0–29).**
  - **H1** (A2 vs A1, moderate warnings, lead 5, pooled) and **H3** (A2 vs Nominal_warn) were **inconclusive** on both backends: H1 +0.42 [−0.54, +1.39] on NetworkX and −0.11 [−1.07, +0.84] on OR-Tools.
  - **H2** (false alarms cost extra trips and extra unmet requests) and **H4** (no gain at lead 0, a leak check) were **supported** on both backends.
  - With *clean* warnings A2 had fewer unmet than A1 at leads 2, 5 and 10. This is descriptive, not preregistered and uncorrected for multiple comparisons.
- **Oracle headroom.** The clairvoyant Oracle had 19–51% fewer unmet than A0 (OR-Tools, seeds 0–29). A1 closed 0.36 of the A0-to-Oracle gap on TUNING; A0_none closed 0.33.

**What is established.** On this simulator, with these illustrative parameters, A1 (forecast-driven min-cost-flow repositioning) had significantly fewer unmet requests than the return-home rule A0 in 4 of 7 scenarios (paired 95% bootstrap CI, 30 seeds, OR-Tools; COLLAPSE borderline). A1's calibrated-uncertainty machinery shows no measurable advantage over doing no repositioning (`A0_none`) or over a nominal Poisson planner (6 ties and 1 loss against each). Change detection works as a detector but not as an allocation improvement. Advance warning showed fewer unmet requests than A1 only with clean warnings, which is descriptive and not the preregistered test. False alarms have a measurable cost (H2, preregistered).

**What is not established.**
- That calibrated uncertainty improves allocation.
- That look-ahead (multi-step versus myopic planning) helps: the horizon-1 ablation turned out to be identical to `A0_none` and does not test this (errata E3).
- That early warning helps under the preregistered moderate-quality setting.
- Anything about real cities, real demand or human reviewers.

**What the prototype shows.** A local web page runs up to five policies in lock-step on one shared demand trace, with the Oracle as a reference line, A1's internals (forecasts, intervals, bids, approximate unit prices, moves, CUSUM state), what-if shocks and the stored 30-seed results with their intervals. It reproduces the stored OR-Tools evaluation exactly in 42 of 42 parity cells. It is a presentation of the research results, not new evidence.

---

## 1. Problem and scenario

### 1.1 The problem

Problem 7 asks for a multi-agent system that reallocates a limited shared resource as demand shifts, using some form of look-ahead. The published Minimum Viable is "a rule-based baseline allocator; one agent (RL or planning-based) that outperforms it when demand suddenly shifts". The stretch goals are an abrupt shock and a gradual drift in one run, and evaluation over long horizons (source: `results/perceptron_submission_verification.md`, Part 1).

MAVRYX frames this as flood or emergency response: 20 ambulances, 8 zones (A–H), integer travel times between zones, Poisson demand that changes through shocks. A good allocator must decide, every step, which **idle** vehicles to move and where, trading:
- the value of having a unit in a zone when demand arrives, against
- travel time (a moving unit is unavailable) and repositioning cost (moving too often "thrashes"),
- under uncertainty about where demand will be in the next few steps, which matters most exactly when demand changes.

It cannot recall vehicles that are travelling or serving, and it does not decide dispatch: the simulator always sends the nearest feasible free vehicle to a request.

### 1.2 The original proposal compared with what was built

Proposal: `MAVRYX_Abstract_Fixed.pdf` (2 pages; in the user's Downloads folder, outside the repository). Whether this is byte-for-byte the file submitted in Round 1 is **NOT VERIFIED**: `results/perceptron_submission_verification.md` records that the uploaded file is not visible and that this PDF is used as the proposal on the team's statement.

Status: **Built**, **Built, modified** (built differently from the proposal), **Replaced** (another method fills the role), **Partly**, **Not built**.

| # | Proposed item | Status | What exists, and why it differs |
|---|---|---|---|
| 1 | PettingZoo parallel-API grid-world, 8 zones, finite fleet, travel-time matrix | Built, modified | A custom simulator (`environment/simulation.py`) carries all evaluations; a separate PettingZoo `ParallelEnv` wrapper exists (`environment/pettingzoo_env.py`). Keeping dispatch inside one simulator made every policy share it exactly (decision D1). |
| 2 | Count-process demand with spikes, collapses, ramps | Built | `environment/demand_generator.py` |
| 3 | Thin adapter for an organiser environment | Not built | No organiser environment was identified (`perceptron_submission_verification.md`, Part 2: "Not found"). |
| 4 | Quantile regression on recent demand and time features, one pooled model, sliding-window retraining | Built, modified | **Linear** quantile regression by IRLS in pure NumPy (`forecasting/quantile_forecaster.py`). scikit-learn's native extension was blocked by a Windows Application Control policy on the development machine. Features are lags, moving averages, trend, horizon and a zone-scale term; no clock or calendar features. |
| 5 | Poisson fallback at cold start | Built | `forecasting/poisson_fallback.py` (Poisson EWMA) |
| 6 | Online calibration with ACI | Built | One ACI state per (zone, horizon); randomized PIT for integer counts (`forecasting/calibration.py`) |
| 7 | Reliability monitoring of calibration errors and coverage | Built | `ReliabilityMonitor`; low reliability blends the forecast towards the Poisson fallback |
| 8 | Marginal-value bids P(D > u) | Built | `optimization/bidding.py`; pending requests are added to demand |
| 9 | Rolling-horizon min-cost flow in OR-Tools on a time-expanded network, convex arc costs | Built, extended | `optimization/coordinator.py`; OR-Tools `SimpleMinCostFlow` **or** `networkx.network_simplex`, chosen explicitly. "Value arcs to a sink" were replaced by service arcs (section 4.5.5). |
| 10 | Dual prices as interpretable per-zone unit prices | Built, modified | Neither backend exposes exact duals. `Plan.prices` is an **approximate** unit price, a coordinator **output** that is never a planning input. |
| 11 | Repositioning cost and no-recall rule | Built | Move penalty per move arc; `InvalidOrderError` for non-available vehicles |
| 12 | Greedy fallback for solver trouble | Built | `Coordinator.greedy_orders`; 0 fallbacks in every stored evaluation |
| 13 | A0: historical-share allocation, nearest free unit dispatch | Built | `evaluation/baseline.py`; `A0_none` (no repositioning) was added as a stronger baseline |
| 14 | Comparators: greedy nearest-demand; nominal forecast + planner; A1 without ACI; A1 with horizon 1; clairvoyant benchmark | Built | `GreedyDemand` repositions towards recent demand; `NominalPlanner`; `A1_noACI`; `A1_horizon1`; `Oracle`. The horizon-1 ablation turned out not to test look-ahead (errata E3, section 7.1.4). |
| 15 | BOCPD-enhanced A1 (stretch iii, Gamma–Poisson) | **Replaced / Not built** | A per-zone **Poisson CUSUM** fills the change-detection role (`A1_cd`). It is not BOCPD. |
| 16 | Metrics: unmet, response time, units moved, adaptation time, gap closed; worst-zone share, coverage, solve time | Built | `evaluation/metrics.py` |
| 17 | BOCPD detection metrics | Replaced | CUSUM detection delay and false-alarm statistics (`evaluation/detection_stats.py`) |
| 18 | ≥ 30 paired seeds, bootstrap CIs, tune on one family, held-out families | Built | Tuning seeds 1000–1029 on TUNING only; evaluation seeds 0–29; six held-out scenario families |
| 19 | Stress tests over location, onset, magnitude, ramp, duration, reporting worst cases | Partly | The families differ in these, and fleet, travel time and wait limit were varied (Day 3 robustness). No systematic sweep or worst-case report was found. |
| 20 | Demo replaying A0 and A1 side by side | Built (prototype) | The Day 4B replay shows other policies; the interactive prototype runs A0 and A1 (and up to five policies) side by side on one trace (section 8). |
| 21 | Stretch (i): abrupt shock plus gradual drift in one run | Built | TUNING and SHOCK_PLUS_DRIFT |
| 22 | Stretch (ii): long-horizon repeated shifts | Built | LONG_HORIZON_REPEATED, 600 steps |
| 23 | Stretch (iv): max-min fairness constraint | Not built | Off the critical path in the proposal; not implemented |
| 24 | NYC TLC trip-data replay | Not built | No real data is used anywhere |
| — | **Added after the proposal** | | Synthetic early-warning signals, the A2 shock-probability estimator and mixture belief, `Nominal_warn`, `RiskHeuristic` (Day 4); recommendation cards, review layer, simulated reviewers, replay (Day 4B); an exploratory misspecified-demand family (Day 3, post hoc); the interactive prototype. |

---

## 2. System architecture

### 2.1 End-to-end data flow

Figure 2.1 (`results/fig_mavryx_architecture.png`; also `.svg`, `.pdf`) was drawn from the code at commit `0e54504`. I checked it against the modules named in section 2.3 and it matches:
- the inputs are simulated;
- A1_cd and A2 enter only at the per-zone distributions (A2 also lowers the move penalty while a zone is alerted);
- unit prices are drawn as an output only;
- the coordinator is labelled "OR-Tools or NetworkX".

One sentence in `results/architecture_figure_notes.md` is out of date: it says the A2 evaluation "has not been completed". The evaluation was run on 6 Dec 2026 (errata E2). The figure itself makes no performance claim.

![Figure 2.1. MAVRYX architecture (one planning step). Solid: base planner A1. Orange dashed: added by A1_cd. Violet dashed: added by A2. Dotted: reporting only.](../fig_mavryx_architecture.png)

*Figure 2.1. Source: `results/fig_mavryx_architecture.png` (notes: `results/architecture_figure_notes.md`).*

The same flow as a Mermaid diagram, with the class and function names in the code:

```mermaid
flowchart LR
  subgraph ENV["environment/ (simulator side)"]
    DG["demand_generator.generate_demand_trace\n(pre-generated [T,Z] Poisson counts)"]
    SIM["simulation.Simulator\nbegin_step(): arrivals, completions,\nexpiry, dispatch (nearest feasible)"]
    OBS["policy.StepObservation\n(past/present only)"]
    WS["earlywarn.signals.generate_warnings\n(A2 only; own RNG stream)"]
  end
  subgraph A1P["agents/ + forecasting/ (A1)"]
    QF["quantile_forecaster.QuantileForecaster\n(pooled linear QR, IRLS)"]
    ZA["zone_agent.ZoneAgent x8\nACIState x6, ReliabilityMonitor"]
    FB["poisson_fallback.PoissonEWMA"]
    CD["change_detection.ChangeDetectionBelief\n(A1_cd only)"]
    WM["earlywarn.belief.WarningMixtureBelief\n(A2 only)"]
  end
  subgraph OPT["optimization/"]
    BID["bidding.marginal_values\nV_u = P(D+pending > u)"]
    COORD["coordinator.Coordinator.plan\ntime-expanded min-cost flow, H=6\nOR-Tools | NetworkX"]
  end
  REV["review.reviewer.ReviewedPolicy\n(optional)"]
  MET["evaluation.metrics.compute_metrics\nexperiments / suite / day*_report"]

  DG --> SIM --> OBS --> QF --> ZA
  OBS --> FB --> ZA
  ZA --> CD -.-> BID
  ZA --> WM -.-> BID
  WS -.->|WarningHarness: WarningObservation| WM
  ZA --> BID --> COORD
  OBS --> COORD
  COORD -->|RepositionOrder list| REV --> SIM
  COORD -->|Plan.prices: output only| MET
  SIM --> MET
```

Per step: `Simulator.begin_step()` runs events 1–4 (arrivals, completions, expiry, dispatch) and returns a `StepObservation`. The policy's `reposition(obs)` returns orders for available vehicles. `Simulator.end_step(orders)` applies them and records history.

### 2.2 Research code and prototype code

| Layer | Packages | Status |
|---|---|---|
| Research code (committed, frozen behaviour) | `environment/`, `forecasting/`, `agents/`, `optimization/`, `earlywarn/`, `review/`, `replay/`, `evaluation/`, `visualization/`, top-level runners (`run_day2.py`, `run_day3.py`, `run_day4.py`, `main.py`, `calibrate.py`, `headroom*.py`, `diag_*.py`, `stage_b.py`, `make_*.py`) | Committed up to `0e54504` |
| Frozen configurations | `results/a1_frozen_config.json`, `results/a1_frozen_config_v3.json`, `results/a2_frozen_config_v1.json`, `results/day4_estimators.json`, plus `results/day4_hypotheses.md` | Committed; hashes checked (section 9.3) |
| Day 4 evaluation scripts and outputs | `results/day4_eval/` | **Untracked** in git on 9 Dec 2026 |
| Prototype | `prototype/`, `tests/test_prototype*.py`, `start_demo.bat`, `demo_*.bat` | **Untracked**; never edits research code; reads `results/` only |
| Step 6–7 audit documents | `results/final_numbers.json`, `final_tables.md`, `errata.md`, `claims_audit.md`, `consistency_report.md`, `oracle_reconciliation.md`, `bootstrap_sensitivity.*`, `results/scripts/` | Untracked |

### 2.3 Package and module map

| Path | Main classes and functions | Role |
|---|---|---|
| `environment/travel_matrix.py` | `TravelMatrix`, `DEFAULT_TRAVEL_STEPS`, `ZONE_NAMES` | Validated integer 8×8 travel times |
| `environment/demand_generator.py` | `Shock`, `ShockType`, `DemandConfig`, `DemandTrace`, `expected_rate_matrix`, `spawn_streams`, `generate_demand_trace`, `modulation_matrix` | Poisson (and exploratory non-Poisson) demand with shocks |
| `environment/policy.py` | `StepObservation`, `VehicleView`, `RepositionOrder`, `AllocationPolicy`, `largest_remainder` | Policy interface (D2) |
| `environment/simulation.py` | `Simulator`, `SimConfig`, `Request`, `Vehicle`, `SimulationResult`, `InvalidOrderError` | Core simulator, dispatch, no-recall |
| `environment/pettingzoo_env.py` | `MavryxParallelEnv`, `targets_to_orders` | PettingZoo wrapper |
| `evaluation/baseline.py` | `A0Policy` | A0 / A0_none |
| `agents/planner_policy.py` | `PlannerPolicy`, `NominalPlannerPolicy`, `OraclePolicy`, `CurrentRateOraclePolicy`, `GreedyDemandPolicy` | Shared planner and comparators |
| `agents/a1.py`, `agents/zone_agent.py` | `A1Policy`, `ZoneAgent` | A1 and its per-zone agents |
| `forecasting/quantile_forecaster.py` | `QuantileForecaster`, `fit_quantile_irls`, `make_features` | Pooled linear quantile regression |
| `forecasting/calibration.py` | `ACIState`, `ReliabilityMonitor`, `pit_value`, `respread_pmf` | ACI and reliability |
| `forecasting/calibrated_belief.py` | `A1Config`, `CalibratedQuantileBelief` | A1's belief |
| `forecasting/belief.py` | `OracleBelief`, `NominalBelief`, `CurrentRateOracleBelief` | Other beliefs |
| `forecasting/change_detection.py` | `CDConfig`, `PoissonCUSUM`, `ChangeDetectionBelief` | CUSUM (A1_cd, Nominal_cd) |
| `optimization/bidding.py` | `marginal_values`, `pending_credit`, `quantiles_to_pmf`, `poisson_pmf` | Bids |
| `optimization/coordinator.py` | `Coordinator`, `CoordinatorConfig`, `Plan`, `build_network`, `_solve_ortools`, `_solve_networkx` | Min-cost flow |
| `earlywarn/` | `config.WarningConfig`, `signals.generate_warnings`, `estimator.ShockProbabilityEstimator`, `belief.WarningMixtureBelief`, `policies.WarningHarness`, `policies.RiskHeuristicPolicy`, `evaluate`, `fa_sweep`, `report` | Day 4 early warning |
| `review/` | `cards.RecommendationCard`, `adapters.build_card`, `summary.summarise_card`, `reviewer.ReviewedPolicy`, `experiment` | Day 4B review layer |
| `replay/` | `trace.build_trace`, `render.render_frames/overview/html`, `run` | Day 4B replay |
| `evaluation/` | `scenarios`, `metrics`, `experiments`, `suite`, `policies_registry`, `day2_report`, `day3_report`, `detection_stats`, `run_meta` | Scenarios, metrics, harness, statistics |
| `prototype/` | `engine.Session`, `registry`, `overlay`, `recording`, `server`, `launch`, `selfcheck`, `parity`, `soak`, `benchmark`, `results_panel`, `explain`, `library`, `make_bundle`, `static/` | Interactive demonstration |

---

## 3. The simulator

### 3.1 Zones, fleet and travel times

- **Zones:** A–H (`ZONE_NAMES`, `environment/travel_matrix.py`).
- **Fleet:** 20 vehicles by default (`SimConfig.fleet_size = 20`). Deadline window `max_wait = 4` steps; service duration 3 steps (`SimConfig`, `environment/simulation.py`).
- **Travel matrix** (`DEFAULT_TRAVEL_STEPS`): integer steps, illustratively 1 step ≈ 2 minutes. The zones sit on a grid (A–C bottom row, D–F middle, G–H top) with time = ceil(0.8 × Euclidean distance), minimum 1.

|   | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| A | 0 | 3 | 5 | 3 | 4 | 6 | 5 | 6 |
| B | 3 | 0 | 3 | 4 | 3 | 4 | 5 | 5 |
| C | 5 | 3 | 0 | 6 | 4 | 3 | 6 | 5 |
| D | 3 | 4 | 6 | 0 | 3 | 5 | 3 | 5 |
| E | 4 | 3 | 4 | 3 | 0 | 3 | 3 | 3 |
| F | 6 | 4 | 3 | 5 | 3 | 0 | 5 | 3 |
| G | 5 | 5 | 6 | 3 | 3 | 5 | 0 | 3 |
| H | 6 | 5 | 5 | 5 | 3 | 3 | 3 | 0 |

`TravelMatrix` validates: square, zero diagonal, positive integer off-diagonal, symmetric unless `require_symmetric=False`. Triangle-inequality violations produce a warning, not an error.

### 3.2 Demand process

`count[t, z] ~ Poisson(base_rate[z] × multiplier[t, z])` (`environment/demand_generator.py`).
- Base rates `DEFAULT_BASE_RATES` = (0.40, 0.24, 0.36, 0.30, 0.50, 0.24, 0.36, 0.24) requests per step for A–H; total 2.64 per step.
- **SPIKE:** multiplier > 1 on the shock's zones for steps [start, start+duration).
- **COLLAPSE:** multiplier in [0, 1) for the window.
- **RAMP:** linear from `start_multiplier` to `end_multiplier` over the window, then `after="hold"` (keep the end value, the default) or `"revert"`.
- **Overlapping shocks multiply.** `expected_rate_matrix(config)` returns the true rates `[T, Z]`; a `DemandTrace` carries counts and rates.
- Exploratory count models (Day 3, post hoc): `negbin` (Poisson × Gamma, over-dispersed), `bursty` (two-state Markov-modulated Poisson) and `noisy` (lognormal rate noise per block). All draw from the same demand stream.

### 3.3 Scenarios

Defined in `evaluation/scenarios.py`. All parameters are illustrative. Parameters were edited only from A0 and Oracle evidence, never from A1 results (`SCENARIO_CHANGELOG`). Horizon 200 steps unless stated.

| Scenario | Role | Shocks |
|---|---|---|
| TUNING | The only scenario used for tuning (tuning seeds 1000–1029); evaluated on seeds 0–29 | SPIKE E ×6 steps 80–129; RAMP C 1→3 steps 100–159, then held |
| LARGER_SPIKE | Held-out | SPIKE D ×12 steps 60–119 |
| MULTI_ZONE_SIMULTANEOUS | Held-out | SPIKE B, F, G ×4 steps 70–119 |
| COLLAPSE | Held-out | COLLAPSE A, C, E ×0.1 and SPIKE B, D, F, G, H ×3.5, steps 70–129 (demand relocates) |
| GRADUAL_DRIFT | Held-out | RAMP H 1→10, F 1→6, E 1→0.3 over steps 40–159, held |
| SHOCK_PLUS_DRIFT | Held-out | SPIKE B ×8 steps 90–129 on RAMP G 1→5 over steps 50–169 |
| LONG_HORIZON_REPEATED | Held-out, **600 steps** | SPIKE E ×8 (80–119), SPIKE B ×8 (220–259), COLLAPSE A, C ×0.1 (300–359), SPIKE G ×8 (380–419), RAMP D 1→5 (450–529, revert) |
| NO_SHOCK | Day 4 only (false-alarm cost) | none |
| OVERDISPERSED / BURSTY / NOISY_RATE | Day 3, **exploratory, post hoc** | TUNING shocks with `negbin` k=1.5; `bursty` (3.0, 0.2, 5.0); `noisy` σ=0.6, block 10 |

### 3.4 Event order, dispatch and the no-recall rule

Within step *t* (decision D5, identical for all policies; `Simulator` docstring):
1. demand for step *t* arrives from the pre-generated trace (`deadline_step = t + max_wait`);
2. vehicles finishing travel or service update status and location;
3. pending requests with *t* > deadline expire and become UNMET;
4. dispatch matches AVAILABLE vehicles to pending requests;
5. the policy observes and issues repositioning orders for AVAILABLE vehicles;
6. history is recorded and the clock advances.

**Dispatch** (`Simulator._dispatch`, `_best_pair`):
- Repeatedly pick the (vehicle, request) pair with the smallest key (travel time, request arrival, request id, vehicle id).
- Since Day 2, `dispatch_feasible_only=True`: a vehicle is assigned only if it can reach the zone by the deadline. `False` reproduces Day 1 behaviour.
- A dispatched vehicle is TRAVELLING (or SERVING if already in the zone). After service it is AVAILABLE in the request's zone; there is no automatic return trip.

**No recall** (D4): `end_step` raises `InvalidOrderError` for an order to a vehicle that is not AVAILABLE, for unknown vehicles or zones, and for duplicate orders. `StepObservation.vehicles` reports a busy vehicle's destination zone, so policies cannot redirect it.

### 3.5 Served, unmet, pending

A request ends **SERVED** (a vehicle was assigned within the horizon, even if service finishes later), **UNMET** (deadline expired) or **PENDING** (still queued at the horizon). `evaluation/metrics.compute_metrics` asserts

  **total = served + unmet + pending**

and raises if it fails. The Day 4 integrity checks re-verified it on every one of the 6,300 rows per backend (`results/day4_eval/day4_reproducibility_report.md`). Comparisons use `unmet_including_pending` = UNMET + PENDING.

Other metrics (`compute_metrics`):
- average and 95th-percentile response time (arrival → vehicle on scene);
- waiting time;
- `units_moved` = dispatch trips with travel time > 0 + repositioning trips;
- utilization;
- worst-zone unmet share;
- service and unmet rates.

### 3.6 Random-number streams and pre-generated traces

- **Demand:** `spawn_streams(seed)` spawns independent generators from `numpy.random.SeedSequence(seed)`; stream 0 is demand. `generate_demand_trace` pre-generates the whole `[T, Z]` trace before the episode. It never depends on policy actions, so all policies on a seed face identical demand (paired evaluation). The Day 4 integrity check "identical demand across the runs of a cell" passed on both backends.
- **Policy-internal randomness** is separate:
  - ACI's randomized PIT uses `default_rng(A1Config.seed)`, reset each episode;
  - warning signals use `SeedSequence([seed, 0x5741524E])` ("WARN");
  - the estimator's training schedules use `SeedSequence([seed, 0x53434844])`;
  - the prototype's what-if overlay uses `SeedSequence([seed, 0x53484F43, step, zone, round(1000·m)])`.
- **Oracle hook:** `Simulator.oracle_demand_trace()` is the only route to future demand. It is used only by `OraclePolicy.bind_oracle` and the diagnostic `CurrentRateOraclePolicy`.

### 3.7 PettingZoo wrapper

`environment/pettingzoo_env.py`, class `MavryxParallelEnv` (a `ParallelEnv`), agents `zone_A … zone_H`.
- **Action:** `Discrete(fleet_size + 1)`, the desired number of units in the agent's own zone. Targets are normalised to the fleet by largest remainder; idle vehicles from surplus zones are then matched to deficit zones by travel time (`targets_to_orders`).
- **Observation:** `Box(float32, shape=(6,))`: own arrivals, own pending, own idle units, units en route, fleet-wide idle units, step/horizon.
- **Reward:** minus the zone's requests that expired this step (via the public `Simulator.expired_last_step()`).
- **Episode end:** all agents are truncated at the horizon, never terminated.
- The README records that `parallel_api_test` was executed and passed on Day 1. The evaluations do **not** use the wrapper; they call the simulator directly.

---

## 4. Policies

All policies implement `AllocationPolicy` (`initial_allocation`, `reposition`) and start from the same historical-share layout (`largest_remainder` over `DEFAULT_BASE_RATES`). They differ only in repositioning.

### 4.1 A0: return-home baseline

`evaluation/baseline.py`, `A0Policy(rebalance_mode="return_home")`, registered as `A0`.
- The initial layout is a largest-remainder apportionment of the fleet over historical demand shares; each vehicle's starting zone is its home.
- Every step, every AVAILABLE vehicle away from home is ordered home.
- No forecasting, optimisation or ML.

### 4.2 A0_none: no repositioning

The same class with `rebalance_mode="none"`, registered as `A0_none`: vehicles stay where their last service ended. After the Day 2 change to deadline-aware dispatch, A0 (return-home) turned out to be slightly **worse** than A0_none. The Day 2 calibration in README section 15 gives return-home vs none 72.7 vs 69.6 unmet, diff +3.07 [+0.30, +5.90] (demo shocks, seeds 0–29, A0 harness check). From Day 3 on, A0_none is treated as a primary baseline.

### 4.3 GreedyDemand

`agents/planner_policy.py`, `GreedyDemandPolicy(window=10)`.
- Target layout = fleet apportioned to the mean demand of the last 10 steps plus half the pending requests.
- Idle vehicles in surplus zones go to the nearest deficit zone.
- No forecast model, no uncertainty, no optimisation; not tuned.
- In the Day 2 evaluation (OR-Tools, seeds 0–29) its mean unmet was the highest of all ten policies in every scenario, for example 24.60 on TUNING against A0's 20.60. Means computed for this report from `results/day2_metrics_rerun_ortools.csv`; no interval was computed.

### 4.4 NominalPlanner

`NominalPlannerPolicy(window=20, CoordinatorConfig(horizon=6, move_cost=0.25))`, registered in `evaluation/policies_registry.py`. It is the same `PlannerPolicy` (bids → min-cost flow) as A1 with a `NominalBelief`: a Poisson whose rate is the mean of the last 20 observed steps, constant over the horizon. Window and move cost were chosen on tuning seeds 1000–1029 (Stage B). It isolates what A1's quantile model, ACI and reliability add over a plain Poisson forecast.

### 4.5 A1: the proposed agent

`agents/a1.py`, `A1Policy`. A `PlannerPolicy` whose belief is `CalibratedQuantileBelief` and whose bids come from eight `ZoneAgent`s. Frozen configuration: `results/a1_frozen_config.json` (frozen on TUNING, tuning seeds 1000–1029 only):
- horizon 6, γ = 0.05, α_target = 0.2;
- train window 120, retrain every 20, min_train 40;
- quantile levels 0.1/0.25/0.5/0.75/0.9;
- EWMA span 12, monitor window 30;
- **move cost 0.5**.

#### 4.5.1 Pooled NumPy linear quantile forecaster

`forecasting/quantile_forecaster.py`, `QuantileForecaster`.
- **One** linear model per quantile level, pooled over all zones and horizons h = 1..6.
- Features at origin *t*: `[1, lag1, ma3, ma10, ma_long(60), trend, h, h·ma3, h·trend, log1p(ma_long)]`, where trend = ma5 − mean of steps 10–20 back.
- Fitted by iteratively reweighted least squares on the pinball loss with a small ridge (`fit_quantile_irls`):

```python
# forecasting/quantile_forecaster.py (fit_quantile_irls, excerpt)
beta = np.linalg.solve(X.T @ X + R + 1e-9 * np.eye(d), X.T @ y)       # OLS start
for _ in range(n_iter):
    r = y - X @ beta
    w = np.where(r >= 0, q, 1.0 - q) / np.maximum(np.abs(r), eps)
    Xw = X * w[:, None]
    new = np.linalg.solve(X.T @ Xw + R + 1e-9 * np.eye(d), Xw.T @ y)
```

- Retrained every 20 steps on a sliding window of the last 120 origins.
- Predictions are clipped at 0 and sorted across levels (no quantile crossing).
- Before 40 observed steps it returns `None` and the zone uses the Poisson EWMA fallback.
- `optimization.bidding.quantiles_to_pmf` turns the five continuous quantiles into a discrete count pmf by monotone interpolation with bounded tails.

**Why not scikit-learn.** The proposal planned gradient-boosted quantile models. scikit-learn's native extension was blocked on the development machine by a Windows Application Control policy (module docstring; README). The linear IRLS model was written in NumPy instead. This is a documented deviation and a limitation.

#### 4.5.2 Adaptive Conformal Inference

`forecasting/calibration.py`, `ACIState`. There is one state per (zone, horizon): 8 × 6 = 48 states. The outcome for horizon *h* is known *h* steps after the forecast, and the state is updated with that delay (`ZoneAgent.observe`). The update rule is that of Gibbs and Candès (2021):

  α_{t+1} = clip(α_t + γ · (α_target − err_t), −1, 0.99),  err_t = 1 if the outcome fell outside the central (1 − α_t) interval of the base forecast.

```python
# forecasting/calibration.py (ACIState.update, excerpt)
cov = self.covered(u, alpha_used)
err = 0.0 if cov else 1.0
self.alpha = float(np.clip(self.alpha + self.gamma * (self.alpha_target - err),
                           ALPHA_MIN, ALPHA_MAX))
```

- **Integer counts:** coverage is scored with a randomized PIT u = F(y−1) + V·p(y), V ~ U(0,1), which is exactly uniform for a calibrated forecast. A fixed-endpoint interval over-covers integer counts.
- **How α changes the forecast:** `respread_pmf` re-spreads the base pmf with s = (1 − α_t)/(1 − α_target), so that the calibrated forecast's central 80% interval equals the base forecast's central (1 − α_t) interval. The forecast uses α_eff = max(α_t, 0); the state itself may go negative ("debt").
- Frozen γ = 0.05 (tuning stage 2: γ ∈ {0.005, 0.02, 0.05, 0.1} gave 20.37–20.50 unmet on tuning seeds, within noise; 0.05 was closest to the coverage target).

#### 4.5.3 Reliability monitor

`ReliabilityMonitor`, one per zone. It keeps the last 30 one-step outcomes (covered or not) and interval widths, and computes

  r_z = clip(1 − |coverage − 0.8| / 0.30, 0, 1),  with r_z = 0 until 10 outcomes exist.

The zone's demand pmf is then r_z · pmf_calibrated + (1 − r_z) · pmf_PoissonEWMA (`ZoneAgent.forecast`). At cold start the fallback is used alone. The monitor never widens intervals; ACI is the only widening mechanism.

#### 4.5.4 Marginal-value bids

`optimization/bidding.py`, `marginal_values`; `ZoneAgent.bid`. For zone *z* and plan step *k* (1..6):

  V(z, k, u) = P(D_{z,k} + pending_{z,k} > u) = 1 − CDF(u),  u = 0, 1, 2, …

This is the probability that the (u+1)-th simultaneously available unit in the zone still has a request to serve. It is non-increasing in *u* by construction, and `assert_nonincreasing` checks it. Each pending request is credited once, at k = min(H, deadline − t0) (`pending_credit`). A point forecast gives all-or-nothing values; a distribution gives graded values. This is the mechanism by which uncertainty was meant to change decisions.

#### 4.5.5 Time-expanded min-cost-flow coordinator

`optimization/coordinator.py`, `build_network`, `Coordinator.plan`.
- **Nodes:** (zone, k) for k = 0..H (H = 6), plus one sink.
- **Supply:**
  - +1 at (zone, 0) for each AVAILABLE vehicle;
  - +1 at (destination, max(1, free_step − t0)) for each busy vehicle that frees up within the horizon (no recall);
  - the sink absorbs the total.

| Arc | From → to | Capacity | Cost (× `COST_SCALE` = 10,000, rounded to integers) |
|---|---|---|---|
| stay | (z,k) → (z,k+1) | fleet | 0 |
| move | (i,k) → (j,k+τ_ij), if k+τ ≤ H | fleet | `move_cost` (A1: 0.5; NominalPlanner: 0.25; Oracle: 0.1) |
| value ("serve") | (z,k) → (z, min(k+S, H)), one per unit u | 1 | −V(z,k,u) (only while V > 0) |
| idle | (z,H) → sink | fleet | 0 |

- Because V is non-increasing in *u*, the parallel unit arcs form a convex cost and the problem remains an exact integer min-cost flow.
- A serving unit is busy S = 3 steps and then re-enters the flow.
- This replaced a first design with "value arcs to a sink". With overlapping S-step windows that design counted requests up to 3 times, and the Oracle was then worse than A0 on TUNING (README section 15, "Planner v1 → v2").
- **Rolling horizon:** each step, the flow on move arcs leaving k = 0 becomes `RepositionOrder`s (lowest vehicle id first within a zone). One step is executed, then the problem is re-solved. A1 plans a 6-step horizon.
- **Move penalty:** a constant cost per move arc that discourages thrashing. A1's 0.5 was chosen on tuning seeds. The tuning log notes a plateau for move cost ≥ 0.5, and at ≥ 0.8 A1 never repositions.
- **Approximate unit prices:** `Plan.prices[z]` is the value of the lowest-value value arc carrying flow in zone *z* (0 if none). It is computed **after** solving, it is **not** a dual variable, and nothing reads it to plan. It is shown on review cards and in the prototype as an output.
- **Guard:** if the solver raises, reports infeasible, or exceeds `time_budget_s = 0.5` s (checked after return), the step uses `greedy_orders` and the fallback is counted. Stored evaluations recorded **0 fallbacks** (Day 2: 2,100 runs; Day 4: evaluation and sweep on both backends).

#### 4.5.6 Solver backends: OR-Tools and NetworkX

- `ortools`: `ortools.graph.python.min_cost_flow.SimpleMinCostFlow` (version 9.15.6755 in all stored OR-Tools runs).
- `networkx`: `networkx.network_simplex` (version 3.6.1).

The backend is chosen explicitly: `CoordinatorConfig(backend=…)`, default from `MAVRYX_BACKEND`, otherwise `ortools`. If OR-Tools cannot be imported the coordinator raises `BackendUnavailableError`; there is no silent fallback in the research code. The prototype has its own visible `auto` fallback (section 8.7). Every episode records `solver_backend`, `solver_version` and `python_version`.

**Why results can differ.** Both backends solve the same exact problem and reach the same optimal cost; a cross-check test asserts identical cost. When several optimal flows exist they can return **different** optimal plans. The vehicles then stand in different places and the run diverges from that step on. Effects on the record:
- Day 4 run-by-run agreement (seeds 0–29, `results/day4_eval/day4_backend_comparison.md`):
  - identical in 100% of runs for the no-solver policies A0, A0_none and RiskHeuristic;
  - A1 148 of 150 and A1_cd 148 of 150;
  - A2 1,176 of 1,800;
  - NominalPlanner 45 of 150, Nominal_warn 468 of 1,800, Oracle 48 of 150.
- Every preregistered verdict was the same on both backends.
- OR-Tools was intermittently blocked by Windows Application Control on the development machine. This is why some runs (Day 4 tuning, Day 4B, the Day 3 replay figure) used NetworkX.

### 4.6 A1_cd and Nominal_cd: Poisson CUSUM change detection

`forecasting/change_detection.py`. Frozen in `results/a1_frozen_config_v3.json` (tuning seeds 1000–1029; the A1 part is identical to v1). Registered as `A1_cd` and `Nominal_cd`.

**Statistic.** Per zone, a one-sided log-likelihood-ratio CUSUM for a Poisson rate shift from λ0 to r·λ0:

  S⁺_t = max(0, S⁺_{t−1} + x_t · ln r − λ0 · (r − 1)),  alarm when S⁺ > h.

```python
# forecasting/change_detection.py (PoissonCUSUM.update, excerpt)
lam0 = max(self.base[z], c.min_rate)
if self.t_seen >= c.warmup:
    self.sp[z] = max(0.0, self.sp[z] + x[z] * np.log(c.ratio_up) - lam0 * (c.ratio_up - 1.0))
    ...
    if self.sp[z] > c.h:
        alarms.append((z, "up", t - int(self.run_up[z]) + 1))
```

- **Frozen parameters:** h = 8, r = 3, baseline EWMA span 40, λ0 floor 0.3, warm-up 20 steps, hold 20 steps, fast window 5, move-cost factor 1.0. `detect_down = false`: the collapse branch is **disabled**, because it was too slow and noisy at these sparse rates in a synthetic check.
- The baseline λ0 is a slow EWMA, frozen while the CUSUM is above 0.
- **On detection** (`ChangeDetectionBelief`):
  - the onset is estimated as *t* − run length;
  - both CUSUMs reset and the baseline is re-seeded from the post-onset mean;
  - for the next 20 steps the zone's belief is **replaced** by a Poisson whose rate is the mean count since the estimated onset (at most the last 5 steps);
  - the move-penalty factor applies while any zone is on hold, but the frozen factor is 1.0, so it does nothing.
- Orders still go through the same coordinator.

`Nominal_cd` applies the same wrapper to `NominalPlanner`. A1_cd is a variant of A1 **separate** from A2. CUSUM output does not feed A2, and no configuration runs both.

### 4.7 The Oracle (clairvoyant benchmark)

`OraclePolicy` (`agents/planner_policy.py`), registered with `CoordinatorConfig(horizon=6, move_cost=0.1)`.
- **What it knows:** `OracleBelief` gives a point mass on the **realised future counts** of the run for the next 6 steps, including the Poisson noise. The harness binds the trace explicitly through `Simulator.oracle_demand_trace()`. Nothing else can read the future, and a leak-guard test covers this.
- **Why it is not a guaranteed lower bound:** it uses the same rolling 6-step planner, the same shared dispatch and the same move penalty. It is a strong heuristic with perfect short-range information, not an optimal full-horizon policy. On a single seed it can do worse than another policy. For example, on TUNING seed 0 (OR-Tools) the Oracle had 13 unmet against A1's 12 (`results/prototype_final_state.md`, parity table).
- It is used for headroom (section 6.5) and as a reference line in the prototype, never as a policy.

**Diagnostic `CurrentRateOraclePolicy`** (Day 3, `diag_current_rate.py`): a planner told the **true current rate** (Poisson with the current step's true rate over the whole horizon): zero detection delay, no foresight. It is not deployable.

### 4.8 A2, Nominal_warn and RiskHeuristic: early warning (Day 4)

Frozen in `results/a2_frozen_config_v1.json` (tuning seeds 1000–1029, TUNING, NetworkX, before any evaluation seed was run with a warning-informed policy). Estimator coefficients are in `results/day4_estimators.json`.

#### 4.8.1 Synthetic early-warning generator

`earlywarn/signals.py`. This is the simulator side: it sees the true shock schedule.
- **Only SPIKE shocks have precursors.** RAMP and COLLAPSE produce none.
- **Latent intensity:** for a warned spike with onset T and lead L > 0, the intensity starts at T − L at 0.6, rises linearly to 1.0 at T and stays at 1.0 for 3 more steps (`persist_after`).
- **False alarms** are episodes of the same shape following no shock.
- **Spatial leak:** a fraction of a zone's intensity appears in zones within 3 travel steps.
- **Observable channels** per zone and step:
  - rain = max(0, 0.2 + s + noise);
  - water level (AR(1) of rain);
  - flood flag ~ Bernoulli(0.02 + 0.78 s);
  - road flag ~ Bernoulli(0.01 + 0.39 s);
  - incidents ~ Poisson(0.2 + 1.5 s).
- **Lead time 0:** real spikes produce nothing, so only false alarms and noise remain.

Presets (`earlywarn/config.py`; written before evaluation; illustrative):

| preset | miss rate | false-alarm rate (per zone per 100 steps) | noise sd | spatial leak |
|---|---|---|---|---|
| clean | 0.05 | 0.1 | 0.10 | 0.10 |
| moderate | 0.20 | 0.5 | 0.30 | 0.25 |
| poor | 0.40 | 1.5 | 0.60 | 0.40 |

Lead times evaluated: 0, 2, 5, 10 steps.

#### 4.8.2 Shock-probability estimator

`earlywarn/estimator.py`, `ShockProbabilityEstimator`.
- One logistic regression per k = 1..6 for P(a spike begins in (t, t+k]). It is shared by all zones and made monotone in k by a running maximum.
- Nine causal features: bias, rain, 3-step mean rain, water, 3-step sums of flood, road and incident signals, elevated-rain age, elevated flag.
- Fitted by damped Newton/IRLS with ridge 1.0 in NumPy, on **training seeds 2000–2099** with random training schedules (1–3 spikes at random zones, onsets 20–179, durations 20–60). No evaluation seed or held-out schedule is used.
- One model per (preset, lead).
- **Assumptions:** the operator knows the warning system's quality and typical lead, and shocks occur at roughly the training frequency. Neither is validated.
- Calibration on tuning-side data (`results/day4_calibration_summary.csv`): Brier skill at k = 6, maximum over leads, is 0.281 (clean, random schedules), 0.064 (moderate), 0.011 (poor); on the TUNING scenario 0.117 / 0.015 / 0.000.

#### 4.8.3 Mixture belief and policies

`earlywarn/belief.py`, `WarningMixtureBelief` wraps any belief:

  pmf[z,k] = (1 − π[z,k]) · base[z,k] + π[z,k] · shocked[z]

- `shocked[z]` is an equal-weight mixture of Poisson(base_rate[z] · m′) with m′ = 1 + (m − 1) · amp_scale for m ∈ {2, 4, 6, 10, 14}. This is a broad amplitude prior, not the magnitude of any evaluation scenario.
- π = min(1, strength · P(onset ≤ t+k)) when P(onset within 6) ≥ threshold, else 0.
- Estimates from up to `persist` earlier steps are carried forward (`AlertTracker`).
- While any zone is alerted, the coordinator's move penalty becomes `alert_move_cost`.
- Frozen: strength 2.0, threshold 0.05, amp_scale 1.5, alert_move_cost 0.05, persist 3.
- With no alert the wrapper changes nothing, so A2 behaves exactly like A1. This is the basis of the H4 sanity check.

The policies (`earlywarn/policies.py`):
- **A2** = frozen A1 + `WarningMixtureBelief`.
- **Nominal_warn** = frozen NominalPlanner + the same wrapper and parameters (the parameters were chosen on A2 only).
- **RiskHeuristic**: if a zone has p ≥ 0.2 it should hold 2 vehicles; idle vehicles are pulled from non-alerted zones, nearest first. No optimisation.

#### 4.8.4 Leak guards

- `WarningSignals` holds only observable arrays (no schedule). A policy only ever receives a `WarningObservation`: a read-only copy of values up to the current step, delivered by `WarningHarness.reposition`.
- `PrecursorTruth` (what actually happened) is test-side only.
- `StepObservation` exposes no future demand.
- **H4** (lead 0, no gain) is the empirical leak check: at lead 0, A2 runs were identical to A1 on every seed for all three presets, on both backends (difference exactly 0.00).

---

## 5. The human-review layer and replay (Day 4B)

### 5.1 Recommendation cards and templated summaries

`review/cards.py`, `review/adapters.py`. One `RecommendationCard` per planning step. It contains:
- zone states (idle, pending, en route);
- the forecast with its 80% interval;
- reliability;
- each proposed move with its reason, expected benefit and a confidence score;
- the approximate unit prices (outputs).

The confidence score is **hand-set, not fitted**: score = 0.5 · reliability + 0.5 · 1/(1 + width/2) (`confidence_score`). `review/summary.summarise_card` produces fixed-template plain-English sentences from a card. Adapters exist for NominalPlanner and A1 (`NominalAdapter`, `A1Adapter`). Other policies use a generic adapter that lists moves only. Fields a policy cannot provide are listed in `unavailable_fields`.

### 5.2 Reviewer interface

`review/reviewer.py`, `ReviewedPolicy(base_policy, reviewer)`, itself an `AllocationPolicy`.
- Each step it releases moves delayed at the previous step, calls the base policy, builds the card and asks the reviewer for one decision per proposed move: **approve**, **reject**, **modify** (destination and/or units; not the source) or **delay** (one step, without a second review).
- It validates all decisions (`InvalidDecisionError`; no-recall and fleet conservation re-checked by `validate_orders`), applies them and logs them as JSON lines.
- Only repositioning is reviewed; dispatch is not.
- Reviewers provided: `ApproveAllReviewer`, `RejectAllReviewer`, `ThresholdReviewer`, `DelayReviewer`, and `CommandLineReviewer`, a command-line prompt that approves or rejects a whole card. Per-move override is available through the Python API only. There is no web reviewer dashboard.

**Wrapper order with A2.** Use `ReviewedPolicy(WarningHarness(a2, signals), reviewer)`. The other order, `WarningHarness(ReviewedPolicy(a2, …))`, does not deliver warnings to A2, which then behaves like A1 (README). Limitations recorded in the README:
- no A2 review adapter is registered, so A2 cards list moves only;
- a threshold reviewer would reject every such move (confidence unknown);
- A2 is not registered in `evaluation.suite.make_policy`;
- `WarningHarness` records proposed moves, so `unnecessary_moves` is wrong when a reviewer changes them.

### 5.3 Simulated-reviewer experiment (exploratory)

`review/experiment.py`, outputs `results/day4b_review_table.csv` and `results/day4b_review_metrics.csv`.
- Design: scenarios TUNING and LARGER_SPIKE; policies A1 and A1_cd; reviewers none, approve-all, confidence thresholds 0.4 / 0.55 / 0.7, and a one-step delay; seeds 0–29 (2 × 2 × 6 × 30 = 720 runs).
- Backend **NetworkX 3.6.1**. The rows record `networkx`; A1 TUNING unmet is 17.57 here against 17.70 on OR-Tools.
- **The reviewers are scripts, not models of human behaviour.**

Results for A1 (difference = reviewed − unreviewed unmet per run; negative = fewer unmet with review; 95% paired bootstrap; uncorrected; exploratory):

| scenario | reviewer | runs identical to unreviewed | diff [95% CI] |
|---|---|---|---|
| TUNING | approve-all | 30 of 30 | 0.00 |
| TUNING | threshold 0.4 | 23 of 30 | +0.23 [0.00, +0.60] |
| TUNING | threshold 0.55 | 10 of 30 | +0.40 [0.00, +0.97] |
| TUNING | threshold 0.7 | 7 of 30 | +0.40 [−0.03, +1.00] |
| TUNING | delay 1 step | 7 of 30 | +0.10 [−0.07, +0.27] |
| LARGER_SPIKE | approve-all | 30 of 30 | 0.00 |
| LARGER_SPIKE | threshold 0.4 | 23 of 30 | −0.90 [−2.10, +0.07] |
| LARGER_SPIKE | threshold 0.55 | 10 of 30 | −1.07 [−2.27, −0.07] |
| LARGER_SPIKE | threshold 0.7 | 9 of 30 | −1.07 [−2.23, −0.07] |
| LARGER_SPIKE | delay 1 step | 9 of 30 | −0.33 [−1.17, +0.27] |

Reading:
- Approve-all is identical to no review, a correctness check.
- On TUNING, rejecting low-confidence moves did not reduce unmet demand.
- On LARGER_SPIKE, the two strictest thresholds had about 1 fewer unmet request per run, with upper bounds of −0.07. This matches the Day 2–3 finding that A1's few repositioning trips did not help on LARGER_SPIKE: rejecting them gives roughly the A0_none outcome.
- With 20 cells and no multiplicity correction, these are descriptive only.

![Figure 5.1. Simulated reviewers, A1.](figures/fig06_day4b_simulated_reviewers.png)

*Figure 5.1. Source: `results/day4b_review_table.csv` (policy A1). Exploratory; scripted reviewers; NetworkX 3.6.1; seeds 0–29.*

### 5.4 Replay

`replay/trace.py` (`build_trace`, `record_policy`) runs each chosen policy to the end on one seed and writes a per-step JSON trace. `replay/render.py` draws static frames, an overview PNG and one self-contained HTML page (`render_html`). Stored artefacts:
- `results/day4b_replay.html`, `results/day4b_replay_trace.json`, `results/day4b_replay_frames.png`, `results/day4b_replay_overview.png`;
- default policies A0_none, NominalPlanner, A1_cd and Oracle on TUNING seed 1000.

The HTML replay is read-only and contains no warnings. It is one illustrative run, not an evaluation. The earlier Day 3 replay figure `results/fig_replay.png` (TUNING seed 0, NetworkX) shows the Oracle stationing units in zone E before the spike while the other policies react.

---

## 6. Evaluation methodology

### 6.1 Seeds, scenarios and frozen configurations

- **Tuning:** TUNING scenario only, seeds 1000–1029 (`TUNING_SEEDS`). **Evaluation:** seeds 0–29 (`EVAL_SEEDS`). The A2 estimator is trained on seeds 2000–2099. Evaluation seeds were never used to choose parameters.
- **Held-out families:** LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, COLLAPSE, GRADUAL_DRIFT, SHOCK_PLUS_DRIFT, LONG_HORIZON_REPEATED. TUNING on seeds 0–29 is "tuning scenario, held-out seeds".
- **Frozen configurations and their hashes** (SHA-256 of LF-normalised content, first 16 hex digits; git blob first 10; source `results/day4_eval/day4_reproducibility_report.md` and `results/prototype_final_state.md`):

| file | SHA-256 (16) | git blob (10) | frozen on |
|---|---|---|---|
| `results/a1_frozen_config.json` | b50b664ccaeb4b21 | 2eb1db128c | TUNING, tuning seeds 1000–1029 |
| `results/a1_frozen_config_v3.json` | 2254640cec247ae9 | 1eebaa8d07 | same, before any `*_cd` evaluation run |
| `results/a2_frozen_config_v1.json` | 99d0d052a4211a35 | ece3788e6a | same, before any warning-informed evaluation run |
| `results/day4_estimators.json` | 71a4d44e2de68020 | ed3ffd1f92 | training seeds 2000–2099 |
| `results/day4_hypotheses.md` | 623dd83fc86d9233 | 6d241ea373 | committed 0e54504, 6 Dec 2026 06:45 +0530 |

### 6.2 Paired evaluation and paired bootstrap CIs

- Every policy runs on the same pre-generated trace for each seed, so differences are taken **per seed** and only then averaged.
- `evaluation.metrics.paired_bootstrap_ci(diffs, n_boot, alpha=0.05, rng)` resamples the 30 per-seed differences with replacement and returns the mean and the 2.5th and 97.5th percentiles of the resampled means.

Resample counts and generators used by the stored tables:

| table | code | resamples | generator |
|---|---|---|---|
| Day 2 (`day2_*.csv`) | `evaluation/day2_report.py` | 5,000 | one generator, seed 2026, shared across cells |
| Day 3 (`day3_7scen_table.csv`) | `evaluation/day3_report.py` | 5,000 | one generator, seed 99, shared across cells |
| Day 4 (`results/day4_eval/`) | `earlywarn/report.py` | 5,000 | seed 2026 |
| Bootstrap sensitivity (Step 7) | `results/scripts/bootstrap_sensitivity.py` | 20,000 | fresh `default_rng(s)` per cell, s = 0–9 |

**Seed sensitivity** (`results/bootstrap_sensitivity.md`).
- With 30 seeds of integer counts every bootstrap mean is a multiple of 1/30 ≈ 0.033, so interval bounds move in steps of 0.033.
- The Day 2 and Day 3 tables are two random draws of the same intervals. Both were reproduced exactly by the project's code.
- Over 10 bootstrap seeds × 20,000 resamples **no verdict changed**. Three cells are borderline (a bound within 0.05 of 0):
  - COLLAPSE A1 vs A0: WIN every time, lower bound +0.033 to +0.067, 0.0237 of bootstrap means ≤ 0. The Day 2 draw gives a lower bound of exactly 0.00, a tie under the convention.
  - LARGER_SPIKE A1 vs A0_none: LOSS every time, upper bound −0.03 to −0.07.
  - SHOCK_PLUS_DRIFT A1 vs A0_none: tie every time, upper bound +0.03 to +0.07.

### 6.3 The pre-set success criterion

Proposal: "A1 has lower cumulative unmet demand than A0 across at least 30 paired seeds, with a bootstrap 95% confidence interval excluding zero, and recovers faster." It is implemented in `evaluation/day2_report.py` (`success_table`):
- **C1:** the Day 2 paired CI of (A0 − A1) unmet excludes 0.
- **C2:** A1's mean adaptation time after the **first** shock is shorter than A0's. Runs that never recover are censored at the end of the horizon (`first_shock_adapt`).

**Adaptation time** (`evaluation.metrics.adaptation_time`):
- pre-shock level = mean unmet over a pre-window before the shock step;
- the series is smoothed with a 5-step trailing mean;
- it must first leave the ±10% band around the pre-shock level at or after the shock;
- the result is the number of steps until it is back inside the band; 0 if it never left; `None` if it never recovers.

PASS = C1 and C2.

### 6.4 Hypotheses committed before the Day 4 evaluation

`results/day4_hypotheses.md`, committed at `0e54504` on 6 Dec 2026 06:45 (+0530). The evaluation log starts at 07:22 the same day (`results/day4_eval/logs/run_networkx.log`; errata E2).

The file's own provenance section states:
- it was written on 6 December 2026 during integration, **not on Day 4**, by an AI assistant (Claude) at the project owner's request;
- it was written **after** the A2 parameters were frozen, with knowledge of tuning-seed results and of the Days 2–3 evaluation results for the warning-free policies;
- **before** any evaluation-seed outcome of A2, Nominal_warn or RiskHeuristic had been produced.

Primary backend: NetworkX (used for tuning); OR-Tools as a sensitivity check. Primary cell: POOLED over the four shock scenarios, moderate preset, lead 5. Statistics: 5,000 resamples, seed 2026, no multiplicity correction.

| id | statement | supported if |
|---|---|---|
| H1 | A2 has fewer unmet than A1 | WIN in the primary cell |
| H2 | False alarms have a cost (sweep at lead 5, rates 0, 0.1, 0.5, 1.5, 3.0) | (a) NO_SHOCK repositioning trips at rate 3.0 > at 0.0 **and** (b) pooled shock unmet at 3.0 > at 0.0, both CIs above 0 |
| H3 | A2 has fewer unmet than Nominal_warn | WIN in the primary cell |
| H4 | At lead 0 there is no gain (sanity and leak check) | A2 vs A1 is not a WIN at POOLED lead 0 for any preset |

### 6.5 Headroom to the Oracle

- headroom = (A0 − Oracle) / A0;
- gap closed by a policy = (A0 − policy) / (A0 − Oracle) (`evaluation.metrics.gap_closed`).

Both are computed from means. Rule (from `results/oracle_reconciliation.md`): an Oracle value is quoted only next to policy numbers from the **same file**, which means the same seeds, backend and run.

### 6.6 Leak guards

- `StepObservation` contains only past and present information. Future demand flows only through the explicit Oracle hook, and a test checks this (`forecasting/belief.py` docstring).
- The warning harness passes only read-only `WarningObservation`s.
- H4 is the empirical check.
- Integrity checks in `results/day4_eval/scripts/analyze.py`, 11 per backend, all passed: identical demand within each cell; total = served + unmet + pending on every row; each planner row's backend equals its directory.

### 6.7 How reproducibility was checked

- **Day 2 re-run on OR-Tools 9.15** (Day 3 stage 1, commit `5672aa2`): identical to the stored Day 2 run in all 2,100 cells. The stored Day 2 run had not recorded its backend; solve times suggested OR-Tools, and the identical re-run is consistent with that. From then on every row records its backend.
- **Day 4 OR-Tools run vs Days 2–3:** A0, A0_none, A1, A1_cd, NominalPlanner and Oracle were run-for-run equal to the stored Days 2–3 results (120 of 120 cells each).
- **Day 4 determinism re-run:** five cells re-run from scratch matched the stored rows in every one of 39 non-timing columns.
- **Day 4 independent recomputation:** a separate pandas/numpy script reproduced every Day 4 figure.
- **Prototype parity:** 42 of 42 cells on OR-Tools (section 9.2).
- **Step 7 bootstrap reproduction:** the stored Day 2 and Day 3 tables were reproduced exactly from the per-seed data.

---

## 7. Results, by stage

### 7.1 Day 2: A1 against the baselines (7 scenarios)

OR-Tools 9.15.6755, evaluation seeds 0–29, frozen A1 (`results/a1_frozen_config.json`). 10 policies × 7 scenarios × 30 seeds = 2,100 runs, 0 solver fallbacks. Table from `results/final_tables.md` §1: `results/day3_7scen_table.csv` (Day 3 bootstrap of the same runs) for the intervals; `results/day2_success.csv` for the criterion. Cell = mean (reference − A1) [95% CI], verdict, per-seed count of A1 fewer / equal / more. † = borderline.

| Scenario | A1 unmet | vs A0 | vs A0_none | vs NominalPlanner | Criterion (C1 · C2) |
|---|---|---|---|---|---|
| TUNING | 17.70 | +2.90 [+1.60, +4.27] WIN (19/6/5) | +0.27 [−0.27, +0.90] tie (7/18/5) | −0.43 [−1.70, +0.90] tie (12/2/16) | met (yes · yes) |
| LARGER_SPIKE | 40.37 | −0.17 [−2.83, +2.43] tie (14/2/14) | −1.07 [−2.23, −0.03] LOSS† (1/23/6) | −1.30 [−3.67, +1.03] tie (13/3/14) | not met (no · no) |
| MULTI_ZONE_SIMULTANEOUS | 15.27 | +0.57 [−1.03, +2.10] tie (15/3/12) | −0.07 [−0.47, +0.40] tie (1/26/3) | −0.87 [−2.47, +0.60] tie (12/1/17) | not met (no · no) |
| COLLAPSE | 11.90 | +1.53 [+0.03, +3.00] WIN† (18/4/8) | +0.00 [−0.50, +0.40] tie (3/26/1) | −1.20 [−2.20, −0.17] LOSS (8/5/17) | not met (no · no) |
| GRADUAL_DRIFT | 37.27 | +4.23 [+2.10, +6.57] WIN (20/1/9) | −0.10 [−0.67, +0.50] tie (4/20/6) | −0.53 [−2.20, +1.27] tie (11/4/15) | not met (yes · no) |
| SHOCK_PLUS_DRIFT | 17.43 | +4.10 [+2.43, +5.70] WIN (22/1/7) | −0.23 [−0.53, +0.07] tie† (1/24/5) | −0.60 [−1.87, +0.63] tie (13/5/12) | met (yes · yes) |
| LONG_HORIZON_REPEATED | 49.17 | +1.90 [−0.33, +4.17] tie (18/1/11) | −0.67 [−2.00, +0.67] tie (10/4/16) | −1.27 [−2.90, +0.30] tie (10/6/14) | not met (no · yes) |
| **Over 7** | | **4 WIN / 3 tie / 0 LOSS** | **0 / 6 / 1** | **0 / 6 / 1** | **2 of 7** |

Notes:
- COLLAPSE C1 uses the Day 2 draw (lower bound 0.00, so C1 = no). The Day 3 draw gives +0.03 (WIN). Either way the criterion count is 2 of 7, because COLLAPSE fails C2.
- The criterion was met in the same 2 scenarios under all 10 bootstrap seeds (`results/bootstrap_sensitivity.md` §4).
- On the official Minimum Viable ("an agent that outperforms the baseline when demand suddenly shifts"): A1 met this against A0 on TUNING and SHOCK_PLUS_DRIFT. It did **not** on LARGER_SPIKE or MULTI_ZONE_SIMULTANEOUS, which are also sudden shifts.

![Figure 7.1. A1 against three baselines.](figures/fig01_a1_vs_baselines_forest.png)

*Figure 7.1. Source: `results/day3_7scen_table.csv` (rows policy = A1). OR-Tools 9.15.6755, evaluation seeds 0–29, 5,000 resamples, rng 99.*

**Reading.**
- After deadline-aware dispatch, return-home (A0) became the weakest simple rule, and most of A1's gain over A0 comes from not sending idle units home.
- A1 is statistically indistinguishable from A0_none in 6 of 7 scenarios. In LARGER_SPIKE A0_none had 1.07 fewer unmet per run (borderline; errata E4 corrects an older "5 of 7").
- The nominal Poisson planner had numerically fewer unmet than A1 in all 7 scenarios (A1 − NominalPlanner between +0.43 and +1.30). The interval excludes 0 only in COLLAPSE.
- A1 rarely repositions: 0.3–4.3 repositioning trips per run across the 7 scenarios (TUNING 1.43, SHOCK_PLUS_DRIFT 0.37, LONG_HORIZON_REPEATED 4.30; `repo_trips`, `results/day3_7scen_table.csv`).

#### 7.1.1 Headroom to the Oracle (OR-Tools, seeds 0–29)

Source `results/final_tables.md` §2 (from `results/day3_7scen_table.csv`).

| Scenario | A0 | A0_none | NominalPlanner | A1 | Oracle | headroom % of A0 | gap closed: A1 | gap closed: A0_none |
|---|---|---|---|---|---|---|---|---|
| TUNING | 20.60 | 17.97 | 17.27 | 17.70 | 12.50 | 39.3 | 0.36 | 0.33 |
| LARGER_SPIKE | 40.20 | 39.30 | 39.07 | 40.37 | 31.63 | 21.3 | −0.02 | 0.11 |
| MULTI_ZONE_SIMULTANEOUS | 15.83 | 15.20 | 14.40 | 15.27 | 12.03 | 24.0 | 0.15 | 0.17 |
| COLLAPSE | 13.43 | 11.90 | 10.70 | 11.90 | 7.50 | 44.2 | 0.26 | 0.26 |
| GRADUAL_DRIFT | 41.50 | 37.17 | 36.73 | 37.27 | 33.60 | 19.0 | 0.54 | 0.55 |
| SHOCK_PLUS_DRIFT | 21.53 | 17.20 | 16.83 | 17.43 | 10.50 | 51.2 | 0.37 | 0.39 |
| LONG_HORIZON_REPEATED | 51.07 | 48.50 | 47.90 | 49.17 | 35.23 | 31.0 | 0.12 | 0.16 |

![Figure 7.2. Mean unmet by policy with the Oracle.](figures/fig02_unmet_by_policy_with_oracle.png)

*Figure 7.2. Source: `results/day3_7scen_table.csv`. The Oracle is hatched: a clairvoyant benchmark, not a deployable policy and not a guaranteed lower bound per seed.*

Five different "Oracle on TUNING" values exist in the repository. The comparable value for this table is **12.50**. The others are 12.97 (NetworkX, Day 4), 14.97 (tuning seeds, Day 3 diagnostic), 15.17 (tuning seeds, NetworkX, A2 tuning context) and 12.67 (superseded, not reproducible, never to be quoted). See `results/oracle_reconciliation.md`.

#### 7.1.2 ACI calibration and its effect

Coverage is randomized-PIT coverage of the 80% central interval, all horizons, pooled over zones and steps (`results/day2_summary.md` §3; Day 2 run). The table heading there says "Solve times in seconds (networkx)", but the run was OR-Tools; see section 10.4.

| scenario | coverage with ACI | coverage without ACI (same quantile model) |
|---|---|---|
| TUNING | 0.8035 | 0.8112 |
| LARGER_SPIKE | 0.8033 | 0.8024 |
| MULTI_ZONE_SIMULTANEOUS | 0.8032 | 0.7999 |
| COLLAPSE | 0.8039 | 0.8043 |
| GRADUAL_DRIFT | 0.8049 | 0.8115 |
| SHOCK_PLUS_DRIFT | 0.8037 | 0.8027 |
| LONG_HORIZON_REPEATED | 0.8007 | 0.8191 |

Effect on allocation: A1 vs A1_noACI (`results/day2_a1_vs_noaci.csv`, diff = A1_noACI − A1, OR-Tools, seeds 0–29). Every interval contains 0, and the point estimates are all ≤ 0, i.e. slightly in favour of no-ACI:

| scenario | diff [95% CI] |
|---|---|
| TUNING | −0.13 [−0.47, +0.13] |
| LARGER_SPIKE | −0.07 [−0.30, +0.10] |
| MULTI_ZONE_SIMULTANEOUS | −0.03 [−0.10, 0.00] |
| COLLAPSE | 0.00 [0.00, 0.00] |
| GRADUAL_DRIFT | −0.27 [−0.67, 0.00] |
| SHOCK_PLUS_DRIFT | −0.13 [−0.37, 0.00] |
| LONG_HORIZON_REPEATED | −0.53 [−1.43, +0.37] |

The README and `day2_summary.md` record that on the long-horizon run the rolling calibration error stayed around 0.01 with ACI and reached up to 0.08 without (`results/fig_long_horizon.png`). **ACI works as a calibration tool. Better calibration did not translate into fewer unmet requests.** Removing the reliability monitor or the quantile model was also within noise (Day 2 summary).

#### 7.1.3 GreedyDemand and the other ablations

Mean unmet from `results/day2_metrics_rerun_ortools.csv` (OR-Tools, seeds 0–29; means computed for this report; no intervals):
- GreedyDemand was worst in every scenario (TUNING 24.60, LARGER_SPIKE 44.83, LONG_HORIZON_REPEATED 59.47).
- A1_noReliability and A1_noQuantiles lie within 1.03 unmet of A1 in every scenario.

#### 7.1.4 The horizon-1 ablation (corrected)

With a one-step horizon the frozen A1 made **0** repositioning trips in all 210 runs and was **identical to A0_none in 210 of 210 runs**. `results/day2_a1_vs_h1.csv` contains the same numbers as `results/day2_a1_vs_a0none.csv` (checked in Step 6). So "A1 vs A1_horizon1" is "A1 vs A0_none": 6 ties and 1 loss (LARGER_SPIKE −1.07 [−2.23, −0.07], uncorrected).

**Multi-step versus myopic planning was not tested.** A one-step planner that never moves cannot separate the value of a longer horizon from the value of repositioning at all (errata E3).

### 7.2 Day 3: reaction speed, change detection, robustness

#### 7.2.1 Reaction-speed hypothesis and the move-penalty diagnostic

Motivation (`forecasting/change_detection.py` docstring): after a ×6 spike, A1's mean forecast four steps after onset was 1.3 against a true 3.0, and the Oracle's advantage sat in the first ~20 steps.

The move-penalty diagnostic (Day 3 stage 2, `diag_larger_spike.py`, tuning seeds) found that A1 makes about 1.5 repositioning trips per run, almost A0_none behaviour. The Day 2 LARGER_SPIKE loss comes from a few trips changing trajectories. No hyperparameter was changed.

#### 7.2.2 CUSUM detection delays and false alarms

OR-Tools 9.15.6755, seeds 0–29, detector from `results/a1_frozen_config_v3.json`. Source `results/day3_detection.csv`; identical for A1_cd and Nominal_cd, because the detector sees only demand.

| Scenario | false alarms / 100 steps (8 zones) | detections / run | spikes detected | spike delay mean (median) | ramps detected | ramp delay mean |
|---|---|---|---|---|---|---|
| TUNING | 0.17 | 3.17 | 100% | 2.23 (2) | 97% | 40.48 |
| LARGER_SPIKE | 0.35 | 2.00 | 100% | 1.60 (2) | – | – |
| MULTI_ZONE_SIMULTANEOUS | 0.37 | 3.83 | 100% | 6.80 (6) | – | – |
| COLLAPSE | 0.18 | 5.63 | 100% | 7.37 (7) | – | – |
| GRADUAL_DRIFT | 0.18 | 4.77 | – | – | 68% | 49.20 |
| SHOCK_PLUS_DRIFT | 0.20 | 3.70 | 100% | 5.83 (6) | 100% | 41.60 |
| LONG_HORIZON_REPEATED | 0.40 | 7.77 | 100% | 2.91 (2) | 100% | 42.43 |

- Collapses: 0% detected, because the collapse branch is disabled.
- No-shock demand (`results/day3_noshock_metrics.csv`): 0.40 false alarms per 100 steps (0.80 per 200-step run); 20 of 30 runs had at least one.

![Figure 7.3. CUSUM detection.](figures/fig03_cusum_detection.png)

*Figure 7.3. Source: `results/day3_detection.csv` (A1_cd rows). OR-Tools, seeds 0–29.*

#### 7.2.3 A1_cd vs A1, Nominal_cd vs NominalPlanner

Positive = the change-detection variant had fewer unmet. The A1 − A1_cd intervals were computed in Step 6 from `results/day3_combined_7scen.csv` (5,000 resamples, rng 99) and are **not in a stored CSV**. The Nominal column is from `results/day3_7scen_table.csv`. OR-Tools, seeds 0–29.

| Scenario | A1 − A1_cd | NominalPlanner − Nominal_cd |
|---|---|---|
| TUNING | −0.17 [−0.53, +0.10] tie | −1.20 [−2.00, −0.47] LOSS |
| LARGER_SPIKE | +0.17 [−0.50, +1.00] tie | +0.90 [−0.50, +2.37] tie |
| MULTI_ZONE_SIMULTANEOUS | +0.23 [+0.00, +0.53] tie | −0.57 [−1.30, +0.13] tie |
| COLLAPSE | −0.13 [−0.43, +0.13] tie | −1.00 [−2.10, +0.00] tie |
| GRADUAL_DRIFT | +0.23 [−0.17, +0.70] tie | +0.23 [−1.43, +1.90] tie |
| SHOCK_PLUS_DRIFT | +0.37 [+0.00, +1.00] tie | +0.07 [−1.00, +1.10] tie |
| LONG_HORIZON_REPEATED | +0.27 [−0.73, +1.23] tie | +0.20 [−1.27, +1.60] tie |

**Detection works as a detector and gave no measurable gain in unmet demand.** Nominal_cd was worse than NominalPlanner on TUNING. The detector was selected for low delay and few false alarms, not for an unmet gain, because none was found in tuning. Lowering the move penalty during an alert did not help on tuning seeds (`a1_frozen_config_v3.json`, tuning log).

#### 7.2.4 Misspecified demand (EXPLORATORY, post hoc)

Added **after** seeing the Day 2 results, to test whether calibration helps when the Poisson assumption is wrong. Same shocks as TUNING. OR-Tools, seeds 0–29, `results/day3_exploratory_table.csv`.

| scenario | A0 | A0_none | NominalPlanner | A1 | A1_noACI | A1_cd | Oracle | A1 vs A0 | A1 vs A0_none |
|---|---|---|---|---|---|---|---|---|---|
| OVERDISPERSED | 35.97 | 32.07 | 32.17 | 32.17 | 32.23 | 32.53 | 25.10 | +3.80 [+1.63, +5.80] | −0.10 [−0.63, +0.40] |
| BURSTY | 72.97 | 71.90 | 70.67 | 71.53 | 71.60 | 70.87 | 55.53 | +1.43 [−1.20, +4.23] | +0.37 [−0.57, +1.27] |
| NOISY_RATE | 31.83 | 32.43 | 31.90 | 32.17 | 32.00 | 32.13 | 22.57 | −0.33 [−2.23, +1.57] | +0.27 [−0.37, +0.97] |

A1, A1_noACI and A1_cd tie NominalPlanner and A0_none in all three. The hypothesis "calibration helps when the model is wrong" is **not supported** in this exploratory family.

#### 7.2.5 Robustness checks

TUNING scenario, OR-Tools, seeds 0–29 (`results/day3_robust_table.csv`): fleet 14 / 20 / 26, travel times ×0.7 / ×1.3, `max_wait` 3 / 4 / 6. The ranking was stable.

- A1 vs A0_none excluded 0 at **travel ×1.3 only**: +0.43 [+0.07, +0.80]. That is one of 7 robustness settings, uncorrected for multiple comparisons.
- At `max_wait` 6, A1 vs NominalPlanner was a LOSS: −1.10 [−2.00, −0.27].

#### 7.2.6 The Oracle diagnostic (corrected)

TUNING, **tuning seeds 1000–1029** (not the evaluation seeds), OR-Tools 9.15.6755; source `results/diag_current_rate_tuningseeds.csv`. Mean unmet per run:

| A0 | A0_none | A1 | NominalPlanner | current-rate Oracle, move cost 0.05 / **0.1** / 0.25 / 0.5 | full Oracle (move cost 0.1) |
|---|---|---|---|---|---|
| 22.93 | 20.47 | 20.37 | 20.30 | 19.90 / **20.00** / 19.90 / 20.63 | 14.97 |

**Corrected wording (errata E1).** On tuning seeds 1000–1029 (TUNING, OR-Tools), a planner told the true current demand rate (no foresight) recovers about **8.5%** of the gap between A0_none and the full Oracle at the Oracle's own move cost (20.00 vs A0_none 20.47 vs full Oracle 14.97). The best of four move costs gives 19.90, about 10%. The remaining gap includes the Oracle's knowledge of the realised Poisson noise as well as of the shock, so it must not be called shock anticipation without that caveat. No experiment separates shock anticipation from knowledge of the noise.

### 7.3 Day 4: early warning (preregistered evaluation)

Design (`results/day4_eval/day4_reproducibility_report.md`):
- scenarios TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, SHOCK_PLUS_DRIFT and NO_SHOCK; seeds 0–29;
- 42 runs per cell, 150 cells, **6,300 runs per backend**;
- NetworkX 3.6.1 primary, OR-Tools 9.15.6755 sensitivity; 0 solver fallbacks;
- code at commit `0e54504`, no uncommitted `.py` changes, run with `results/day4_eval/scripts/run_eval.py`.

#### 7.3.1 Verdicts H1–H4

Source `results/final_tables.md` §5; `results/day4_eval/day4_hypothesis_evaluation.md`. Differences for H1 and H3 are reference − A2 (positive favours A2); for H2 they are rate 3.0 − rate 0.0.

| id | test | NetworkX (primary) | OR-Tools (sensitivity) | verdict |
|---|---|---|---|---|
| H1 | A1 − A2, POOLED, moderate, lead 5 | +0.42 [−0.54, +1.39] | −0.11 [−1.07, +0.84] | **inconclusive** on both backends |
| H3 | Nominal_warn − A2, same cell | +0.28 [−0.58, +1.14] | −0.13 [−1.01, +0.69] | **inconclusive** on both backends |
| H2a | NO_SHOCK repositioning trips | +32.47 [+28.60, +36.47] | +31.37 [+27.53, +35.37] | holds |
| H2b | pooled shock-scenario unmet | +1.69 [+0.78, +2.57] | +1.35 [+0.54, +2.16] | holds |
| H2 | a and b | | | **supported** on both backends |
| H4 | A1 − A2 at lead 0, each preset | 0.00 [0.00, 0.00] (runs identical) | 0.00 [0.00, 0.00] | **supported** (sanity / leak check) |

"Not supported" in the stored files means inconclusive: the interval contains 0.

#### 7.3.2 Lead-time table (descriptive)

Pooled over the four shock scenarios; A2 unmet and A1 − A2 [CI]. Source `results/day4_eval/{networkx,ortools}/day4_lead_time_table.csv`. A1 pooled = 22.67 (NetworkX) / 22.69 (OR-Tools).

| preset | lead | NetworkX: A2 · A1 − A2 | verdict | OR-Tools: A2 · A1 − A2 | verdict |
|---|---|---|---|---|---|
| clean | 0 | 22.67 · +0.00 | tie | 22.69 · +0.00 | tie |
| clean | 2 | 21.95 · +0.72 [+0.01, +1.44] | WIN | 21.83 · +0.86 [+0.12, +1.57] | WIN |
| clean | 5 | 21.38 · +1.28 [+0.53, +1.98] | WIN | 21.32 · +1.38 [+0.65, +2.06] | WIN |
| clean | 10 | 21.41 · +1.26 [+0.49, +2.01] | WIN | 21.82 · +0.87 [+0.06, +1.65] | WIN |
| moderate | 0 | 22.67 · +0.00 | tie | 22.69 · +0.00 | tie |
| moderate | 2 | 21.98 · +0.68 [−0.27, +1.62] | tie | 22.22 · +0.47 [−0.13, +1.12] | tie |
| moderate | 5 | 22.24 · +0.42 [−0.54, +1.39] | tie | 22.80 · −0.11 [−1.07, +0.84] | tie |
| moderate | 10 | 22.19 · +0.47 [−0.31, +1.26] | tie | 21.88 · +0.81 [−0.03, +1.61] | tie |
| poor | 0 | 22.67 · +0.00 | tie | 22.69 · +0.00 | tie |
| poor | 2 | 22.67 · +0.00 | tie | 22.69 · +0.00 | tie |
| poor | 5 | 22.19 · +0.47 [−0.07, +1.05] | tie | 22.53 · +0.16 [−0.45, +0.79] | tie |
| poor | 10 | 22.11 · +0.56 [−0.08, +1.23] | tie | 22.52 · +0.17 [−0.33, +0.70] | tie |

![Figure 7.4. A2 vs A1 by preset and lead.](figures/fig04_day4_lead_time_a2_vs_a1.png)

*Figure 7.4. Source: `results/day4_eval/{networkx,ortools}/day4_lead_time_table.csv`. Only moderate lead 5 was preregistered; no multiplicity correction.*

Reading:
- A2 had fewer unmet than A1 only with **clean** warnings (leads 2, 5, 10, on both backends). These cells were not preregistered and are uncorrected for multiplicity, so they are descriptive.
- Against Nominal_warn, A2 never had significantly fewer unmet pooled. Where A2 lost to it (all lead-0 settings and poor lead 2), A2 produced no usable alarm and was identical to A1, so the LOSS is really A1 against the nominal planner, which had fewer unmet than A1 pooled on both backends.
- Even the best A2 setting (about 21.3–21.4 pooled) is far from the Oracle (16.61 NetworkX / 16.67 OR-Tools).

Pooled means, four shock scenarios (unmet per run, NetworkX / OR-Tools):

| A0 | A0_none | A1 | A1_cd | NominalPlanner | Oracle | A2 clean L5 | A2 moderate L5 | A2 poor L5 | Nominal_warn moderate L5 |
|---|---|---|---|---|---|---|---|---|---|
| 24.54 / 24.54 | 22.42 / 22.42 | 22.67 / 22.69 | 22.52 / 22.54 | 21.45 / 21.89 | 16.61 / 16.67 | 21.38 / 21.32 | 22.24 / 22.80 | 22.19 / 22.53 | 22.52 / 22.67 |

#### 7.3.3 False-alarm cost

- **H2 (preregistered):** at false-alarm rate 3.0 against 0.0 (lead 5), A2 made +32.47 [+28.60, +36.47] more repositioning trips per NO_SHOCK run on NetworkX (+31.37 [+27.53, +35.37] on OR-Tools). It had +1.69 [+0.78, +2.57] more unmet pooled over the shock scenarios (+1.35 [+0.54, +2.16]).
- **Sweep (EXPLORATORY;** `results/day4_eval/day4_false_alarm_sweep.md`): clean preset, lead 5, estimator refitted per rate, so the estimator knows the rate it is tested at; 750 runs per backend. On NetworkX, A2's NO_SHOCK repositioning trips rose from 0.73 (rate 0) to 60.40 (rate 1.5) and were 33.20 at rate 3.0. Pooled shock unmet was 20.90 at rate 0 and 23.28 at rate 1.5. The response is not monotone in the rate.

![Figure 7.5. False-alarm sweep.](figures/fig05_false_alarm_sweep.png)

*Figure 7.5. Source: `results/day4_eval/{networkx,ortools}/day4_fa_sweep_table.csv`. Exploratory.*

#### 7.3.4 Backend comparison

See section 4.5.6 for run-by-run agreement. Every preregistered verdict is identical on both backends. Over all 6,300 rows the unmet count differs in 2,167 runs; mean difference (NetworkX − OR-Tools) −0.068; largest difference 16 requests in one run (`results/day4_eval/day4_backend_comparison.md`). The NetworkX Oracle on TUNING is 12.97, against 12.50 on OR-Tools.

#### 7.3.5 Coverage in Day 4

A1's per-run ACI coverage (target 0.80) was 0.802–0.804 in every Day 4 scenario on both backends (`final_tables.md` §5). This is forecast calibration, not an allocation outcome.

---

## 8. The interactive prototype

Sources: `prototype/README.md`, `prototype/RUNBOOK_demo.md`, `results/prototype_phase1_inspection.md` … `prototype_phase7_report.md`, `results/prototype_final_state.md`. All prototype code is **untracked** (not committed) as of 9 Dec 2026.

### 8.1 Engine

`prototype/engine.py`, class `Session`. It reuses the research code unchanged:
- `Simulator`;
- policies built through `evaluation.suite.make_policy` via `prototype/registry.py`, from the frozen configs;
- `review.adapters` for read-only views of A1's internals.

Per-step metrics follow `evaluation.metrics.compute_metrics`; a test pins them equal.

- **Lock-step paired policies:** one `DemandTrace` per session, one `Simulator` per policy, all advanced one step at a time. Every policy faces the same demand.
- **Policy registry** (`REGISTRY`): A0, A0_none, NominalPlanner, A1, A1_cd, each with its configuration source. 2–5 policies per run. The page opens on A0_none and A1 on TUNING seed 0 (`UI_DEFAULT`, `prototype/engine.py`). `Session`'s own constructor defaults (SHOCK_PLUS_DRIFT; `DEFAULT_POLICIES` = A0, A1) apply only when it is called without arguments.
- **Oracle reference:** run on the same trace and drawn only as a grey dotted reference line, labelled "clairvoyant benchmark (sees future demand), not a deployable policy". It is never selectable.
- **A2 is not part of the demonstration.**

**What-if shock overlay** (`prototype/overlay.py`; labelled "what-if shock, not part of the evaluated scenarios").
- A multiplier *m* on chosen zones and future steps is applied by **superposition**: for each affected cell an independent Poisson((m − 1) · rate) draw is added to the existing count, which gives exactly Poisson(m · rate).
- Every other cell stays untouched. Regenerating the trace would not guarantee this: the Phase 1 check found that regeneration re-drew 47% of the other zones' cells.
- Each cell's draw has its own stream, independent of policies, clicks and window length.
- All policies read the same in-place arrays, so pairing stays fair.
- Maximum multiplier 15.

**State schema:** `prototype/schema/mavryx_state.schema.json`, schema version 2.

**Saved and recorded sessions** (`prototype/recording.py`, standard library only):
- a recording holds the whole trace (with any overlay) and one frame per step and policy;
- replay rebuilds the same state object with `kind = "recorded"` and a banner;
- a subprocess test checks that loading imports no simulator, solver, numpy or pandas code;
- the demo library (`prototype/recorded/`) has five sessions with a SHA-256 manifest;
- four evaluated sessions end on exactly the stored evaluation values; the fifth is a labelled what-if.

### 8.2 Local server and API

`prototype/server.py`: standard-library `ThreadingHTTPServer` bound to loopback; no network access needed; request log in `prototype/logs/server.log`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | identify the server (mode, backend) to the launcher |
| GET | `/api/options` | scenarios, policies, presets |
| GET | `/api/state` | current state (schema v2) |
| GET | `/api/export` | saved session |
| GET | `/api/library` | demo library list |
| GET | `/api/results` | stored-results panel (`results_panel.py`) |
| POST | `/api/library/load`, `/api/reset`, `/api/import` | load a recording, start a new run, import a saved session |
| POST | `/api/step`, `/api/shock`, `/api/seek` | advance (up to 25 steps per request), add a what-if shock, seek |
| POST | `/api/shutdown` | token-protected clean stop |

Modes: `live` runs the engine. `recorded` serves only the library and imports, with no policy, solver, numpy or pandas code; the launcher falls back to it when the live engine cannot start.

### 8.3 The page

`prototype/static/` (no internet assets):
- **Maps:** two side-by-side zone maps with vehicles and movement arrows.
- **Controls:** scenario, seed, policies, speed, Start / Pause / Step / Reset, what-if shock form, demo library. Keys: Space, N, R. Presenter mode `?present=1`.
- **Charts:** cumulative unmet per policy with the Oracle reference line, demand with shock marks, vehicle states, a movement raster. Each series has a colour plus a dash pattern and direct labels.
- **Intelligence panel** (A1 and A1_cd):
  - forecast and 80% interval per zone;
  - forecast history;
  - running calibration "computed from this run";
  - reliability;
  - bid of one more vehicle;
  - approximate prices labelled "coordinator output (approximate), not an input to planning";
  - coordinator decisions;
  - CUSUM statistics and alarms (A1_cd);
  - a "why this move" sentence from fixed templates (`prototype/explain.py`).
- **Stored-results panel** (`GET /api/results`): the 7-scenario table with intervals and per-seed counts, the criterion (2 of 7), the Oracle headroom, the Oracle on each backend in separate tables, Day 4 verdicts, and a "Not supported by the data" list (`NOT_ALLOWED` in `results_panel.py`). The page displays the stored Day 3 table; it does not resample.

### 8.4 Where each displayed value comes from

| Displayed | Obtained from (all read after `reposition`, non-mutating) |
|---|---|
| Unmet, served, pending, moves | the policy's own `Simulator` |
| Quantile forecast | `policy.belief.forecaster.predict(...)` |
| Calibrated interval and mean | `adapter.forecast_pmfs(obs)` → `review.adapters._forecast` |
| ACI level | `policy.belief.agents[z].aci[h-1].alpha` |
| Reliability | `adapter.reliability(obs)` (null for zones on CUSUM hold, with the reason) |
| Bids | `adapter.marginal_values(obs)` = `policy.bids(obs)` |
| Moves, status, solve time | `policy.last_plan` (`Plan`) |
| Approximate prices | `plan.prices`, output only |
| CUSUM | `policy.belief.det`, `hold_until`, `log` |
| Oracle line | `make_policy("Oracle")` bound to the run's trace; the stored value is shown only on OR-Tools |
| Stored results | `results/day3_7scen_table.csv`, `day3_combined_7scen.csv`, `day2_success.csv`, `results/day4_eval/{networkx,ortools}/…` |

**Observability classification** (`results/prototype_phase1_inspection.md` §5):
- A = a direct attribute;
- B = through an existing wrapper (`review.adapters` / `review.cards`);
- C = reconstructible from outputs;
- D = needs a source change.

No item is class D. The reads were checked to be non-mutating: prototype runs still equal the stored runs. A2 internals are class A but have no review adapter.

### 8.5 Stability and soak testing

`prototype/soak.py`, five cases:
1. 50 consecutive full sessions over HTTP, with end values checked against stored runs;
2. one long run with all five policies plus the Oracle;
3. two browser tabs on one server;
4. rapid random clicking;
5. export → import → replay round trips.

Results (`final_tables.md` §6):
- 8 Dec 2026, Step 4: `python -m prototype.soak --repeat 3` gave 15 of 15 case runs passed; `MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py` gave 5 passed (557 s).
- Step 5: 5 passed (694 s, of which 379 s were laptop sleep).

### 8.6 Latency

One `/api/step` request (one step for every policy plus the state JSON); TUNING seed 0, 120 steps; median / p95 / max in ms. Sources: `prototype/logs/benchmark_ortools_20261208.md` and `benchmark_networkx_20261208.md` (logs not committed; values in `final_tables.md` §6).

| setup | OR-Tools | NetworkX |
|---|---|---|
| 2 policies | 27.4 / 44.2 / 113.9 | 23.7 / 41.7 / 74.6 |
| 5 policies | 42.2 / 71.4 / 212.1 | 45.3 / 74.8 / 151.9 |
| 5 policies + Oracle | 47.3 / 71.0 / 173.4 | 48.8 / 86.7 / 163.1 |

Steps where a forecaster refits take up to 233.0 ms (OR-Tools, 5 policies, engine tick; 9 refit steps). The page's tick floors are 200 ms (2 policies), 300 ms (3–5) and 350 ms (NetworkX). Errata E6 corrects an earlier refit-latency column.

### 8.7 Backend fallback

`prototype/registry.select_backend`:
- `auto` (default): OR-Tools if it loads, otherwise NetworkX with `fallback = true` and the reason, carried in every state;
- `ortools`: OR-Tools or an error;
- `networkx`: NetworkX, no flag.

The backend never changes during a session. On fallback the page shows a **SOLVER FALLBACK** banner, uses the 350 ms tick floor, notes in the results panel that stored figures are OR-Tools runs, and withholds the stored Oracle value with the reason. This was tested by forcing the fallback with `MAVRYX_BLOCK_ORTOOLS=1`. NetworkX parity is 32 of 42 cells (section 9.2).

### 8.8 Packaging and demo runbook

| Command (Windows, project root) | Purpose |
|---|---|
| `start_demo.bat` (`--present` for presenter mode), or `python -m prototype` | finds Python, checks packages, picks port 8765 or the next free one, starts the server, opens the browser; falls back to recorded mode if the live engine cannot load |
| `demo_stop.bat` / `demo_restart.bat` | token-protected stop; restart (2.0 s measured in Step 5) |
| `demo_selfcheck.bat` (`python -m prototype.selfcheck`) | 10 checks including frozen-file hashes and 9 parity cells; must end with `RESULT: PASS` (PASS in 10–19 s in Step 5) |
| `demo_recorded.bat` (`python -m prototype --recorded`) | recorded sessions only, no solver, no numpy |
| `demo_install_offline.bat` (`tests` to add pytest) | new `.venv-demo` from the bundle's `wheelhouse/` with `pip --no-index` |
| `python -m prototype.make_bundle` | offline ZIP in `prototype/dist/` (not committed) |

Offline bundle: `prototype/dist/MAVRYX_demo_20261208_194418.zip`, SHA-256 `a7edb712…`, 50.8 MiB, 16 wheels. From a fresh extraction it installed offline, passed the self-check and passed all prototype tests. It still contains the **pre-Step 7** README and runbook wording ("about 0.4 units per run", "up to about 160 ms"); it was not rebuilt (`results/consistency_report.md`, open item 2). The runbook covers checks the day before, start / stop, banners, a 5-minute test run, "if X happens" recovery and running on another laptop.

### 8.9 Screenshots

All from `results/prototype_screens/` (1920×1080 set; a 1366×768 set also exists). Captured on 8 Dec 2026 by `prototype/screens.py`. The captions are taken from the file names and the Step 4–5 reports; I did not open each image while writing this report (**NOT VERIFIED** image by image).

![Screen 1. First screen.](../prototype_screens/1920x1080_p4_01_first_screen.png)
*Screen 1. First screen: two policies side by side on the zone maps (`1920x1080_p4_01_first_screen.png`).*

![Screen 2. A1 moves on the maps.](../prototype_screens/1920x1080_p4_02_a1_move_maps.png)
*Screen 2. A1's repositioning moves drawn on the map (`1920x1080_p4_02_a1_move_maps.png`).*

![Screen 3. Intelligence panel, A1.](../prototype_screens/1920x1080_p4_03_intel_a1.png)
*Screen 3. Intelligence panel for A1: forecasts, intervals, reliability, bids, approximate prices as outputs (`1920x1080_p4_03_intel_a1.png`).*

![Screen 4. Oracle line at the end of a run.](../prototype_screens/1920x1080_p4_05_oracle_line_end_of_run.png)
*Screen 4. Cumulative unmet with the Oracle reference line (`1920x1080_p4_05_oracle_line_end_of_run.png`).*

![Screen 5. A1_cd CUSUM.](../prototype_screens/1920x1080_p4_09_intel_a1_cd_cusum.png)
*Screen 5. A1_cd: CUSUM statistics, threshold and zones on hold (`1920x1080_p4_09_intel_a1_cd_cusum.png`).*

![Screen 6. Stored results per scenario.](../prototype_screens/1920x1080_p4_11_results_per_scenario.png)
*Screen 6. Stored-results panel: the 7-scenario table with intervals (`1920x1080_p4_11_results_per_scenario.png`).*

![Screen 7. Day 4 results and claims list.](../prototype_screens/1920x1080_p4_13_results_day4_and_claims.png)
*Screen 7. Day 4 verdicts and the "Not supported by the data" list (`1920x1080_p4_13_results_day4_and_claims.png`).*

![Screen 8. What-if shock.](../prototype_screens/1920x1080_p4_14_whatif_shock.png)
*Screen 8. A what-if shock, labelled as not part of the evaluated scenarios (`1920x1080_p4_14_whatif_shock.png`).*

![Screen 9. Recorded-only mode.](../prototype_screens/1920x1080_p5_04_recorded_only_mode.png)
*Screen 9. Recorded-only mode with its banner (`1920x1080_p5_04_recorded_only_mode.png`).*

![Screen 10. NetworkX fallback banner.](../prototype_screens/1920x1080_p5_06_networkx_fallback_banner.png)
*Screen 10. SOLVER FALLBACK banner when OR-Tools is unavailable (`1920x1080_p5_06_networkx_fallback_banner.png`).*

---

## 9. Verification and reproducibility

### 9.1 Test counts, one row per suite

Each count belongs to its own suite, date and commit. **Never add or compare rows.** Source: `results/final_tables.md` §6, plus the Day 1 commit message. **The tests were not re-run for this report.**

| count | suite | date | commit | source |
|---|---|---|---|---|
| 69 passing | whole suite, Day 1 | 29 Nov 2026 | cf97f2b | commit message |
| 116 tests (1 skip-if-no-OR-Tools) | whole suite, Day 2 | 29 Nov 2026 | not recorded | README.md line 379 |
| 148 passed, 1 skipped | whole suite, Day 3 / before Day 4 | 29 Nov – 3 Dec 2026 | not recorded | README.md line 412; day4_summary.md |
| 180 passed / 202 passed | master / day4b-review-replay before the merge | 6 Dec 2026 | e61ded0 / eb47072 (+ uncommitted) | unification_report.md |
| 233 passed | whole suite | 6 Dec 2026 | 35ba56b (tag integration-v1) | submission_verification.md |
| 250 passed | whole suite (no prototype tests in it) | 6 Dec 2026 | e2e7987 | unification_report.md |
| 286 passed | whole suite incl. 36 prototype tests | 6 Dec 2026 | 0e54504 + uncommitted prototype | prototype_phase1_inspection.md |
| 162 passed | prototype tests only (4 files) | 8 Dec 2026 | 0e54504 + uncommitted | prototype_phase3_report.md |
| 184 passed, 5 skipped | prototype tests only (soak gated) | 8 Dec 2026 | 0e54504 + uncommitted | prototype_phase4_report.md |
| 250 passed | pre-existing (non-prototype) tests, Steps 5, 6, 7 | 8 Dec 2026 | 0e54504 + uncommitted | prototype_phase5/6/7 reports |
| 203 passed, 5 skipped | prototype tests only, Steps 5, 6, 7 | 8 Dec 2026 | 0e54504 + uncommitted | prototype_phase5/6/7 reports |
| 5 passed | soak (`MAVRYX_SOAK=1`) | 8 Dec 2026 (Steps 4, 5) | 0e54504 + uncommitted | final_tables.md §6 |
| 203 passed, 5 skipped | prototype tests **inside the offline bundle** (fresh `.venv-demo`) | 8 Dec 2026 | bundle built from 0e54504 + uncommitted | prototype_final_state.md |

Prototype tests by file (208 collected): `test_prototype.py` 36, `test_prototype_engine.py` 83, `test_prototype_phase3.py` 25, `test_prototype_phase4.py` 18, `test_prototype_phase5.py` 19, `test_prototype_ui.py` 22, `test_prototype_soak.py` 5.

### 9.2 Parity checks

`python -m prototype.parity`: 7 scenarios × (A0, A0_none, NominalPlanner, A1, A1_cd, Oracle), one seed each, end-of-run unmet compared with `results/day3_combined_7scen.csv`.
- **OR-Tools: 42 of 42 cells equal** (`results/prototype_final_state.md`).
- **NetworkX: 32 of 42.** The 10 differing cells are NominalPlanner (4) and the Oracle (5 of 7 scenarios) plus one A1_cd cell. The differences go both ways, from tie-breaking between equally optimal plans (`results/prototype_phase5_report.md` §E). This is expected: the stored values are OR-Tools runs.
- Four of four evaluated recordings end on the stored values.

### 9.3 Frozen-configuration hash checks

The five frozen files (section 6.1) were checked against git HEAD in the Day 4 reproducibility report (6 Dec), in `results/prototype_final_state.md` (8 Dec) and by every `demo_selfcheck` run (`prototype/expected_hashes.json`). The working-tree blob equalled HEAD's blob each time. This report did not modify them (section 9.6).

### 9.4 Audits

- `results/claims_audit.md` (Step 6, 23 entries, with a Step 7 status table): wording problems, and which were corrected in place.
- `results/consistency_report.md`: values that differ between documents (C1–C12), with causes. Open after Step 7: C6 (A2 tuning value 19.533 vs 19.467) and the stale bundle text.
- `results/errata.md`: E1–E6, with original wording, evidence and corrected wording.
- `results/oracle_reconciliation.md`: the five TUNING Oracle values.
- `results/bootstrap_sensitivity.md`: 10 bootstrap seeds × 20,000 resamples.

### 9.5 Commands to reproduce (PowerShell or cmd, project root; `$py = ".\.venv-ortools\Scripts\python.exe"`)

**Several scripts overwrite recorded results with their defaults** (`main.py`, `replay.run`, `review.experiment`, `run_day2.py`, `run_day3.py`, `run_day4.py estimators`). Pass a new prefix or output directory, or work in a copy.

| What | Command |
|---|---|
| Pre-existing tests | `& $py -m pytest tests --ignore-glob="*test_prototype*"` |
| Prototype tests | `& $py -m pytest tests/test_prototype*.py` (needs headless Edge or Chrome) |
| Soak | `$env:MAVRYX_SOAK=1; & $py -m pytest tests/test_prototype_soak.py` |
| Day 2 evaluation and tables | `& $py run_day2.py eval day2_metrics_rerun_ortools.csv`; `run_day2.py report`; `run_day2.py figures`; `make_summary_md.py` |
| Day 3 | `run_day3.py eval_cd`, `eval_noshock`, `eval_expl`, `eval_robust`; `diag_current_rate.py`; `diag_larger_spike.py`; `headroom_exploratory.py`; `make_day3_md.py` |
| Day 4 evaluation (both backends) | `& $py results/day4_eval/scripts/run_eval.py networkx`; `… ortools`; `analyze.py`; `make_reports.py` (refuses to overwrite existing output) |
| Day 4B | `& $py -m review.experiment --prefix my_review`; `& $py -m replay.run --prefix my_replay` |
| Single source of numbers | `& $py results/scripts/make_final_numbers.py`; `make_final_tables.py`; `bootstrap_sensitivity.py` |
| This report's figures | `& $py results/report/scripts/make_report_figures.py` |
| This report's number check | `& $py results/report/scripts/check_report_numbers.py` |
| Prototype parity | `& $py -m prototype.parity` (`--backend networkx`) |
| Demo | `start_demo.bat`; `demo_selfcheck.bat`; `demo_stop.bat` |

### 9.6 Files touched by this report

`git status --porcelain --untracked-files=all` was recorded before any work (789 lines) and compared after (see `results/report/README.md`). The only additions are under `results/report/`. Nothing was committed.

---

## 10. Limitations and honest scope

### 10.1 Scope

- **Simulated demand only.** Poisson counts with hand-designed shocks, plus an exploratory non-Poisson family. Base rates, travel times, service duration and deadline are illustrative and not calibrated to any city.
- **One fleet size** in the main evaluation (20). Fleets of 14 and 26 were tried only as robustness checks on TUNING.
- **No real data.** No NYC TLC replay, no sensor data.
- **Synthetic warnings.** The warning generator knows the true schedule. Only spikes have precursors. The estimator assumes known warning quality and lead.
- **Scripted reviewers.** Simulated reviewers are scripts; there was no human-subject study. Card confidence weights are hand-set.
- **Linear forecaster** (scikit-learn blocked), not gradient boosting.
- **Approximate prices, not duals.**
- **Stretch goals:**
  - done: (i) shock + drift, (ii) long horizon;
  - replaced: (iii) BOCPD by CUSUM;
  - not done: (iv) fairness;
  - partly done: systematic stress tests / worst-case report.
- **Statistics:** 30 paired seeds per cell; no multiple-comparison correction anywhere. Many cells sit close to 0 (three are borderline).

### 10.2 Unresolved items

1. **A2 tuning value 19.533 vs 19.467.** `results/a2_frozen_config_v1.json` records "A2 (selected)" = 19.533 tuning-seed unmet. Its own tuning log and re-runs give 19.467 (NetworkX). Cause unknown (consistency report C6). Quote 19.47, with "tuning seeds, NetworkX, no CI". On OR-Tools the same configuration gives 19.867 (README).
2. **12.67 Oracle** (`results/headroom.csv`): not reproducible; superseded; never quoted.
3. **The offline bundle** carries pre-Step 7 documentation wording.
4. **Day 2's original backend** was not recorded at the time; the identical OR-Tools re-run makes OR-Tools consistent with it.
5. **Nothing after `0e54504` is committed:** prototype, Day 4 outputs, audits and this report.

### 10.3 What this does and doesn't show

| It shows (on this simulator, with these parameters) | It does not show |
|---|---|
| A forecast-driven min-cost-flow planner (A1) had significantly fewer unmet requests than a return-home rule in 4 of 7 scenarios (COLLAPSE borderline); the pre-set criterion was met in 2 of 7. | That A1 beats a good simple baseline: against `A0_none` and `NominalPlanner` it tied in 6 of 7 and lost in 1. |
| ACI keeps coverage near the 80% target, also over 600 steps. | That calibrated uncertainty reduces unmet demand (ACI ablation: no significant effect; misspecified-demand family: no effect). |
| A Poisson CUSUM detects spikes within 1.6–7.4 steps with 0.17–0.40 false alarms per 100 steps. | That change detection reduces unmet demand; or anything about BOCPD (not built). |
| With clean synthetic warnings, A2 had fewer unmet than A1 at leads 2–10 (descriptive); false alarms cost about 31–32 extra trips per NO_SHOCK run at rate 3.0 (preregistered H2). | That early warning helps at the preregistered moderate quality (H1 inconclusive), or that A2 beats the nominal planner with warnings (H3 inconclusive). |
| A clairvoyant planner has 19–51% fewer unmet than A0, so there is headroom. | How much of that headroom is "anticipation": the Oracle also knows the realised Poisson noise. |
| The prototype reproduces stored runs exactly on OR-Tools and displays real model outputs. | New evidence: a single live run can go either way. |
| | Look-ahead value (multi-step vs myopic): not tested. |
| | Real-world validity, fairness, human-in-the-loop benefit. |

### 10.4 Discrepancies between documents found while writing this report

These are not new errors in the results, but a reader could trip over them.

- `results/architecture_figure_notes.md` says A2's evaluation "has not been completed". It was completed on 6 Dec (errata E2).
- `results/perceptron_submission_verification.md`, Part 4, says the Day 4 evaluation is "still running" and lists "Look-ahead: horizon 1 is not worse than the rolling horizon". Both are superseded: the evaluation ran (E2), and the horizon-1 ablation does not test look-ahead (E3).
- `results/a1_frozen_config_v3.json` (frozen, not to be edited) says, in its tuning log, that "perfect detection recovers ~10% of the Oracle gap". The corrected value is 8.5% at move cost 0.1 (E1).
- `results/day2_summary.md` §3 heads its solve-time columns "(networkx)", but the same file's header says the run's backend was not recorded and solve times indicate OR-Tools, and the OR-Tools re-run is identical. The "(networkx)" label appears to be wrong. **NOT VERIFIED** which backend produced the original run: only the re-run's backend is recorded.
- `results/day4_summary.md` stage 0 says "All Day-4 runs request backend=networkx". That held for tuning; the later evaluation ran both backends.

---

## 11. Project history

Dates and times are git commit timestamps (+0530) unless stated. Commit times show when work was committed, not necessarily when it was done. The only tag is `integration-v1` → `35ba56b`.

| Date | Stage | Commits | What |
|---|---|---|---|
| 29 Nov 2026 17:21 | Day 1 | `cf97f2b` | Simulator, demand, travel matrix, A0, metrics, PettingZoo wrapper, calibration; 69 tests passing |
| 29 Nov 17:33 | Day 2 Stage A | `6272348` | `dispatch_feasible_only`, scenarios, belief interface, min-cost-flow coordinator, headroom check |
| 29 Nov 17:54 | Day 2 Stages B/C | `b890259` | NominalPlanner, quantile forecaster, ACI, reliability, zone agents, A1, frozen config |
| 29 Nov 18:17–18:20 | Day 2 Stage D | `62a7dc1`, `49acc64`, `c4d2929` | Evaluation (2,100 runs), summary, figures; backend statement corrected |
| 29 Nov 18:50–18:59 | Day 3 stage 1 | `5672aa2`, `a15f251` | Backend recorded per run; Day 2 re-run on OR-Tools identical; backend cross-check |
| 29 Nov 19:18–22:27 | Day 3 stages 2–7 | `54b32f3`, `dc6ca3d` | Diagnostics, CUSUM, v3 config, exploratory count models, robustness, replay figure |
| 3 Dec 23:48–23:52 | Day 4 stages 0–2 | `4061616`, `ea3edc4`, `e61ded0` | Oracle-number explanation; warning signals, presets, NO_SHOCK; estimator |
| 3 Dec 23:50–23:54 | Day 4B stages 1–4 (branch `day4b-review-replay`) | `982db34`, `b6a695a`, `d6cf29a`, `eb47072` | Cards, summaries, reviewer layer, simulated-reviewer runner |
| 6 Dec 05:58 | Day 4 stage 3; Day 4B stage 5; merge | `4bcb5cb`, `2ba3f8a`, `30cff47`, `35ba56b` (tag `integration-v1`) | A2 / Nominal_warn / RiskHeuristic and frozen A2 config; replay; merge of Day 4B |
| 6 Dec 06:12 | Integration | `e2e7987`, `010cb1f` | Unified README, integration tests, unification report |
| 6 Dec 06:45 | Hypotheses | `0e54504` (HEAD) | `results/day4_hypotheses.md` committed before the evaluation |
| 6 Dec 07:22 onward | Day 4 evaluation | not committed | `results/day4_eval/`: NetworkX then OR-Tools, plus the false-alarm sweep |
| 6 Dec | Prototype Step 1 (Phase 1 inspection) and Step 2 (engine audit) | not committed | `prototype_phase1_inspection.md`, `prototype_phase2_report.md` |
| 8 Dec | Prototype Steps 3–5 | not committed | Front end; intelligence and results panels, Oracle line, stability; launcher, self-check, recorded mode, offline bundle, runbook |
| 8 Dec | Step 6 | not committed | Claims audit, consistency report, `final_numbers.json` / `final_tables.md` |
| 8 Dec | Step 7 | not committed | Errata, Oracle reconciliation, bootstrap sensitivity; README and prototype docs corrected in place |
| 9 Dec | This report | not committed | `results/report/` |

---

## 12. Appendices

### Appendix A. Repository map

```
MAVRYX/
  environment/      simulator, demand, travel matrix, policy interface, PettingZoo wrapper
  forecasting/      quantile forecaster, ACI + reliability, Poisson fallback, beliefs, CUSUM
  agents/           zone agents, A1, planner policies (Nominal, Oracle, GreedyDemand, CurrentRateOracle)
  optimization/     marginal-value bids, min-cost-flow coordinator
  earlywarn/        warning signals, presets, estimator, mixture belief, A2 / Nominal_warn / RiskHeuristic, Day 4 harness
  review/           cards, adapters, summaries, reviewer layer, simulated-reviewer experiment, CLI demo
  replay/           trace recorder, renderers, HTML template
  evaluation/       scenarios, metrics, experiments, suite, registry, Day 2 / Day 3 reporting, detection stats
  visualization/    Matplotlib figures (Day 1 dashboard, Day 2 figures)
  prototype/        interactive demo (untracked): engine, server, launcher, registry, overlay, recording, static page, tests' helpers
  tests/            pytest suites (pre-existing and test_prototype*.py)
  results/          stored outputs, frozen configs, reports, Day 4 evaluation, audits, this report
  *.py              runners: main, calibrate, run_day2/3/4, headroom*, diag_*, stage_b, make_*
  *.bat             demo launch files (untracked)
```

### Appendix B. Index of reports and results files

| File | One line |
|---|---|
| `README.md` | Unified project README; Day 1–3 development log; prototype section; corrected lines marked |
| `ENVIRONMENT.md` | Run environment notes |
| `results/final_numbers.json`, `final_tables.md` | Single source of quotable numbers (Step 7) |
| `results/errata.md` | Corrections E1–E6 |
| `results/claims_audit.md` | Wording audit, 23 entries |
| `results/consistency_report.md` | Conflicting values C1–C12 and their causes |
| `results/oracle_reconciliation.md` | The five TUNING Oracle values |
| `results/bootstrap_sensitivity.md`, `.csv` | 10 bootstrap seeds × 20,000 resamples |
| `results/day2_summary.md`, `day2_interpretation.md` | Day 2 write-up (historical; see errata E4) |
| `results/day2_metrics.csv`, `day2_metrics_rerun_ortools.csv`, `day2_metrics_networkx_planners_seeds0-9.csv` | Day 2 per-run metrics; OR-Tools re-run; NetworkX cross-check |
| `results/day2_summary.csv`, `day2_success.csv`, `day2_a1_vs_*.csv` | Day 2 summaries, criterion, head-to-head tables |
| `results/day3_summary.md`, `day3_text_*.md` | Day 3 write-up (historical; see E1, E3) |
| `results/day3_7scen_table.csv`, `day3_combined_7scen.csv` | Day 3 paired table and combined per-run file |
| `results/day3_cd_metrics.csv`, `day3_detection.csv`, `day3_noshock_metrics.csv` | Change-detection runs and statistics |
| `results/day3_expl_metrics.csv`, `day3_exploratory_*.csv` | Exploratory misspecified-demand runs |
| `results/day3_robust_metrics.csv`, `day3_robust_table.csv` | Robustness runs |
| `results/diag_current_rate_tuningseeds.csv`, `diag_larger_spike_tuningseeds.csv` | Day 3 diagnostics (tuning seeds) |
| `results/headroom.csv`, `headroom_initial.*`, `headroom_exploratory.csv` | Stage A headroom checks (`headroom.csv` superseded) |
| `results/a1_frozen_config.json`, `a1_frozen_config_v3.json`, `a2_frozen_config_v1.json`, `day4_estimators.json` | Frozen configurations |
| `results/tune_*.csv`, `stage_b_tuning_seeds.csv`, `day4_tuning_log.csv` | Tuning logs (tuning seeds) |
| `results/day4_hypotheses.md` | Preregistered H1–H4 |
| `results/day4_summary.md` | Day 4 summary (stage 0 and completion section) |
| `results/day4_calibration_*.csv` | Estimator calibration (tuning-side data) |
| `results/day4_eval/*.md` | Hypothesis evaluation, lead-time table, false-alarm sweep, backend comparison, reproducibility report |
| `results/day4_eval/{networkx,ortools}/` | Day 4 raw metrics and derived tables per backend |
| `results/day4b_review_table.csv`, `day4b_review_metrics.csv` | Simulated-reviewer experiment |
| `results/day4b_replay.*` | Replay trace, HTML, PNGs |
| `results/fig_*.png` | Day 2–3 figures and the architecture figure (`.svg`, `.pdf` too) |
| `results/architecture_figure_notes.md` | Notes for the architecture figure |
| `results/unification_report.md` | Merge of Day 4B into master |
| `results/submission_verification.md`, `perceptron_submission_verification.md` | Submission checks (the first is superseded by the second) |
| `results/prototype_phase1_inspection.md` … `prototype_phase7_report.md`, `prototype_final_state.md` | Prototype Steps 1–7 and final state |
| `results/prototype_screens/` | 70 screenshots |
| `results/calibration.json`, `simulation_history.csv`, `zone_metrics.csv`, `summary_metrics.json`, `demand_unmet.png` | Day 1 calibration and demo-run outputs |
| `results/scripts/` | Step 6–7 generators (final numbers, tables, bootstrap sensitivity) |
| `results/report/` | This report, its figures and scripts |

### Appendix C. Glossary

| Term | Meaning here |
|---|---|
| ACI | Adaptive Conformal Inference: an online update of the miscoverage level α so that realised interval coverage tracks a target (here 80%) |
| Adaptation time | Steps after a shock until 5-step-smoothed unmet re-enters ±10% of its pre-shock level after leaving it |
| BOCPD | Bayesian Online Change-Point Detection: proposed, **not implemented** |
| CUSUM | Cumulative-sum change detector; here a one-sided Poisson log-likelihood-ratio form per zone |
| Clairvoyant / Oracle | Planner that sees the realised future counts for its 6-step horizon; benchmark only, not a guaranteed lower bound per seed |
| Current-rate Oracle | Diagnostic planner told the true current rate; no foresight |
| Gap closed | (A0 − policy) / (A0 − Oracle), from means |
| Headroom | (A0 − Oracle) / A0 |
| Lead time | Steps between the start of a warning precursor and the spike onset |
| Marginal value | V_u = P(demand + pending > u): the chance that the (u+1)-th unit in a zone has a request to serve |
| Min-cost flow (time-expanded) | Network over (zone, step) nodes whose cheapest flow gives the repositioning plan |
| Move penalty | Cost per move arc, discouraging thrashing |
| No recall | Travelling or serving vehicles cannot be redirected |
| Paired bootstrap | Resampling per-seed differences between two policies run on the same traces |
| Pending | Requests still waiting at the end of the run; counted in "unmet incl. pending" |
| Preregistration | Hypotheses and analysis committed before the evaluation was run (`0e54504`) |
| Randomized PIT | u = F(y−1) + V·p(y): a coverage score that is exactly uniform for calibrated discrete forecasts |
| Reliability | r = clip(1 − abs(coverage − 0.8)/0.3, 0, 1) over the last 30 outcomes |
| Approximate unit price | The value of the lowest-value serve arc carrying flow in a zone; a coordinator output, not a dual |
| WIN / tie / LOSS | 95% paired bootstrap CI above 0 / containing 0 / below 0 |

### Appendix D. Number → source

Numbers grouped by section. "FT" = `results/final_tables.md` (machine-readable `results/final_numbers.json`).

| Numbers | Source |
|---|---|
| 8 zones, 20 vehicles, `max_wait` 4, service 3, travel matrix, base rates, 2.64 | `environment/travel_matrix.py`, `environment/demand_generator.py`, `environment/simulation.py`, README §11 |
| Scenario shock parameters, 200 / 600 steps | `evaluation/scenarios.py` |
| A1 frozen parameters (H 6, γ 0.05, α 0.2, window 120, retrain 20, min_train 40, move cost 0.5), NominalPlanner (window 20, mc 0.25), Oracle (mc 0.1) | `results/a1_frozen_config.json`, `evaluation/policies_registry.py` |
| CUSUM parameters (h 8, r 3, span 40, floor 0.3, warm-up 20, hold 20, window 5, factor 1.0) | `results/a1_frozen_config_v3.json` |
| A2 parameters (2.0, 0.05, 1.5, 0.05, 3; RiskHeuristic 0.2, 2, 3; prior 2/4/6/10/14) | `results/a2_frozen_config_v1.json`, `earlywarn/belief.py` |
| Warning presets (0.05/0.1/0.10/0.10 …) and leads 0/2/5/10 | `earlywarn/config.py` |
| Brier skill 0.281 / 0.064 / 0.011; 0.117 / 0.015 / 0.000 | FT §5 coverage (`results/day4_calibration_summary.csv`) |
| 2,100 runs, 0 fallbacks, Day 2 | `results/day2_summary.md` line 3; `day2_metrics_rerun_ortools.csv` |
| 7-scenario table (17.70 … 49.17; all diffs and CIs; 19/6/5 counts; 4/3/0, 0/6/1, 2 of 7) | FT §1 (`results/day3_7scen_table.csv`, `day3_combined_7scen.csv`, `day2_success.csv`) |
| Borderline ranges (0.033–0.067, 0.0237, −0.03 to −0.07, +0.03 to +0.07), 10 seeds × 20,000 | `results/bootstrap_sensitivity.md` |
| Headroom table (20.60 … 35.23; 39.3 … 31.0; 0.36 …) | FT §2 |
| Oracle values 12.50, 12.97, 12.67, 14.97, 15.17 | `results/oracle_reconciliation.md` |
| Coverage 0.8035 … 0.8191 | `results/day2_summary.md` §3 |
| A1 vs A1_noACI diffs | `results/day2_a1_vs_noaci.csv` |
| GreedyDemand 24.60, 44.83, 59.47; ablation spread | computed for this report from `results/day2_metrics_rerun_ortools.csv` (means only) |
| Repositioning trips 0.3–4.3, 1.43, 0.37, 4.30 | `results/errata.md` E5; `results/day3_7scen_table.csv` (`repo_trips`) |
| A0 return-home vs none 72.7 vs 69.6, +3.07 [+0.30, +5.90] | README §15 |
| Horizon-1: 0 trips, 210 of 210, −1.07 [−2.23, −0.07] | FT §4; `results/errata.md` E3 |
| 1.3 vs 3.0 forecast after onset | `forecasting/change_detection.py` docstring |
| About 1.5 repositioning trips per run (tuning seeds) | README §16 stage 2 |
| CUSUM table (0.17 … 49.20), 0.40, 0.80, 20 of 30 | FT §3 (`results/day3_detection.csv`, `day3_noshock_metrics.csv`) |
| A1 − A1_cd and Nominal − Nominal_cd | FT §3 |
| Exploratory table (35.97 … 22.57; +3.80 [+1.63, +5.80] …) | `results/day3_exploratory_table.csv` |
| Robustness: +0.43 [+0.07, +0.80]; −1.10 [−2.00, −0.27]; fleet 14/26, ×0.7/×1.3, max_wait 3/6 | `results/day3_robust_table.csv` |
| Current-rate diagnostic 22.93, 20.47, 20.37, 20.30, 19.90/20.00/19.90/20.63, 14.97, 8.5%, 10.3% | FT §3; `results/errata.md` E1 |
| Day 4 design (6,300, 150 cells, 42 runs, 750 sweep runs, seeds 2000–2099) | `results/day4_eval/day4_reproducibility_report.md` |
| H1–H4 values | FT §5 |
| Lead-time table and pooled means (22.67 … 16.67) | FT §5; `results/day4_eval/*/day4_lead_time_table.csv` |
| Sweep values 0.73, 60.40, 33.20, 20.90, 23.28 | `results/day4_eval/day4_false_alarm_sweep.md` |
| Backend agreement (150/150 … 48/150), 2,167, −0.068, 16 | `results/day4_eval/day4_backend_comparison.md`; FT §5 |
| Day 4 coverage 0.802–0.804 | FT §5 |
| A2 tuning 19.533 / 19.467 / 19.867; A1 20.30; Oracle 15.17 | `results/a2_frozen_config_v1.json`; README lines 110, 119–121 |
| Hypotheses commit 06:45, evaluation start 07:22 | `results/errata.md` E2 |
| Day 4B review table values; 720 runs | `results/day4b_review_table.csv`; README |
| Prototype latency (27.4 … 173.6), 233.0, tick floors 200/300/350 | FT §6 |
| Parity 42/42, 32/42, 4 of 4, 9 cells | FT §6; `results/prototype_final_state.md`; `results/prototype_phase5_report.md` |
| Soak 15 of 15, 5 passed (557 s, 694 s, 379 s) | FT §6 |
| Bundle 50.8 MiB, 16 wheels, `a7edb712…`; restart 2.0 s; self-check 10–19 s; 47% re-drawn | `results/prototype_final_state.md`; `results/prototype_phase5_report.md`; `results/prototype_phase1_inspection.md` |
| Test counts (69 … 203), 208 collected by file | FT §6; `results/prototype_final_state.md`; commit `cf97f2b` message |
| Frozen-file hashes | `results/day4_eval/day4_reproducibility_report.md` |
| Commit hashes and times | `git log` (9 Dec 2026) |
| Single-seed Oracle 13 vs A1 12 (TUNING seed 0, OR-Tools) | `results/prototype_final_state.md` parity table |
