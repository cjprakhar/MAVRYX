# MAVRYX prototype, Phase 1: technical inspection

Written for: the team lead deciding whether to approve Phase 2 of the finals prototype (Perceptron 2026, Theme 4, Problem 7; finals 15-18 December 2026).

Date of inspection: 6 December 2026. Read-only: no research code, frozen file, test or existing result was modified; nothing was committed; `results/day4_eval/` was not touched. The only repository file created for this step is this report. Measurement scripts and raw outputs are outside the repository, in the session scratch folder (`...\scratchpad\phase1\`).

Tags: **[V]** = verified by reading the code or running it. **[A]** = assumption, with what is missing to verify it.

## 0. Read this first

1. **A first prototype already exists in this repository, untracked.** `prototype/` (engine, server, static page, README), `tests/test_prototype.py` and `start_demo.bat` were built earlier in this session, before this brief. It is a lock-step A0-vs-A1 demo with map, controls, A1 explanation panel, charts and 36 tests. Your brief reads as if no prototype existed, so I inspected the research code independently and then compared the existing prototype against your proposed architecture (sections 7-8). **Decision needed from you:** use it as the Phase 2 base (recommended) or start over. **[V]**
2. **The full prototype is possible with new files only.** No simulator, policy, coordinator or frozen-file change is needed. **[V]** (the existing prototype is the proof: 286 tests pass, no tracked research file changed).
3. **Parity is exact.** Stepping the real code by hand, five policies in lock-step on one shared trace, reproduced all 15 stored OR-Tools cells I tried, and A2 reproduced 3 of 3 stored Day-4 cells (section 4). **[V]**
4. **Single biggest risk: the venue laptop and the evidence, not the code.** Per-step cost is small (median about 9 ms for A1). The risks that can actually sink the demo are (a) the venue laptop blocking Python packages or DLLs, as happened here with scikit-learn and intermittently with OR-Tools, and (b) the research result itself: A1 beats the baselines in few scenarios and rarely repositions, so a live demo can honestly show ties or losses. Section 10.
5. **One design finding that changes the live-shock method:** regenerating a trace from the seed with an extra shock changes about 47 % of the future counts in the *other* zones (section 4). The existing prototype does exactly that. A superposition overlay avoids it. Recommended change, in new code only.
6. **One of your preferred candidates should be challenged:** FastAPI is not installed in the project environment (nor uvicorn, Flask or pydantic). The standard-library server already does everything needed with zero installs. Section 7.

Repository note: `results/day4_summary.md` is modified and uncommitted; that is my Day-4 completion section from earlier in this session, listed here for completeness.

### Repository and machine state (recorded before any work) **[V]**

| item | value |
|---|---|
| branch / HEAD | `master` / `0e54504` "Day5: write Day-4 hypotheses H1-H4 before running the Day-4 evaluation" |
| tags | `integration-v1` |
| worktrees | `D:/iitb project/MAVRYX` (master), `D:/iitb project/MAVRYX-day4b` (`day4b-review-replay`, 30cff47, already merged into master by 35ba56b) |
| modified | `results/day4_summary.md` |
| untracked | `prototype/`, `tests/test_prototype.py`, `start_demo.bat`, `results/day4_eval/`, `results/architecture_figure_notes.md`, `results/fig_mavryx_architecture.{pdf,png,svg}`, `results/submission_verification.md`, `results/perceptron_submission_verification.md` |
| running processes | no Python process; Microsoft Edge and WebView2 (about 30 processes), one `node.exe` (a Codex runtime). Day 4 evaluation is not running. |
| load at start | CPU 32 % (instantaneous), 8 cores / 16 logical (AMD Ryzen 7 7435HS); free RAM 2.1 GB of 16 GB |
| OS / Python | Windows 11 Home Single Language 10.0.26200; Python 3.12.10 in `.venv-ortools` |
| frozen files | all five unchanged from HEAD: `results/a1_frozen_config.json` (b50b664c), `a1_frozen_config_v3.json` (2254640c), `a2_frozen_config_v1.json` (99d0d052), `day4_estimators.json` (71a4d44e), `day4_hypotheses.md` (623dd83f); hashes of LF-normalised content |

## 1. Existing architecture **[V]**

| package / file | role | key objects |
|---|---|---|
| `environment/` | simulator and demand | `simulation.py`: `Simulator`, `SimConfig`, `Request`, `Vehicle`; `policy.py`: `AllocationPolicy` (Protocol), `StepObservation`, `RepositionOrder`, `VehicleStatus`, `largest_remainder`; `demand_generator.py`: `DemandConfig`, `Shock`, `DemandTrace`, `generate_demand_trace`; `travel_matrix.py`; `pettingzoo_env.py`: `MavryxParallelEnv` (RL-style wrapper, target-count actions; **not needed** for the prototype) |
| `evaluation/` | scenarios, registry, metrics | `scenarios.py` (`all_scenarios()`, `no_shock()`, `EVAL_SEEDS` 0-29, `TUNING_SEEDS` 1000-1029); `experiments.py` (`Scenario`, `make_trace`, `run_episode`); `suite.py` (`make_policy`, `POLICY_FACTORIES`, `register_policy`); `policies_registry.py` (registered names); `baseline.py` (`A0Policy`); `metrics.py` (`compute_metrics`) |
| `agents/` | planner policies | `planner_policy.py`: `PlannerPolicy`, `NominalPlannerPolicy`, `OraclePolicy`, `GreedyDemandPolicy`; `a1.py`: `A1Policy`; `zone_agent.py`: `ZoneAgent` |
| `forecasting/` | beliefs | `calibrated_belief.py` (`A1Config`, `CalibratedQuantileBelief`), `quantile_forecaster.py`, `calibration.py` (ACI, reliability), `poisson_fallback.py`, `change_detection.py` (`PoissonCUSUM`, `ChangeDetectionBelief`), `belief.py` (`NominalBelief`, `OracleBelief`) |
| `optimization/` | bids and flow | `bidding.py`, `coordinator.py` (`Coordinator`, `CoordinatorConfig`, `Plan`; backends `ortools` / `networkx`) |
| `earlywarn/` (A2) | warning signals | `signals.py` (`generate_warnings`, `WarningSignals`), `belief.py` (`WarningMixtureBelief`, `AlertTracker`), `policies.py` (`make_warning_policy`, `WarningHarness`, `RiskHeuristicPolicy`), `estimator.py`, `config.py` (presets, `LEAD_TIMES`) |
| `review/` (Day 4B) | read-only adapters, cards, reviewer | `adapters.py` (`PolicyAdapter`, `A1Adapter`, `NominalAdapter`, `make_adapter`, `register_adapter`, `build_card`, `group_orders`), `cards.py`, `summary.py` (`summarise_card`), `reviewer.py` (`ReviewedPolicy`, reviewers) |
| `replay/` | offline replay | `trace.py` (`build_trace`, `record_policy`), `render.py`, `template.html`, `run.py` |
| `visualization/` | static matplotlib only (`dashboard.py`, `day2_figures.py`) | no web dashboard |
| `prototype/` (untracked, new) | interactive demo | `engine.py`, `server.py`, `__main__.py`, `static/{index.html,app.js,app.css}` |
| `tests/` | pytest | 286 passed today including 36 prototype tests (README still says 116/149; stale) |

**Existing frontends:** only the static replay page `results/day4b_replay.html` (generated from `replay/template.html`, 372 KB, play/pause timer and slider over a saved trace, a policy selector) and the untracked `prototype/static/`. Neither loads anything from a network: a grep found only one `http://` string in `replay/template.html` (the SVG namespace) and none in `prototype/static/`. **[V]**

**Dependencies:** `requirements.txt` pins numpy 2.5.2, pandas 3.0.6, matplotlib 3.11.2, pytest 9.2.0, gymnasium 1.4.0, pettingzoo 1.27.0, ortools 9.15.6755, networkx 3.6.1. Importing the prototype server loads only numpy, pandas (and their dateutil/tzdata) from third parties; networkx loads lazily, OR-Tools only if selected. scipy and scikit-learn fail to import here (documented Windows Application Control block); nothing uses them. **[V]**

**Startup commands** (README and code):

```
python main.py                       # A0-only demo episode, writes results/ (not suitable for the prototype)
python run_day2.py eval|report|figures ; python run_day3.py ... ; python run_day4.py eval|fa_sweep
python -m replay.run                 # builds an offline replay (writes results/day4b_replay*)
python -m pytest -v                  # 286 passed today
python -m prototype [--port 8765 --backend auto|ortools|networkx --no-browser]   # new, untracked
start_demo.bat                       # new, untracked; passes arguments to python -m prototype
```

## 2. Interfaces and one-step capability **[V]**

### Real workflow

```python
from evaluation.scenarios import all_scenarios, no_shock           # evaluation/scenarios.py
from evaluation.experiments import make_trace                      # make_trace(scenario, seed) -> DemandTrace
from environment.simulation import Simulator                       # Simulator(config: SimConfig, trace: DemandTrace)
from evaluation.suite import make_policy                           # make_policy(name) -> policy (registry / factory)
from review.adapters import make_adapter, build_card               # read-only view of A1 internals

scenario = all_scenarios()["TUNING"]                               # or "SHOCK_PLUS_DRIFT", ..., no_shock()
trace    = make_trace(scenario, seed)                              # whole horizon pre-generated, policy-independent
policy   = make_policy("A1")                                       # "A0","A0_none","NominalPlanner","A1","A1_cd", ...
sim      = Simulator(scenario.sim, trace)
sim.reset(policy.initial_allocation(scenario.sim.fleet_size, sim.n_zones))   # also resets belief and coordinator stats
adapter  = make_adapter(policy)                                    # A1Adapter / NominalAdapter / generic (A0)
while not sim.done:
    obs    = sim.begin_step()            # arrivals, completions, expiry, DISPATCH (shared rule); returns StepObservation
    orders = adapter.propose(obs)        # == policy.reposition(obs); A1: belief.update -> bids -> coordinator.plan
    card   = build_card(adapter, obs, orders, scenario.name)   # optional, read-only
    sim.end_step(orders)                 # apply repositioning of AVAILABLE units, record history, t += 1
metrics = compute_metrics(sim.result())
```

A2: `make_warning_policy("A2", load_estimator(preset, lead), None)`, `signals = generate_warnings(scenario.demand, seed, preset(name, lead), scenario.sim.travel)`, `WarningHarness(policy, signals).reposition(obs)`. A2 is **not** in the registry. Wrapper order with the reviewer: `ReviewedPolicy(WarningHarness(a2, signals), reviewer)` (tested in `tests/test_integration_day4_day4b.py`).

### Questions

| question | answer | evidence |
|---|---|---|
| Initialise, reset, seed, scenario? | Yes. The **seed lives in the trace**, not in the simulator: `make_trace(scenario, seed)`. `Simulator.reset(allocation)` takes only the initial layout. | `evaluation/experiments.py:83`, `environment/simulation.py:149` |
| Advance exactly one timestep? | Yes: `begin_step()` then `end_step(orders)` (must alternate; `RuntimeError` otherwise). | `simulation.py:188,299` |
| Each of A0, A0_none, NominalPlanner, A1, A1_cd makes exactly one decision per step? | Yes. All five stepped one tick at a time, in lock-step, and matched stored results (section 4). A2 too. | parity run |
| Pause and resume without losing state? | Yes. All state lives in ordinary Python objects (forecaster window, ACI states, reliability monitors, CUSUM, coordinator stats); nothing runs between calls. Tested with a real 1 s pause. `copy.deepcopy((sim, policy))` also works (21 ms, 273 KiB pickle) and the copy continued identically, so **checkpoint and step-back are feasible**. | parity run C |
| Registry / factory / common base? | Yes: `evaluation.suite.make_policy` (names registered in `evaluation/policies_registry.py`: A0, A0_none, GreedyDemand, NominalPlanner, Oracle, A1, A1_noACI, A1_horizon1, A1_noReliability, A1_noQuantiles, A1_cd, Nominal_cd, plus parametrised names such as `Nominal(w=10,mc=0.03,H=6)`). Common interface: `AllocationPolicy` Protocol (`initial_allocation`, `reposition`). Adapters for reading internals: `review.adapters.make_adapter`. | files above |

Cautions **[V]**: `CoordinatorConfig.backend` defaults to the env var `MAVRYX_BACKEND`, else `"ortools"`, with **no silent fallback** (a laptop without OR-Tools raises `BackendUnavailableError`); the prototype's `build_policy(name, backend)` selects it explicitly. `Oracle` needs `bind_oracle(trace)` and is clairvoyant, so it must never be shown as a deployable policy. The coordinator has a 0.5 s budget checked after the solve; an overrun falls back to a greedy rule and is counted (`coordinator.n_fallbacks`).

## 3. A1 step benchmark **[V]**

**Method.** External timing only (`time.perf_counter` around existing calls; instance-level wrappers around `belief.update`, `forecaster.maybe_retrain`, `policy.bids`, `coordinator.plan`; no source change). Per step: `begin_step`, `reposition`, `end_step`. 200-step episodes (TUNING seeds 0-2 = 600 steps; LARGER_SPIKE seeds 0-1 = 400 steps). Frozen A1 (`make_policy("A1")`, settings from `results/a1_frozen_config.json`), TUNING seeds 0, 1, 2 and LARGER_SPIKE seeds 0, 1, on each backend. Single process, no parallel workers. Warm-up: initialisation and imports are timed separately; step 0 is reported as the cold-start step and the first 40 steps (no quantile model yet) as their own class. Step classes are **disjoint**, assigned in this priority: cold start, retrain, pre-training, trained-without-solve, ordinary solve. Component rows (belief update, refit, bids, plan) overlap with the classes and are not additive.

**Conditions.** Python 3.12.10, Windows 11 (10.0.26200), AMD Ryzen 7 7435HS. Background load during the runs, sampled once per second: OR-Tools run mean 24 % CPU (n = 6, max 35 %); NetworkX run mean 13 % (n = 9, max 29 %); Edge and a Node process were running. **Classification: under light background load, not idle.** CPU time / wall time of the benchmark process was 0.98-1.02, so the process was not starved; real idle timings would probably be a little lower. **[A]** until repeated with other programs closed. Solver fallbacks in all 2000 A1 steps: 0.

**One-off costs.** Fresh-process imports: numpy 185 ms, pandas 836 ms, networkx 471 ms, OR-Tools min-cost-flow 66 ms, `evaluation.suite` + registry 870 ms; whole benchmark script import about 730-750 ms. `make_policy` + belief reset + simulator reset: 1.4-1.8 ms per episode (the first call in a process also pays lazy imports: 17 ms OR-Tools, 418 ms NetworkX). Demand-trace generation: 0.3-0.4 ms.


### A1, backend ortools (solver reported by the coordinator: ortools 9.15.6755)

Python 3.12.10; Windows-11-10.0.26200-SP0; OR-Tools importable True; import of the repository modules 750 ms.


**TUNING**, seeds [0, 1, 2], 600 steps in total. Model initialisation (make_policy + belief reset + simulator reset), ms per episode: 17.0, 1.4, 1.5; demand-trace generation 0.4 ms. Solver fallbacks: 0. CPU time / wall time per step: 0.98.

| step class (disjoint, priority order as listed) | n | mean | median | p95 | max |
|---|---|---|---|---|---|
| step 0 (cold start): policy decision (ms) | 3 | 8.22 | 3.59 | 16.66 | 18.11 |
| retrain steps (forecaster refit): policy decision (ms) | 27 | 92.36 | 102.94 | 140.55 | 156.70 |
| pre-training steps (no quantile model yet, no refit): policy decision (ms) | 114 | 3.04 | 2.89 | 3.78 | 4.90 |
| trained steps with no solve (no idle unit): policy decision (ms) | 102 | 8.10 | 7.57 | 9.75 | 37.23 |
| ordinary solve steps (trained, no refit): policy decision (ms) | 354 | 9.67 | 9.16 | 11.80 | 59.36 |
| step 0 (cold start): environment begin+end (ms) | 3 | 0.27 | 0.31 | 0.31 | 0.31 |
| retrain steps (forecaster refit): environment begin+end (ms) | 27 | 0.24 | 0.24 | 0.33 | 0.41 |
| pre-training steps (no quantile model yet, no refit): environment begin+end (ms) | 114 | 0.18 | 0.17 | 0.29 | 0.41 |
| trained steps with no solve (no idle unit): environment begin+end (ms) | 102 | 0.25 | 0.23 | 0.43 | 0.58 |
| ordinary solve steps (trained, no refit): environment begin+end (ms) | 354 | 0.21 | 0.19 | 0.35 | 0.65 |
| all steps: policy decision (ms) | 600 | 11.86 | 8.79 | 18.29 | 156.70 |
| all steps: environment begin+end (ms) | 600 | 0.21 | 0.19 | 0.35 | 0.65 |
| all steps: policy + environment (ms) | 600 | 12.07 | 9.01 | 18.60 | 156.94 |

Components inside the policy decision (overlapping, not additive across rows; ms):

| component | n steps | mean | median | p95 | max |
|---|---|---|---|---|---|
| belief update (incl. any refit) | 600 | 9.49 | 6.50 | 12.17 | 153.98 |
| forecaster refit, only steps that refit | 27 | 83.27 | 94.58 | 130.32 | 147.79 |
| bid construction (`policy.bids`) | 600 | 0.89 | 0.78 | 1.36 | 1.98 |
| coordinator `plan` (build + solve), only steps with a solve | 495 | 1.78 | 1.66 | 2.45 | 16.81 |

**LARGER_SPIKE**, seeds [0, 1], 400 steps in total. Model initialisation (make_policy + belief reset + simulator reset), ms per episode: 1.8, 1.5; demand-trace generation 0.3 ms. Solver fallbacks: 0. CPU time / wall time per step: 1.02.

| step class (disjoint, priority order as listed) | n | mean | median | p95 | max |
|---|---|---|---|---|---|
| step 0 (cold start): policy decision (ms) | 2 | 3.02 | 3.02 | 3.14 | 3.15 |
| retrain steps (forecaster refit): policy decision (ms) | 18 | 92.88 | 102.59 | 131.22 | 133.85 |
| pre-training steps (no quantile model yet, no refit): policy decision (ms) | 76 | 3.24 | 3.05 | 4.22 | 5.92 |
| trained steps with no solve (no idle unit): policy decision (ms) | 80 | 7.74 | 7.55 | 8.91 | 11.28 |
| ordinary solve steps (trained, no refit): policy decision (ms) | 224 | 9.43 | 9.21 | 11.99 | 13.85 |
| step 0 (cold start): environment begin+end (ms) | 2 | 0.25 | 0.25 | 0.29 | 0.30 |
| retrain steps (forecaster refit): environment begin+end (ms) | 18 | 0.25 | 0.24 | 0.43 | 0.43 |
| pre-training steps (no quantile model yet, no refit): environment begin+end (ms) | 76 | 0.20 | 0.18 | 0.32 | 0.38 |
| trained steps with no solve (no idle unit): environment begin+end (ms) | 80 | 0.31 | 0.30 | 0.47 | 0.58 |
| ordinary solve steps (trained, no refit): environment begin+end (ms) | 224 | 0.22 | 0.20 | 0.35 | 0.59 |
| all steps: policy decision (ms) | 400 | 11.64 | 8.70 | 13.41 | 133.85 |
| all steps: environment begin+end (ms) | 400 | 0.23 | 0.21 | 0.42 | 0.59 |
| all steps: policy + environment (ms) | 400 | 11.87 | 8.90 | 13.69 | 134.06 |

Components inside the policy decision (overlapping, not additive across rows; ms):

| component | n steps | mean | median | p95 | max |
|---|---|---|---|---|---|
| belief update (incl. any refit) | 400 | 9.33 | 6.53 | 10.28 | 130.20 |
| forecaster refit, only steps that refit | 18 | 83.92 | 95.58 | 121.16 | 121.23 |
| bid construction (`policy.bids`) | 400 | 0.91 | 0.81 | 1.37 | 2.29 |
| coordinator `plan` (build + solve), only steps with a solve | 314 | 1.77 | 1.65 | 2.52 | 3.86 |

### A1, backend networkx (solver reported by the coordinator: networkx 3.6.1)

Python 3.12.10; Windows-11-10.0.26200-SP0; OR-Tools importable True; import of the repository modules 731 ms.


**TUNING**, seeds [0, 1, 2], 600 steps in total. Model initialisation (make_policy + belief reset + simulator reset), ms per episode: 417.9, 1.6, 1.5; demand-trace generation 0.4 ms. Solver fallbacks: 0. CPU time / wall time per step: 1.00.

| step class (disjoint, priority order as listed) | n | mean | median | p95 | max |
|---|---|---|---|---|---|
| step 0 (cold start): policy decision (ms) | 3 | 9.32 | 9.39 | 9.69 | 9.72 |
| retrain steps (forecaster refit): policy decision (ms) | 27 | 98.51 | 105.07 | 136.19 | 199.27 |
| pre-training steps (no quantile model yet, no refit): policy decision (ms) | 114 | 9.08 | 8.92 | 11.33 | 12.51 |
| trained steps with no solve (no idle unit): policy decision (ms) | 102 | 8.04 | 7.70 | 10.12 | 12.18 |
| ordinary solve steps (trained, no refit): policy decision (ms) | 354 | 15.77 | 15.44 | 18.72 | 52.12 |
| step 0 (cold start): environment begin+end (ms) | 3 | 0.34 | 0.29 | 0.42 | 0.44 |
| retrain steps (forecaster refit): environment begin+end (ms) | 27 | 0.26 | 0.26 | 0.35 | 0.41 |
| pre-training steps (no quantile model yet, no refit): environment begin+end (ms) | 114 | 0.21 | 0.19 | 0.36 | 0.53 |
| trained steps with no solve (no idle unit): environment begin+end (ms) | 102 | 0.25 | 0.24 | 0.37 | 0.50 |
| ordinary solve steps (trained, no refit): environment begin+end (ms) | 354 | 0.22 | 0.21 | 0.34 | 0.51 |
| all steps: policy decision (ms) | 600 | 16.87 | 14.44 | 21.26 | 199.27 |
| all steps: environment begin+end (ms) | 600 | 0.23 | 0.21 | 0.36 | 0.53 |
| all steps: policy + environment (ms) | 600 | 17.10 | 14.64 | 21.56 | 199.55 |

Components inside the policy decision (overlapping, not additive across rows; ms):

| component | n steps | mean | median | p95 | max |
|---|---|---|---|---|---|
| belief update (incl. any refit) | 600 | 9.46 | 6.64 | 10.01 | 188.46 |
| forecaster refit, only steps that refit | 27 | 83.38 | 97.44 | 120.20 | 179.58 |
| bid construction (`policy.bids`) | 600 | 0.90 | 0.80 | 1.37 | 2.11 |
| coordinator `plan` (build + solve), only steps with a solve | 495 | 7.88 | 7.60 | 10.02 | 44.21 |

**LARGER_SPIKE**, seeds [0, 1], 400 steps in total. Model initialisation (make_policy + belief reset + simulator reset), ms per episode: 1.5, 1.5; demand-trace generation 0.3 ms. Solver fallbacks: 0. CPU time / wall time per step: 1.00.

| step class (disjoint, priority order as listed) | n | mean | median | p95 | max |
|---|---|---|---|---|---|
| step 0 (cold start): policy decision (ms) | 2 | 8.45 | 8.45 | 8.61 | 8.63 |
| retrain steps (forecaster refit): policy decision (ms) | 18 | 98.03 | 107.14 | 144.21 | 149.43 |
| pre-training steps (no quantile model yet, no refit): policy decision (ms) | 76 | 9.43 | 9.12 | 12.10 | 13.79 |
| trained steps with no solve (no idle unit): policy decision (ms) | 80 | 7.99 | 7.85 | 9.40 | 10.19 |
| ordinary solve steps (trained, no refit): policy decision (ms) | 224 | 15.85 | 15.22 | 19.08 | 50.98 |
| step 0 (cold start): environment begin+end (ms) | 2 | 0.26 | 0.26 | 0.30 | 0.30 |
| retrain steps (forecaster refit): environment begin+end (ms) | 18 | 0.26 | 0.26 | 0.40 | 0.42 |
| pre-training steps (no quantile model yet, no refit): environment begin+end (ms) | 76 | 0.20 | 0.18 | 0.32 | 0.53 |
| trained steps with no solve (no idle unit): environment begin+end (ms) | 80 | 0.34 | 0.30 | 0.54 | 1.01 |
| ordinary solve steps (trained, no refit): environment begin+end (ms) | 224 | 0.23 | 0.22 | 0.37 | 0.92 |
| all steps: policy decision (ms) | 400 | 16.72 | 14.21 | 20.87 | 149.43 |
| all steps: environment begin+end (ms) | 400 | 0.25 | 0.22 | 0.44 | 1.01 |
| all steps: policy + environment (ms) | 400 | 16.97 | 14.41 | 21.08 | 149.62 |

Components inside the policy decision (overlapping, not additive across rows; ms):

| component | n steps | mean | median | p95 | max |
|---|---|---|---|---|---|
| belief update (incl. any refit) | 400 | 9.55 | 6.69 | 10.39 | 139.92 |
| forecaster refit, only steps that refit | 18 | 85.36 | 99.26 | 127.45 | 131.83 |
| bid construction (`policy.bids`) | 400 | 0.91 | 0.81 | 1.42 | 2.14 |
| coordinator `plan` (build + solve), only steps with a solve | 314 | 7.97 | 7.62 | 10.24 | 42.52 |

### One decision step of every policy (TUNING, seed 0, all 200 steps each; ms)

| policy | backend | n | mean | median | p95 | max | env begin+end mean |
|---|---|---|---|---|---|---|---|
| A0 | ortools | 200 | 0.00 | 0.00 | 0.00 | 0.01 | 0.24 |
| A0_none | ortools | 200 | 0.00 | 0.00 | 0.00 | 0.00 | 0.16 |
| NominalPlanner | ortools | 200 | 2.44 | 2.53 | 3.41 | 6.09 | 0.20 |
| A1_cd | ortools | 200 | 11.98 | 9.18 | 14.87 | 134.32 | 0.21 |
| A1 | ortools | 200 | 11.75 | 8.68 | 15.53 | 156.70 | 0.21 |
| A0 | networkx | 200 | 0.00 | 0.00 | 0.00 | 0.01 | 0.25 |
| A0_none | networkx | 200 | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 |
| NominalPlanner | networkx | 200 | 8.04 | 8.45 | 11.64 | 33.35 | 0.23 |
| A1_cd | networkx | 200 | 16.72 | 14.42 | 18.43 | 176.40 | 0.23 |
| A1 | networkx | 200 | 17.23 | 14.39 | 21.86 | 199.27 | 0.23 |

### Reading

* **A1 is cheap per step:** median about 9 ms (OR-Tools) or 14 ms (NetworkX) for policy plus environment; p95 about 14-22 ms. The forecaster refit every 20 steps (after step 40) costs about 90-100 ms (max 199 ms), so a pause of roughly a tenth of a second on those steps is the worst case seen. Environment stepping is about 0.2 ms.
* **Backend matters little for the UI:** OR-Tools solves in about 1.7 ms against 7.9 ms for NetworkX, but total A1 time per step is 12 ms against 17 ms. NetworkX is fast enough for the venue.
* **A2** (3 cells, OR-Tools): decision time mean 12-13 ms, median about 10 ms, p95 12-16 ms, max 124-141 ms (refit steps). The same as A1. `NominalPlanner` decides in about 2.4 ms (OR-Tools) / 8 ms (NetworkX); A0 and A0_none in under 0.01 ms.
* **Whole interactive step:** the existing prototype advances both policies and builds the explanation in a mean of 16 ms, then builds and serialises the state in about 32-41 ms (payload 10 KiB at step 1, 54 KiB at step 100, 96 KiB at step 200), so roughly 50 ms per step over HTTP, about 20 steps per second at most. Enough for a 4-10 steps-per-second animation. **[V]**
* **Limits of this benchmark:** 5 episodes, one machine, light load; no idle baseline; LONG_HORIZON_REPEATED (600 steps) not run (**[A]** it scales linearly).

## 4. Paired runs and shared demand traces

### Questions **[V]**

| question | answer |
|---|---|
| Is demand independent of policy decisions? | Yes. `generate_demand_trace(config, seed)` draws the whole horizon from a dedicated stream, `spawn_streams(seed)[0]` of `SeedSequence(seed)` (`environment/demand_generator.py:178-191`). The simulator only reads `trace.counts[t]`. |
| Do policies consume random numbers that could change demand? | No. Policy randomness is owned by the policy: A1's belief creates `np.random.default_rng(cfg.seed)` (seed 0, randomized PIT) at reset (`forecasting/calibrated_belief.py:61`); A2's signals use a third stream `SeedSequence([seed, WARNING_STREAM])` (`earlywarn/signals.py:84`). I ran A1, A1_cd and NominalPlanner and compared the global numpy and Python `random` state before and after: **unchanged**. Reusing a seed is safe. |
| Pre-generate, save, load, replay a trace? | Pre-generate: yes (it is always pre-generated). Save/load: `DemandTrace` is two arrays plus a seed (`counts`, `rates`); saving is trivial (`np.savez` or lists in JSON), `fingerprint()` exists for checks. No saver exists in the repository; `replay.trace` saves *results*, not the demand. |
| Identical starting positions, travel times, fleet? | Yes: `initial_allocation` is `largest_remainder(DEFAULT_BASE_RATES, fleet)` for every planner and A0 (`agents/planner_policy.py:34`); `SimConfig` (fleet 20, travel matrix, wait 4, service 3) comes from the scenario and is shared. |
| Advance several policies in lock-step on one trace? | Yes. Each policy gets its own `Simulator` over the same `DemandTrace` object; the simulator never writes to the trace. |
| Shock overlay on the future part of a trace? | Yes, with a small external adapter (see below). Predefined deterministic variants also exist: TUNING, LARGER_SPIKE, MULTI_ZONE_SIMULTANEOUS, COLLAPSE, GRADUAL_DRIFT, SHOCK_PLUS_DRIFT, LONG_HORIZON_REPEATED, NO_SHOCK (`evaluation/scenarios.py`). |

### Parity and lock-step results (scripts outside the repository)

Method: five policies (A0, A0_none, NominalPlanner, A1, A1_cd) stepped one tick at a time on **one shared trace** with `begin_step` / `adapter.propose` / `end_step`, then compared with the stored per-run rows (`results/day2_metrics_rerun_ortools.csv`, `results/day3_cd_metrics.csv`, `results/day4_eval/ortools/day4_eval_metrics.csv`) on `total_requests, requests_served, unmet_demand, unmet_including_pending, units_moved, dispatch_trips, reposition_trips`. OR-Tools backend, because the stored rows are OR-Tools runs.

```
day3_cd_metrics policies: ['A1_cd', 'Nominal_cd'] scenarios: ['COLLAPSE', 'GRADUAL_DRIFT', 'LARGER_SPIKE', 'LONG_HORIZON_REPEATED', 'MULTI_ZONE_SIMULTANEOUS', 'SHOCK_PLUS_DRIFT', 'TUNING']

== A. lockstep (5 policies on ONE shared trace, one tick at a time) vs stored OR-Tools cells
TUNING | 0 | A0 | IDENTICAL | unmet_incl_pending 12 (stored 12), units_moved 283 (stored 283)
TUNING | 0 | A0_none | IDENTICAL | unmet_incl_pending 13 (stored 13), units_moved 219 (stored 219)
TUNING | 0 | NominalPlanner | IDENTICAL | unmet_incl_pending 11 (stored 11), units_moved 231 (stored 231)
TUNING | 0 | A1 | IDENTICAL | unmet_incl_pending 12 (stored 12), units_moved 224 (stored 224)
TUNING | 0 | A1_cd | IDENTICAL | unmet_incl_pending 12 (stored 12), units_moved 224 (stored 224)
SHOCK_PLUS_DRIFT | 8 | A0 | IDENTICAL | unmet_incl_pending 9 (stored 9), units_moved 380 (stored 380)
SHOCK_PLUS_DRIFT | 8 | A0_none | IDENTICAL | unmet_incl_pending 5 (stored 5), units_moved 203 (stored 203)
SHOCK_PLUS_DRIFT | 8 | NominalPlanner | IDENTICAL | unmet_incl_pending 8 (stored 8), units_moved 212 (stored 212)
SHOCK_PLUS_DRIFT | 8 | A1 | IDENTICAL | unmet_incl_pending 5 (stored 5), units_moved 203 (stored 203)
SHOCK_PLUS_DRIFT | 8 | A1_cd | IDENTICAL | unmet_incl_pending 5 (stored 5), units_moved 203 (stored 203)
LARGER_SPIKE | 0 | A0 | IDENTICAL | unmet_incl_pending 36 (stored 36), units_moved 270 (stored 270)
LARGER_SPIKE | 0 | A0_none | IDENTICAL | unmet_incl_pending 48 (stored 48), units_moved 186 (stored 186)
LARGER_SPIKE | 0 | NominalPlanner | IDENTICAL | unmet_incl_pending 52 (stored 52), units_moved 208 (stored 208)
LARGER_SPIKE | 0 | A1 | IDENTICAL | unmet_incl_pending 51 (stored 51), units_moved 190 (stored 190)
LARGER_SPIKE | 0 | A1_cd | IDENTICAL | unmet_incl_pending 51 (stored 51), units_moved 203 (stored 203)

== A'. solo run equals lockstep run (A1, TUNING seed 0)
identical: True

== B. A2 stepped manually (WarningHarness) vs stored Day-4 OR-Tools cells
A2 TUNING seed 0 moderate lead 5: IDENTICAL | unmet_incl_pending 12 (stored 12); decision ms mean 12.78 median 9.94 p95 16.02 max 140.75; alert steps 63
A2 TUNING seed 0 clean lead 5: IDENTICAL | unmet_incl_pending 13 (stored 13); decision ms mean 12.38 median 9.81 p95 14.40 max 126.18; alert steps 11
A2 SHOCK_PLUS_DRIFT seed 8 clean lead 5: IDENTICAL | unmet_incl_pending 8 (stored 8); decision ms mean 11.93 median 9.85 p95 12.42 max 124.19; alert steps 36

== C. pause / resume and snapshot: deepcopy of (simulator, A1) at step 100, continue both
deepcopy ok: True  21.4 ms
pickle size 273 KiB, 3.4 ms
original == copy == uninterrupted run: True | unmet_incl_pending 12

== D. does a policy touch global RNG state?
numpy global state unchanged: True | python random state unchanged: True

== E. live shock overlay on a pre-generated trace (TUNING seed 0; add SPIKE zone H x6, steps 60-89)
E1 regenerate-from-seed: rows before 60 unchanged: True
    future cells whose realised count changed: all zones 45.8%; zones other than H 47.1%
    expected-rate matrix changed outside zone H / window: 0 (max abs diff)
E2 superposition of independent Poisson((m-1)*rate) from a separate stream: all other cells identical: True | added requests 39 vs expected 36.0
    deterministic (same call gives same overlay): True
E3 simulator reads the trace arrays live (in-place edit visible): True

== F. A2 warning signals with a shock added (clean, lead 5)
signal steps that differ when the shock is added: (55, 166) (onset 60, lead 5, persist 3); count 112
steps before 55 unchanged: True
```

Result: **18 of 18 compared cells identical** on all seven fields (15 lock-step cells, 3 A2 cells). A solo run equals the lock-step run. A snapshot (`deepcopy`) at step 100 continued identically after a real pause. Policy code does not touch global RNG state.

### Live shock overlay: what works and what to avoid

* **Regenerating the trace from the seed with an extra shock** (what `prototype/engine.py` does now) leaves the past unchanged, but about **47 % of the future counts in the *other* zones are re-drawn**, because Poisson sampling consumes a variable number of random values. Both policies still see the same demand, so the comparison stays fair, but "everything else is the same world" is not true.
* **Superposition** keeps every other cell identical: add independent `Poisson((multiplier - 1) x rate)` draws from a separate stream (`SeedSequence([seed, k])`) to the shocked zone and window. It is exact for the default Poisson count model (the sum of independent Poissons is Poisson(m x rate)), deterministic, and I checked that all other cells are unchanged. The expected-rate matrix `trace.rates` must be updated too (used by the Oracle and by history). The simulator reads `trace.counts` live, so an in-place edit is seen by every simulator sharing the arrays (tested). **[V]** for the Poisson model; **[A]** for the exploratory negative-binomial / bursty models (not used in the demo).
* **Recommendation:** keep the shared-array in-place approach, replace regeneration by superposition. New code only (class B).
* **A2 and live shocks.** Warning precursors start `lead` steps before onset. Adding a shock changes the signals from `onset - lead` onward (checked: first changed step 55 for onset 60, lead 5; the water-level channel keeps a decaying tail of about 50 steps). A shock injected *now* has its precursor window already in the past, so **A2 can only benefit from shocks scheduled at least `lead` steps ahead**; a "trigger now" button will make A2 behave like A1 for that shock. This is physically correct but must be explained or restricted in the interface. **[V]** at signal level; the policy-level effect was not run.

**Verdict:** paired, lock-step, reproducible runs work **with no change** to existing code; the existing prototype's external adapter (`prototype/engine.py`) already provides it. Safest method: one `DemandTrace`, one `Simulator` per policy, policy objects owned by the session, lock-step ticks, superposition overlay.

## 5. A1 observability matrix **[V]**

A = directly accessible attribute or return value. B = through an existing wrapper (`review.adapters` / `review.cards`). C = reconstructible from existing outputs without touching policy state. D = needs a source change. **No item is class D.** Reads were checked to be non-mutating: the prototype reads them every step and its runs still equal the stored ones (section 4); `tests/test_review_reviewer.py` also asserts approve-all equals unreviewed.

| item | class | where | available | recommended exposure |
|---|---|---|---|---|
| quantile forecast (raw q10-q90) | A | `policy.belief.forecaster.predict(obs.past_arrivals, obs.step)` -> `[Z, H, 5]`, `None` during cold start (`forecasting/quantile_forecaster.py:124`; for A1_cd use `policy.belief.base.forecaster`) | after `reposition` | server-side `explain` block, per zone and horizon |
| calibrated interval and mean | B | `adapter.forecast_pmfs(obs)` -> `[Z, H, K+1]`; `review.adapters._forecast(pmfs, z, h)` gives mean and the 80 % interval (`INTERVAL_LEVEL_PCT = 80`) from the pmf cdf. `_forecast` is a private helper: import by name or copy the 6 lines | after `reposition` | same block; flag zones on CUSUM hold (their pmf is replaced by Poisson) |
| ACI level | A | `policy.belief.agents[z].aci[h-1].alpha` | after `reposition` | per zone and horizon |
| reliability | A / B | `agent.last_reliability`; `adapter.reliability(obs)` (None on CUSUM-hold zones); coverage and calibration error in `agent.monitor` | after `reposition` | value plus the card's `reliability_flag` |
| marginal values / bids | B | `adapter.marginal_values(obs)` = `policy.bids(obs)` -> `[Z, H+1, U]` (pure read after `update`) | after `reposition` | first 8 units per zone and horizon |
| coordinator moves | A | `policy.last_plan` (`Plan`: `orders`, `status`, `solve_time`, `prices`, `objective`, `fallback`); `review.adapters.group_orders(obs, orders)` | after `reposition` | grouped as (from, to, units, travel steps) |
| approximate unit prices | A / B | `plan.prices`; `adapter.prices(obs)`, None unless the plan is optimal. **Coordinator outputs only, never inputs**; the UI must say so | after `reposition` | labelled "approx. price (output)" |
| final policy action | A | the `orders` returned by `reposition` / `adapter.propose` (with `ReviewedPolicy`, the executed orders can differ: see its `log`) | immediately | movement arrows |
| replanning information | A | `plan.status`, `plan.solve_time`, `coordinator.n_solves`, `n_fallbacks`, `solve_times`; `belief.n_refits` | after `reposition` | pipeline card 5 and 7 |
| CUSUM alarm state (A1_cd) | A / B | `policy.belief.det` (`sp`, `sm`, `run_up`, `run_dn`, `base`), `belief.hold_until`, `belief.log` (step, zone, direction), `belief.in_hold(t)`; `adapter.change_hold(obs)` | after `reposition` | per-zone hold flag and CUSUM statistic |
| warning signals / risk scores (A2) | A (not in review cards) | `policy.belief.tracker.raw` and `.cum` `[Z, H]` (onset probabilities), `policy.belief.pi` (mixing weights), `n_alert_steps`; raw channels `WarningHarness.signals.observation(step)` | after `reposition` | requires a small adapter: `review.adapters` hooks `risk_scores` and `warnings` return None for A2, and `A2` has no registration. Add `A2Adapter(A1Adapter)` in a new file and `register_adapter(...)` (the documented plug-in point), no edit to `review/adapters.py` |

Two details for the explanation text: `review.summary.summarise_card(card)` already produces templated plain-English sentences from a card (used by the replay); the card's `unavailable_fields` lists what a policy cannot provide, which the UI should show instead of leaving blanks.

## 6. Replay reuse **[V]**

| capability | Day 4B replay (`replay/`) |
|---|---|
| live stepping | **No.** `build_trace` runs each policy to the end, one after another, and writes JSON; `render_html` embeds it in `replay/template.html`. |
| saved traces | Yes: `save_trace` / `load_trace`; `python -m replay.run --from-trace`. |
| pause / resume / scrub | Yes, client-side only: Play/Pause timer (250 ms) and a slider over the saved steps. No reset to a different seed or scenario without regenerating. |
| multi-policy comparison | Yes, in the saved trace (`policies` dict, selector in the page); defaults A0_none, NominalPlanner, A1_cd, Oracle on TUNING seed 1000. Not lock-step live. |
| positions and movements | Yes: per step, units per zone by status (available / travelling / serving), pending, cumulative unmet, moves ordered. |
| intelligence panel | One recommendation card at one chosen step (`choose_card_step`), plus templated summary sentences per step and warnings list. No per-step forecast or bid charts. |
| shocks | Shock bands drawn from scenario metadata; no live injection. |

Three kinds of thing, kept apart: (1) **offline replay of finished experiments** = `replay/`; (2) **live interactive simulation** = the untracked `prototype/`; (3) **side-by-side paired replay** = either, with saved JSON for offline.

Reusable: `review.adapters` / `cards` / `summary` (read-only card building and templated text), `replay.trace.record_policy` as a model for a session export, the HTML replay as an **offline fallback** that works with no server. Must be built: live N-policy session, shock overlay, explanation charts from live data, A2 adapter, session export/import. Not reusable for live use: `replay/template.html` (hard-wired to a finished trace).

## 7. Recommended architecture

**Keep your candidate's shape, drop FastAPI.** One local Python process holds a session (one shared trace, N policy runs, lock-step); plain HTTP/JSON; Start/Pause/Resume as a client-side timer; static frontend, no build step, no CDN; saved session JSON as the offline fallback. All of this is already what `prototype/` does, on `http.server.ThreadingHTTPServer`, which needs no installs. Reasons not to add FastAPI: not installed in `.venv-ortools` (checked: fastapi, uvicorn, starlette, pydantic, flask, aiohttp, websockets all absent), it adds packages that must reach an offline venue laptop, and nothing here needs async or websockets (20 steps per second over plain requests is enough). **[V]** for the facts, **[A]** for the venue implication.

```mermaid
flowchart LR
  subgraph Browser["Browser (static, offline)"]
    UI["index.html + app.js + app.css<br/>map, controls, charts, panels<br/>Start/Pause = setTimeout loop"]
    SAVED["saved session JSON<br/>(offline fallback)"]
  end
  subgraph Proc["One local Python process (127.0.0.1)"]
    SRV["prototype/server.py<br/>ThreadingHTTPServer, JSON API<br/>/api/options /state /reset /step /shock"]
    SES["prototype/engine.py Session<br/>one shared DemandTrace (in-place overlay)<br/>checkpoints via deepcopy"]
    RUN["PolicyRun x N (lock-step)<br/>Simulator(SimConfig, trace)<br/>begin_step / end_step"]
    ADP["review.adapters (read-only)<br/>A1Adapter, A2Adapter (new, plug-in)"]
  end
  subgraph Research["Existing research code (unchanged)"]
    REG["evaluation.suite.make_policy<br/>frozen configs in results/*.json"]
    POL["A0, A0_none, NominalPlanner, A1, A1_cd<br/>agents/ forecasting/ optimization/"]
    A2["earlywarn: WarningHarness + signals (A2)"]
    CSV["results/*.csv (recorded runs, read-only)"]
  end
  UI -- "HTTP POST/GET" --> SRV --> SES --> RUN
  RUN --> REG --> POL
  RUN --> A2
  RUN --> ADP
  SES -. "recorded comparison" .-> CSV
  UI -. "export / import" .-> SAVED
```

### Proposed JSON state schema (contract for fixture-driven frontend work)

`GET /api/state` and every step/reset/shock reply return this object. Fixtures for the frontend can be saved from real runs. Fields marked `?` may be null; `explain` only for policies with an adapter.

```json
{
  "schema_version": 2,
  "meta": {
    "run_id": 3, "scenario": "SHOCK_PLUS_DRIFT", "seed": 8, "seed_set": "evaluation (0-29)",
    "horizon": 200, "fleet": 20, "max_wait": 4, "service_duration": 3,
    "zones": ["A","B","C","D","E","F","G","H"], "travel": [[0,2,3,"..."]],
    "backend": "ortools", "solver": "ortools 9.15.6755", "git_commit": "0e54504",
    "config_files": {"a1": "results/a1_frozen_config.json"},
    "shocks": [{"kind":"SPIKE","zones":["B"],"start":90,"end":129,"multiplier":8,"injected":false}],
    "modified": false
  },
  "t": 137, "done": false,
  "demand": [[0,1,0,0,2,0,1,0]],
  "true_rate": [[0.4,1.1,0.9,0.5,1.4,0.6,0.7,0.3]],
  "policies": [
    {
      "id": "A0", "name": "A0", "kind": "baseline", "label": "historical shares, idle units return home",
      "initial": [3,2,3,2,4,2,2,2],
      "zones": {"idle":[0],"travelling":[0],"serving":[0],"pending":[0],"cum_unmet":[0],"cum_served":[0]},
      "trips": [{"kind":"reposition","from":2,"to":1,"depart":136,"arrive":139}],
      "moves": [{"from":"C","to":"B","units":1,"travel":3}],
      "series": [{"unmet":0,"served":1,"cum_unmet":0,"pending":0,"idle":12,"travelling":2,"serving":6,
                  "dispatch_moves":0,"reposition_moves":0,"cum_moves":1}],
      "metrics": {"requests":0,"served":0,"unmet":0,"pending":0,"unmet_incl_pending":0,"service_rate":0.0,
                  "avg_response":0.0,"units_moved":0,"dispatch_trips":0,"reposition_trips":0,"utilisation":0.0},
      "explain": null
    },
    {
      "id": "A1", "kind": "agent", "...": "same fields as above, then:",
      "explain": {
        "step": 136, "quantile_model": true, "quantile_levels": [0.1,0.25,0.5,0.75,0.9], "refits": 5,
        "coverage_target": 0.8, "move_penalty": 0.5, "planning_horizon": 6,
        "solver": {"status":"optimal","ms":2.4,"objective":3.1,"fallbacks":0},
        "zones": [{"zone":"B","pending":0,"idle":1,"reliability":0.78,"coverage":0.87,"calibration_error":0.067,
                   "scored":30,"price":0.057,
                   "horizons": [{"h":1,"mean":2.53,"lo":0,"hi":6,"raw":[0,0.1,2.5,5.6,5.9],"aci_alpha":0.12,
                                 "bids":[0.677,0.52,0.41]}]}],
        "cusum": null,
        "warnings": null
      }
    }
  ],
  "recorded": {"A0": 9, "A0_none": 5, "NominalPlanner": 8, "A1": 5, "backend": "ortools"}
}
```

Additions for the complete version: `explain.cusum = {zone: {hold, stat_up, stat_down, last_alarm}}` for A1_cd; `explain.warnings = {zone: {p_onset: [H], alert: bool, signals: {...}}}` for A2; `meta.shocks[i].scheduled_ahead` for A2 lead; a `checkpoint` list for step-back; `export` = this object per step plus the trace arrays, written to one file for the offline fallback. The existing `/api/state` already matches this shape for A0 and A1 except `schema_version`, the `policies` array (today `baseline` and `a1` keys) and the new blocks.

## 8. Frozen-file and change audit

Classes: A no existing-code change; B new adapter or wrapper (new file); C change to existing non-frozen code; D frozen config change; E policy or coordinator source change. **[V]** unless noted.

| file | purpose | edit needed? | why | external adapter avoids it? | reproducibility risk | decision | class |
|---|---|---|---|---|---|---|---|
| `results/a1_frozen_config.json` | frozen A1 (v1) | No | read through `make_policy("A1")` | n/a | none if untouched | do not touch | A |
| `results/a1_frozen_config_v3.json` | frozen CUSUM settings (A1_cd) | No | read through `make_policy("A1_cd")` | n/a | none | do not touch | A |
| `results/a2_frozen_config_v1.json` | frozen A2 mixture and heuristic | No | read through `make_warning_policy` | n/a | none | do not touch | A |
| `results/day4_estimators.json` | frozen warning estimators | No | read through `load_estimator` | n/a | none | do not touch | A |
| `results/day4_hypotheses.md` | preregistered hypotheses | No | not used by the demo | n/a | none | do not touch | A |
| `environment/simulation.py` | simulator | No | two-phase API already supports one step | n/a | none | do not touch | A |
| `evaluation/suite.py`, `policies_registry.py` | policy registry | No | `make_policy` is sufficient; A2 built via `earlywarn.policies` | yes | none | do not touch | A |
| `agents/`, `forecasting/`, `optimization/` | policies and coordinator | No | all internals readable (section 5) | yes (adapters) | any edit would break parity | do not touch | A (E avoided) |
| `evaluation/scenarios.py` | scenario definitions | No | demo-only scenarios, if any, are defined in `prototype/` | yes | editing would change the research record ("never silently replace") | do not touch | A |
| `optimization/coordinator.py` time budget (0.5 s) | solve guard | No | raising it would change decisions on slow machines; show the fallback counter instead | yes | high if changed | do not change | E, not recommended |
| `review/adapters.py` | adapter registry | No | `A2Adapter` registered from a new file via `register_adapter` | yes | none | new file | B |
| new: shock superposition overlay | live shocks | New file/function | external edit of trace arrays | n/a | low | build in `prototype/` | B |
| new: A2 session (warnings, lead) | A2 in UI | New code | `WarningHarness` + `generate_warnings` exist | n/a | low | build in `prototype/` | B |
| new: checkpoint, step-back, session export/import | offline fallback | New code | `deepcopy` works | n/a | low | build in `prototype/` | B |
| `README.md` | documentation | Optional | stale test counts (116/149 vs 286) | n/a | none | leave; document in `prototype/README.md` | C (optional) |
| `requirements.txt` | pins | No | no new dependency | n/a | none | leave | A |
| `conftest.py`, existing tests | test setup | No | new tests live in `tests/test_prototype.py` | n/a | none | leave | A |

**Can the full prototype be built using only new files? Yes.** No D or E item is needed or proposed, so no justification or approval is requested for them.

## 9. Phase 2-6 estimates and schedule

**Assumptions [A]:** the untracked prototype is accepted as the base; one developer with about 4-5 productive hours per working day (your availability is not known to me); hours are active work, not including waiting; 30 % contingency is added to the MVP only. If you start over instead, add roughly 12-16 hours to the MVP.

| phase | already exists (untracked, tested here) | MVP tasks (A) | complete tasks (B) | active h (A / B) | acceptance, MVP |
|---|---|---|---|---|---|
| 2 Simulation integration | `Session`, `PolicyRun`, two-phase stepping, A0 / A0_none / Nominal as baseline, A1 with explanation, regenerate-style shock, 36 tests | superposition overlay; run **3 policies** at once (A0, A1, plus one of A0_none / NominalPlanner); backend switch tested; session export | N policies incl. A1_cd, A2 (+ `A2Adapter`, scheduled-ahead shocks), checkpoint and step-back, import | 3 / 9 | lock-step N=3 matches stored cells; shock leaves other cells unchanged; export reloads |
| 3 Visual simulation and controls | zone map, units, trips, heat, shock outline, Start/Pause/Resume/Step/Reset/seed/scenario/preset, speed, keyboard-free | your review of look and wording; projector sizes; large-font mode | step-back, keyboard shortcuts, scenario editor | 3 / 8 | all controls work; readable at 1366x768 and 1920x1080; no console errors |
| 4 Paired comparison | two maps, KPI tiles, comparison tables, 7 time-series charts | N=3 layout; clear "same demand" statement; per-zone unmet | multi-seed batch view with CI (read from recorded CSV), A0-A1 per-step diff | 3 / 8 | identical-conditions note true by test; numbers equal recorded |
| 5 Intelligence dashboard | 7-stage A1 pipeline cards, forecast and bid charts, zone table, decision text | wording review; A1_cd CUSUM hold flag; "what A1 did not do" statement | A2 warning/risk panel, templated sentences from `summarise_card`, uncertainty visuals | 3 / 10 | every number traceable to a policy output; no price shown as input |
| 6 Testing and polish | tests (36), `start_demo.bat`, e2e journey script (outside repo), README | fresh-machine install test; offline wheelhouse; venue checklist; rehearsal script; saved-session fallback | second-laptop soak test, accessibility, extended tests | 5 / 12 | clean start from one command on a second machine; 20-minute soak with no error |
| **total** | | **17 h (about 22 h with contingency)** | **about 47 h** | | |

**Calendar (finals 15 December).**

| date | work |
|---|---|
| 6 Dec | inspection (done); your decision on the base and scope |
| 7 Dec | phase 2 MVP (overlay, N=3, export) |
| 8 Dec | phase 3 and 4 MVP |
| 9 Dec | phase 5 MVP; first **venue-style install test on a different machine or user account** (finds the blockers early) |
| 10 Dec | phase 6: packaging, offline wheelhouse, fix what step 9 found |
| 11 Dec | full test suite and e2e journey; wording review with you; buffer |
| **12 Dec** | **MVP freeze** (no commit unless you say so) |
| 13 Dec | venue-laptop test (or the nearest equivalent) |
| 14 Dec | rehearsal, timing, fallback drill |
| 15-18 | finals |

MVP at 22 h against about 24-30 h available (6 working days x 4-5 h) fits, with little slack. **The complete version (about 47 h) does not fit by 12 December for one developer**; it fits only with two or three people or 8-hour days, which I would not assume.

**Postpone, in this order, if time runs short:** (1) A2 in the live demo and `A2Adapter`; (2) step-back and checkpoints; (3) multi-seed batch view; (4) the reviewer (`ReviewedPolicy`) in the interface; (5) LONG_HORIZON_REPEATED (600 steps) and a "stretch: abrupt + gradual in one run" demo beyond SHOCK_PLUS_DRIFT; (6) more than three policies at once; (7) mobile layout. The **minimum viable** target in the brief (rule-based baseline plus one agent under a sudden shift) is already met by the existing prototype in everything except your review.

**Venue-laptop checklist** (none of these could be run here; **[A]** until tested there):

1. Python 3.12 present, or bundled; pandas 3.0.6 and numpy 2.5.2 require a recent Python.
2. Offline install from a local wheelhouse into a fresh venv (`pip download` here, `pip install --no-index --find-links` there); test it on a second machine **before** the 12th.
3. Import probe: numpy, pandas, networkx, `ortools.graph.python.min_cost_flow` (DLL). On this machine OR-Tools was blocked on earlier days and works today; scikit-learn and scipy are blocked and not used. Fallback is `--backend networkx` (results differ slightly from the recorded OR-Tools runs; see risks).
4. Launch with a `.bat`, not a `.ps1`: on this machine running a `.ps1` was refused (PowerShell script execution disabled; policy undefined at every scope), which a venue laptop may share.
5. Browser: Edge or Chrome, `http://127.0.0.1` allowed, no proxy; no firewall prompt expected on loopback.
6. Windows Application Control or antivirus delaying first import (this machine: pandas 0.8 s, networkx 0.5 s).
7. Clean start from one command (`start_demo.bat`), then the end-to-end journey and `python -m pytest tests/test_prototype.py` as a smoke test on that machine.
8. Power plan (no sleep), display scaling 100-150 %, projector resolution.
9. Fallbacks: exported session JSON replay page (no server), plus your own laptop.

## 10. Risks and unresolved questions

### Risks, ranked (impact x likelihood)

| # | risk | impact | likelihood | mitigation |
|---|---|---|---|---|
| 1 | The venue laptop cannot run the stack (Python or wheel missing, DLL blocked, scripts disabled) | very high | medium | wheelhouse, second-machine install test by 9-10 Dec, `.bat` launcher, networkx backend, own laptop, offline replay page |
| 2 | The live demo shows the weak side of the evidence: A1 rarely repositions beyond what A0_none does (on SHOCK_PLUS_DRIFT seed 8 A1 and A0_none have identical unmet 5 and identical units moved 203), ties `A0_none` and the nominal planner, and lost to A0 on LARGER_SPIKE seed 0 (A0 36, A1 51). Judges may probe the claim | high | near-certain if shown live | the existing preset design shows the failure case; use "A1 beat A0 in 2 of 7 scenarios" wording; no BOCPD claim; prices labelled outputs |
| 3 | Backend differences change the live path: Solver choice changes trajectories for some policies (see `results/day4_eval/day4_backend_comparison.md` for the measured agreement per policy; I did not re-derive it here). The numbers in presets are OR-Tools; on NetworkX a preset can read differently | medium | medium | show solver and a "differs from recorded" note (exists); pick presets that hold on both |
| 4 | Time-budget fallback on a slow or loaded laptop (0.5 s checked after the solve; observed max plan time 44 ms, 11x margin) silently changes decisions | medium | low | display the fallback counter (exists on the pipeline card) |
| 5 | Live-shock semantics: regenerate method re-draws 47 % of other cells; A2 gets no lead on a shock triggered now | medium | certain if unchanged | superposition overlay; "schedule ahead" control for A2 |
| 6 | The prototype is untracked and uncommitted; loss or confusion about what is the demo | high | low | you decide when to commit (I will not) |
| 7 | Scope creep: A2, reviewer, long horizon, step-back in the remaining 6 working days | medium | high | MVP freeze on 12 Dec; postponement order above |
| 8 | Single in-memory session shared by browser tabs (reset in one reloads the other) | low | low | documented; 409 handling exists |
| 9 | Documentation drift (README test counts) and a team-size rule (finals allow 3 members; four names are on the revised abstract) affect who can be at the venue | low-medium | known | outside the code; flagged only |

### Unresolved questions, and what would resolve them

| question | what is needed |
|---|---|
| What are the venue laptop's Python version, package policy and Application Control rules? | a test run of `start_demo.bat` and `python -c "import ortools..."` there (or on the nearest equivalent) |
| Idle-machine timings | rerun `bench.py`-style timing with other programs closed (script available in the scratch folder) |
| Do you want A2 or A1_cd live, or only A0 vs A1? | your decision; it drives about 20 of the 30 extra hours |
| Does the demo need a reviewer (`ReviewedPolicy`) in the loop? | your decision; composition is tested but no UI exists |
| Policy-level behaviour of A2 with an injected shock | a run of A2 on a trace with an added scheduled shock (only signal level checked) |
| LONG_HORIZON_REPEATED (600 steps) in the browser | run it once; payload grows with steps (96 KiB at 200) |
| Is the existing prototype's look acceptable to you and the team? | your review of the running page |
| Exact timing of the first-ever solve with OR-Tools on a freshly started venue machine | observed once here (about 18 ms); the venue may differ |

## 11. Recommended implementation order

1. **Decide the base** (existing `prototype/` vs new) and the scope (A0-A1 only, or A1_cd, or A2). Nothing below starts before this.
2. **Make the venue risk concrete first:** on a second machine or user account, build a wheelhouse and install offline; run `start_demo.bat`. Fix packaging before features.
3. **Replace regeneration by superposition** for live shocks; add the test "all other cells unchanged". Extend the session to N=3 policies.
4. **Freeze the JSON schema** (section 7) and save fixture files from real runs, so frontend work does not wait for the engine.
5. **Add the offline fallback:** session export and an import view (reuse the replay page idea), so a dead server does not end the demo.
6. **Intelligence panel extensions:** A1_cd hold flag; wording review of every sentence against the research facts (no BOCPD, prices are outputs, A1 met the criterion in 2 of 7).
7. **Only if ahead of schedule:** A2 adapter and scheduled-ahead shocks; step-back via checkpoints.
8. **Full tests, end-to-end journey, soak test, rehearsal** on the 11th-14th; MVP freeze on the 12th.
