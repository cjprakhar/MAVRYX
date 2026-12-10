# MAVRYX: complete project inspection, execution and improvement audit

Inspection date: 10 December 2026. Repository: `D:\iitb project\MAVRYX`, branch `master`, HEAD `0e54504`.
This was an inspection. **No source code, configuration, test, result or git state was changed.** The only file
written in the repository is this report. Temporary outputs (logs, screenshots, test output, scratch runs) were
kept in the session scratchpad, outside the repository (section 23).

Labels used throughout:

- **VERIFIED (run)**: executed during this inspection and the output observed.
- **VERIFIED (code)**: confirmed by reading the code path, not executed.
- **RECORDED**: taken from a stored result or report and not re-executed here (no experiments were rerun).
- **NOT VERIFIED**: could not be checked, with the reason given.
- **ASSUMPTION**: my judgement, labelled as such.

---

## 1. Executive Summary

**What MAVRYX is.** MAVRYX is a Python simulation-research project with a local web demonstration. It repositions a
finite fleet (20 vehicles, framed as ambulances) across 8 zones (A–H). Demand is synthetic Poisson with
sudden shocks (SPIKE, COLLAPSE, RAMP). The proposed policy, **A1**, combines:

- a per-zone linear quantile forecast (NumPy);
- Adaptive Conformal Inference (ACI) calibration and a reliability monitor;
- marginal-value "bids";
- a rolling 6-step time-expanded **min-cost-flow coordinator** (OR-Tools or NetworkX).

The project also contains:

- baselines A0, A0_none, NominalPlanner and GreedyDemand;
- a clairvoyant Oracle used as a reference;
- a Poisson **CUSUM** change-detection variant (A1_cd);
- a synthetic early-warning variant (A2, Day 4);
- a recommendation-card and approve/override/reject reviewer layer (Day 4B);
- a replay renderer;
- a browser prototype for the finals that runs the unchanged research code in lock-step.

**Does it run? Yes, VERIFIED (run) on this machine.**

| Check | Result |
|---|---|
| Full pytest suite (`tests/`) | **453 passed, 5 skipped, 0 failed, 0 errors, 0 warnings**, 340.6 s. The 5 skips are the gated soak tests |
| `demo_selfcheck.bat` | **RESULT: PASS**, 10 of 10 checks, 14 s |
| `start_demo.bat` → live server on `http://127.0.0.1:8765/` | Started; OR-Tools 9.15.6755 with no fallback; health endpoint 200 |
| Headless-browser walkthrough of the page | 30 functional checks passed, with no JavaScript errors and no external network requests |
| Parity of live runs with stored evaluation cells | OR-Tools **42 of 42** equal; NetworkX **32 of 42**, the same as recorded on 8 Dec |
| Recorded mode (`demo_recorded.bat`) | Started, replayed to the stored values, stopped cleanly |
| `demo_stop.bat` | Clean shutdown of both servers |
| Research command-line tools (`main.py`, `review.demo`, `replay.run`) | All ran with output redirected outside the repository |

**The most important findings:**

1. **The demo is not in git (P0).** The whole `prototype/` folder, the six `.bat` launchers, seven prototype
   test files, the Day 4 evaluation outputs (`results/day4_eval/`, 634 files) and the final-numbers and
   errata documents are **untracked**. `README.md`, `.gitignore` and `results/day4_summary.md` have
   uncommitted changes. HEAD `0e54504` (6 Dec) contains none of the prototype. There is **no
   `prototype-v1` tag**; the only tag is `integration-v1`. One lost folder, or one `git clean`, would remove
   the demo and the Day 4 evidence.
2. **The live demo depends on OR-Tools.** OR-Tools loads today. The docs record that Windows Application
   Control has blocked it on this laptop at times. The automatic fallback to NetworkX is visible on the page
   and works (it is tested), but it changes single-run numbers: 32 of 42 parity cells are equal. In one cell
   the NetworkX Oracle gives 8 unmet on TUNING seed 0 against 13 on OR-Tools.
3. **The default demo run shows almost nothing.** On TUNING seed 0, A1's first repositioning move comes at
   step 134. The spike runs from step 80 to step 129. The run ends A0_none 13, A1 12. This is consistent with
   the stored finding that A1 rarely repositions, but the presenter needs to frame it honestly. Preset 1
   only shows "A0 9 vs A1 5" if A0 is ticked; the default policy pair is A0_none and A1, which ends 5 vs 5.
4. **Several research scripts overwrite stored results when run with their defaults** (`main.py`,
   `replay.run`, `review.experiment`, `run_day2.py`, `run_day3.py`, `run_day4.py estimators`). The README
   warns about this, but because the results are largely uncommitted, an accidental run could not be
   undone.
5. **The research findings are modest and are documented honestly.**
   - A1 had significantly fewer unmet requests than the return-home baseline A0 in 4 of 7 scenarios
     (COLLAPSE borderline).
   - Against A0_none and NominalPlanner it tied in 6 of 7 and lost in 1.
   - The preregistered A2 hypotheses H1 and H3 are inconclusive.
   - The stored documentation already says all of this. The main risk is overclaiming in the pitch, not the
     code.

**Readiness ASSUMPTION:** technically ready for a live demonstration on this laptop. The main pre-finals work
is repository hygiene (commit and tag), a demo-day check routine, and a presenter script. It is not new
features.

---

## 2. Project Purpose and Objectives

From `README.md:1-5` and `prototype/README.md`, checked against the code:

- **Problem:** Techfest Perceptron 2026, Theme 4, Problem 7: splitting a shared resource when demand keeps
  changing. Framing: repositioning a finite ambulance fleet during a flood or emergency. **All demand, travel
  times and warning signals are synthetic** (`README.md:5`). VERIFIED (code): no real-data loader exists.
- **Research question:** can uncertainty-aware positioning reduce unmet demand compared with simple
  baselines, when demand shocks arrive?
- **Methodological goals, as implemented:**
  - paired seeds, where every policy in a cell sees the same pre-generated demand trace;
  - frozen configurations;
  - a held-out evaluation-seed set (0–29) separate from the tuning seeds (1000–1029);
  - paired bootstrap intervals;
  - preregistered Day 4 hypotheses, committed in `0e54504` before the Day 4 evaluation ran;
  - explicit solver backends with no silent fallback in the research code.
- **Finals objective:** a local, offline browser demonstration. It replays and runs the research code
  live and shows the stored 30-seed results next to the live run.

---

## 3. Repository and Git Status

All commands were run in `D:\iitb project\MAVRYX` and observed, VERIFIED (run).

| Item | Value |
|---|---|
| `git rev-parse --show-toplevel` | `D:/iitb project/MAVRYX` (the correct repository) |
| Current branch | `master` |
| HEAD | `0e54504` "Day5: write Day-4 hypotheses H1-H4 before running the Day-4 evaluation" (6 Dec 2026 06:45 +0530) |
| Working tree | **Not clean**: 3 modified tracked files, 40 untracked paths (43 lines of `git status --short`) |
| Tags | `integration-v1` only (annotated, points to merge commit `35ba56b`) |
| `prototype-v1` tag | **Does not exist**, so `git show prototype-v1` was not run |
| Branches | `master`, `day4b-review-replay` (30cff47), `backup/day4b-before-merge` (eb47072), `backup/master-before-day4b-merge` (e61ded0) |
| Worktrees | `D:/iitb project/MAVRYX` [master]; `D:/iitb project/MAVRYX-day4b` [day4b-review-replay] |
| Remote | **none configured** (`git remote -v` is empty): git has no off-machine copy of anything, even the committed history |
| Tracked files | 165 |

**Last 15 commits** (`git log --oneline --decorate -15`): `0e54504` (HEAD) Day5 hypotheses → `010cb1f` unification report →
`e2e7987` unified README and integration tests → `35ba56b` (tag integration-v1) merge day4b-review-replay →
`30cff47` Day4B stage5 replay → `2ba3f8a` Day4 stage3 A2 policies and frozen A2 config → `4bcb5cb` ignore venvs →
`eb47072` Day4B stage4 → `d6cf29a` Day4B stage3 reviewer → `b6a695a` Day4B stage2 summary → `e61ded0` Day4 stage2
estimator → `982db34` Day4B stage1 cards → `ea3edc4` Day4 stage1 signals → `4061616` Day4 stage0 → `dc6ca3d` Day3.

**Modified tracked files** (`git diff --stat`: 100 insertions, 6 deletions):

| File | Change |
|---|---|
| `.gitignore` | +7 lines: ignores `prototype/logs/`, `run/`, `wheelhouse/`, `dist/` |
| `README.md` | +69/−6: prototype section, "[corrected 8 Dec 2026]" notes, final-numbers pointers |
| `results/day4_summary.md` | +30: the "Day 4 evaluation: completed" section with H1–H4 outcomes |

**Untracked, and important:**

- `prototype/`: all code, static page, schema, recorded demo library, fixtures, requirements;
- `start_demo.bat` and the five `demo_*.bat` files;
- `tests/test_prototype*.py` (7 files);
- `results/day4_eval/`: the Day 4 evaluation, 634 files;
- `results/final_tables.md`, `final_numbers.json`, `errata.md`, `claims_audit.md`, `consistency_report.md`,
  `oracle_reconciliation.md`, `bootstrap_sensitivity.*`;
- `results/prototype_*` reports and `results/prototype_screens/`;
- `results/scripts/`;
- `results/report/`: the technical report written in an earlier session;
- the architecture figure files.

**Ignored** (17 paths): caches; `.venv-ortools/` (337 MB); `prototype/dist/` (157 MB, 4 bundles);
`prototype/wheelhouse/` (49 MB); `prototype/logs/`.

**Differences from tagged versions.** `integration-v1` (35ba56b) → HEAD adds the unified README, the
integration tests, the unification report and the Day 4 hypotheses (`git diff --stat integration-v1 HEAD`: 4
files, +380/−35). Everything built after 6 Dec is outside git: the Day 4 evaluation outputs, the prototype
and the final-numbers work.

**Provenance consequence.** The offline bundle manifest records `git_head 0e54504…`, `git_tree_clean: false` and
28 changed or untracked files (`prototype/dist/MAVRYX_demo_20261208_194418.manifest.json`). The demo library
(`prototype/recorded/manifest.json`) also records "tree not clean". The bundle SHA-256 was re-checked and
equals the recorded `a7edb712…c12`, VERIFIED (run).

---

## 4. Complete Project Structure

Generated folders, venvs and caches are summarised, not listed.

```
MAVRYX/
├── environment/          simulator core (tracked)
│   ├── simulation.py        Simulator: event order, shared dispatch, no-recall, request states, history (382 lines)
│   ├── demand_generator.py  Poisson demand, SPIKE/COLLAPSE/RAMP shocks, SeedSequence streams, DemandTrace
│   ├── travel_matrix.py     8x8 integer travel times, validation
│   ├── policy.py            AllocationPolicy interface, StepObservation, RepositionOrder, VehicleStatus
│   └── pettingzoo_env.py    PettingZoo ParallelEnv wrapper (used by its test only)
├── forecasting/          beliefs about future demand
│   ├── quantile_forecaster.py  NumPy IRLS linear quantile regression (scikit-learn is blocked)
│   ├── calibration.py          ACI state per (zone, horizon), randomized PIT, ReliabilityMonitor
│   ├── calibrated_belief.py    A1Config, CalibratedQuantileBelief (combines forecaster+ACI+monitor+fallback)
│   ├── poisson_fallback.py     Poisson EWMA
│   ├── belief.py               OracleBelief, NominalBelief, CurrentRateOracleBelief
│   └── change_detection.py     PoissonCUSUM, ChangeDetectionBelief (A1_cd / Nominal_cd)
├── agents/               policies built on the coordinator
│   ├── planner_policy.py   PlannerPolicy base; Oracle, CurrentRateOracle, NominalPlanner, GreedyDemand
│   ├── a1.py               A1Policy (configuration-based ablations)
│   └── zone_agent.py       per-zone bid computation used inside A1's belief
├── optimization/
│   ├── bidding.py          marginal values V_u = P(D + pending > u), PMF helpers
│   └── coordinator.py      time-expanded min-cost flow, OR-Tools / NetworkX, greedy fallback, approx. prices
├── earlywarn/            Day 4: synthetic warnings, logistic estimator, A2, Nominal_warn, RiskHeuristic, eval/report
├── review/               Day 4B: recommendation cards, adapters, summaries, reviewers, CLI demo, experiment
├── replay/               Day 4B: trace recorder, PNG/HTML renderer, CLI
├── evaluation/           scenarios, A0 baseline, metrics, run_episode/run_paired, suite + policy registry, reports
├── visualization/        Matplotlib figures (main.py, run_day2.py)
├── prototype/            UNTRACKED: finals demo (server, engine, launcher, page, recorded library, tests support)
│   ├── engine.py server.py launch.py control.py registry.py recording.py library.py overlay.py explain.py
│   ├── results_panel.py selfcheck.py parity.py benchmark.py soak.py screens.py cdp.py make_*.py
│   ├── static/ (index.html, app.js, app.css, js/charts.js, js/map.js)   schema/   recorded/   fixtures/   bin/
│   ├── requirements-demo.txt  requirements-tests.txt  expected_hashes.json  README.md  RUNBOOK_demo.md
│   └── (ignored) logs/ run/ wheelhouse/ dist/
├── tests/                25 test files (18 research, 7 prototype UNTRACKED), helpers.py
├── results/              97 top-level entries: frozen configs, stored CSVs, reports, figures; day4_eval/ (UNTRACKED)
├── run_day2.py run_day3.py run_day4.py   experiment drivers (several overwrite results by default)
├── main.py calibrate.py headroom*.py stage_b.py diag_*.py make_*.py   Day 1–3 utilities
├── start_demo.bat demo_stop.bat demo_restart.bat demo_recorded.bat demo_selfcheck.bat demo_install_offline.bat  (UNTRACKED)
├── requirements.txt ENVIRONMENT.md README.md conftest.py .gitignore
└── (ignored) .venv-ortools/  .pytest_cache/  __pycache__/
```

| Folder | Purpose | In the evaluation flow? |
|---|---|---|
| `environment/` | simulator and demand | yes: every run |
| `forecasting/` | demand beliefs | yes: A1, A1_cd, Nominal*, Oracle |
| `agents/` | policies built on the coordinator | yes |
| `optimization/` | bids and min-cost flow | yes |
| `evaluation/` | scenarios, metrics, harness, registry | yes |
| `earlywarn/` | A2 and its comparators | Day 4 evaluation only; **not in the prototype** |
| `review/` | cards and reviewers | Day 4B experiment; the prototype uses `review.adapters` and `review.cards` read-only |
| `replay/` | static replay artefacts | stand-alone tool |
| `visualization/` | Matplotlib figures | `main.py`, `run_day2.py` only |
| `prototype/` | finals demo | stand-alone app over the research code |
| `results/` | evidence and frozen configs | read by the prototype and the reports |

---

## 5. System Architecture

```mermaid
flowchart LR
  subgraph Demand["Demand (environment/)"]
    SC["evaluation/scenarios.py<br/>7 scenarios + NO_SHOCK"] --> DG["demand_generator.py<br/>Poisson x shock multipliers<br/>SeedSequence stream 0"]
    DG --> TR["DemandTrace [T x 8]<br/>pre-generated, shared"]
  end
  TR --> SIM["simulation.py Simulator<br/>arrivals, expiry, shared dispatch,<br/>no-recall, history"]
  SIM -- "StepObservation (past only)" --> POL
  SIM -. "oracle_demand_trace()<br/>(Oracle only)" .-> ORB
  subgraph POL["Policies"]
    A0["A0 / A0_none<br/>evaluation/baseline.py"]
    subgraph PL["PlannerPolicy (agents/)"]
      BEL["Belief<br/>A1: quantile IRLS + ACI + reliability + Poisson EWMA<br/>A1_cd: + Poisson CUSUM hold<br/>Nominal: window Poisson<br/>A2: + warning mixture (earlywarn/)"]
      ORB["OracleBelief<br/>(true future counts)"]
      BID["bidding.py<br/>V_u = P(D+pending > u)"]
      CO["coordinator.py<br/>time-expanded min-cost flow H=6<br/>OR-Tools | NetworkX<br/>greedy fallback, approx. prices (output)"]
      BEL --> BID --> CO
      ORB --> BID
    end
  end
  WS["earlywarn/signals.py<br/>synthetic warnings"] -. "A2 only (WarningHarness)" .-> BEL
  POL -- "RepositionOrder (AVAILABLE vehicles)" --> SIM
  SIM --> MET["evaluation/metrics.py<br/>unmet incl. pending, trips, response"]
  MET --> EXP["experiments.py / suite.py<br/>paired seeds, ProcessPool"]
  EXP --> CSV["results/*.csv + reports<br/>day2/day3/day4 reports, bootstrap CIs"]
  CO -. "cards (review.adapters)" .-> REV["review/: cards, reviewers<br/>(Day 4B)"]
  REV -. "ReviewedPolicy wraps a policy" .-> POL
  subgraph PROTO["prototype/ (untracked)"]
    ENG["engine.py Session<br/>N policies + Oracle in lock-step<br/>one shared trace, what-if overlay"]
    SRV["server.py http.server<br/>127.0.0.1 only, JSON API"]
    UI["static/ page<br/>maps, charts, intelligence panel,<br/>stored-results panel"]
    REC["recorded/ demo library<br/>(no solver needed)"]
    ENG --> SRV --> UI
    REC --> SRV
  end
  SIM --> ENG
  POL --> ENG
  CSV -- "read-only (results_panel.py, presets)" --> SRV
```

**Key architectural facts.** All are VERIFIED (code); those marked "run" were also executed.

- **Shared dispatch and no-recall.** Dispatch is implemented once, in the simulator. Policies only issue
  `RepositionOrder`s for AVAILABLE vehicles. Orders for any other vehicle raise `InvalidOrderError`. Any
  difference between policies therefore comes from positioning alone.
- **Paired traces.** Each `(scenario, seed)` trace is generated once. Its fingerprint is asserted equal across
  policies (`evaluation/suite.py: run_cell`, `experiments.py: run_paired`). The prototype goes further: every
  simulator shares one pair of arrays, and this is asserted in `prototype/engine.py:340-361`. VERIFIED (run):
  the same seed gives an identical trace, and a different seed gives a different one.
- **"Multi-agent" is a decomposition, not distributed agents.** The `ZoneAgent` objects compute per-zone bids
  inside one process, and a central coordinator decides. The zone agents do not communicate. The README
  states this (`README.md:31`).
- **The clairvoyant path is explicit.** `Simulator.oracle_demand_trace()` is the only way future demand
  reaches a policy. It is used only by `OraclePolicy` and `CurrentRateOraclePolicy` through `bind_oracle`.
- **Prices are coordinator outputs.** `Plan.prices` is the value of the last value arc carrying flow. It is
  not a dual variable and does not feed back into planning (`optimization/coordinator.py:42-45, 252-267`).

---

## 6. Detailed Module-by-Module Explanation

"Connected" means reachable from an evaluation or demo entry point. All rows are VERIFIED (code). Importers
were traced with grep for every module.

| Module | What it does | Inputs → outputs | Used by | Connected? |
|---|---|---|---|---|
| `environment/demand_generator.py` | Poisson counts with multiplicative shocks (overlaps multiply); `SeedSequence(seed).spawn`, stream 0 = demand | `DemandConfig`, seed → `DemandTrace(counts[T,Z], rates[T,Z])` | simulator, scenarios, earlywarn, prototype | yes |
| `environment/simulation.py` | event order per step: arrivals → completions → expiry → dispatch → policy → record; `dispatch_feasible_only` (deadline-aware) default True; identity total = served + unmet + pending | `SimConfig`, trace, orders → `SimulationResult` (history, requests) | everything | yes |
| `environment/travel_matrix.py` | 8×8 integer travel steps from a grid layout; validation | – → matrix | simulator, coordinator, signals | yes |
| `environment/policy.py` | interface and observation types; largest-remainder apportionment | – | all policies | yes |
| `environment/pettingzoo_env.py` | ParallelEnv wrapper (action = desired units per zone) | – | `tests/test_pettingzoo.py` only | **implemented, not used** by any evaluation or demo |
| `evaluation/baseline.py` | A0: historical-share layout, `return_home` (A0) or `none` (A0_none) | obs → orders | registry | yes |
| `forecasting/quantile_forecaster.py` | pooled linear quantile regression (levels 0.1–0.9) by IRLS on pinball loss, ridge 1e-3 | history → quantiles per zone and horizon | `calibrated_belief` | yes (A1) |
| `forecasting/calibration.py` | ACI per (zone, horizon) with randomized PIT; reliability monitor | realised counts → alpha, reliability r | `zone_agent` | yes (A1) |
| `forecasting/poisson_fallback.py` | Poisson EWMA (cold start and blend) | counts → rate | `calibrated_belief` | yes |
| `forecasting/calibrated_belief.py` | A1's belief: forecast used = r × calibrated quantiles + (1 − r) × Poisson | obs → PMFs `[Z,H,K]` | A1 | yes |
| `forecasting/change_detection.py` | per-zone Poisson CUSUM (h = 8, ratio_up 3, hold 20, fast window 5; **surge only**, `detect_down` false in the frozen v3 config); on alarm the belief becomes a fast Poisson | counts → alarms, PMFs | A1_cd, Nominal_cd | yes |
| `forecasting/belief.py` | Oracle (point mass on true counts), Nominal (window Poisson), CurrentRateOracle (true current rate, no foresight) | – | planner policies | yes |
| `agents/planner_policy.py` | belief → bids → coordinator → orders; Oracle, CurrentRateOracle, NominalPlanner, GreedyDemand | obs → orders, stats | registry | yes |
| `agents/a1.py` | A1 = PlannerPolicy + CalibratedQuantileBelief (+ ChangeDetectionBelief for A1_cd); ablations are configurations | – | registry, review adapters | yes |
| `agents/zone_agent.py` | per-zone ACI and monitor state and bid | – | `calibrated_belief` | yes |
| `optimization/bidding.py` | marginal values `V_u = P(D + pending > u)`, non-increasing in u | PMFs → values `[Z,H+1,U]` | planners | yes |
| `optimization/coordinator.py` | time-expanded network (stay, move, service and idle arcs), `COST_SCALE` 10,000, OR-Tools `SimpleMinCostFlow` or `networkx.network_simplex`; greedy fallback on exception or when a solve exceeds `time_budget_s` = 0.5 s; approximate prices | obs, values → `Plan` (orders, prices, objective) | planners, prototype registry | yes |
| `earlywarn/signals.py`, `config.py` | synthetic rain, water level, flags and incidents; presets clean/moderate/poor; leads 0/2/5/10; only SPIKE shocks have precursors | seed, scenario → warnings | estimator, A2, evaluation | yes (Day 4) |
| `earlywarn/estimator.py` | per-zone logistic P(spike starts within k steps), k = 1..6, NumPy | training seeds → `results/day4_estimators.json` | A2 | yes (Day 4) |
| `earlywarn/belief.py`, `policies.py` | A2 = A1 + warning mixture belief; Nominal_warn; RiskHeuristic; `WarningHarness` passes warnings in | – | `run_day4.py`, `results/day4_eval/scripts/run_eval.py` | yes (Day 4); **A2 is not in `evaluation.suite.make_policy`**: `make_policy('A2')` raises `KeyError`, VERIFIED (run) |
| `earlywarn/evaluate.py`, `fa_sweep.py`, `report.py` | Day 4 runs, false-alarm sweep, tables | – | Day 4 scripts | yes (Day 4) |
| `review/cards.py`, `adapters.py`, `summary.py` | per-step recommendation card (zone state, forecast, moves with reason, hand-set confidence) and template text | policy internals → card | reviewer, replay, **prototype (read-only)** | yes |
| `review/reviewer.py` | `ReviewedPolicy`: approve/reject/modify/delay; validation; JSON-lines log; CLI reviewer | card → executed orders | `review.demo`, `review.experiment`, tests | yes (Day 4B) |
| `review/experiment.py` | scripted reviewers (approve-all, thresholds 0.4/0.55/0.7, delay 1) | – → `results/day4b_review_*` | stand-alone | yes |
| `replay/trace.py`, `render.py`, `run.py` | records a multi-policy run; PNG frames, overview, self-contained HTML | – → files | stand-alone | yes |
| `evaluation/metrics.py` | metrics, `paired_bootstrap_ci`, `adaptation_time`, `gap_closed` | result → dict | everything | yes |
| `evaluation/experiments.py`, `suite.py`, `policies_registry.py` | `run_episode`, `run_paired`, parallel `run_suite`; name → factory registry (frozen configs read from `results/*.json`) | – | drivers, prototype | yes |
| `evaluation/day2_report.py`, `day3_report.py`, `detection_stats.py` | success criterion C1·C2, paired tables, detection statistics | CSVs → tables | drivers, `results/scripts` | yes |
| `visualization/` | Matplotlib figures | – | `main.py`, `run_day2.py` | yes (offline only) |
| `prototype/engine.py` | `Session`: 2–5 policies plus the Oracle in lock-step on one trace; per-step frames; internals for A1/A1_cd; presets chosen by a stated rule from stored CSVs | – → state JSON (schema v2) | server | yes |
| `prototype/server.py` | `http.server` on 127.0.0.1; `/api/health, options, state, library, results, export` (GET) and `step, reset, shock, seek, import, library/load, shutdown` (POST); Host check; JSON-only POST; token-protected shutdown; one lock | HTTP → JSON | launcher | yes |
| `prototype/launch.py`, `control.py` | package check, port selection, live/recorded mode, run file, browser open; stop | – | `.bat` files | yes |
| `prototype/overlay.py` | what-if shock by Poisson superposition, independent per-cell stream | – | engine | yes |
| `prototype/recording.py`, `library.py` | recorded sessions (schema v2), SHA-256 checked library | – | server | yes |
| `prototype/results_panel.py` | stored-results tables read from CSVs at load time (no typed numbers) | CSVs → JSON | server | yes |
| `prototype/selfcheck.py`, `parity.py`, `benchmark.py`, `soak.py`, `screens.py`, `make_*.py` | operational tooling | – | `.bat` files, maintenance | yes (tooling) |

**Duplicates, dead code, hard-coded values and coupling** (VERIFIED (code) unless stated):

- **Unused in any flow:** `environment/pettingzoo_env.py` is exercised only by its test.
- **Stale comment:** `environment/simulation.py:144` still says "TODO(Day 2): clairvoyant planner benchmark
  consumes this". The benchmark exists, so the TODO is out of date.
- **Two default policy sets** in the prototype: `prototype/registry.py:57` has
  `DEFAULT_POLICIES = ("A0", "A1")` with `Session(scenario="SHOCK_PLUS_DRIFT")`, while the page opens on
  `UI_DEFAULT` (`prototype/engine.py:648`): TUNING, seed 0, A0_none and A1. Not a bug, but easy to misread.
- **Hard-coded values:**
  - `REPOSITION_AFTER_ONSET = (1, 17, 18)` (`prototype/engine.py:606`), found by a live run and not in any
    stored CSV;
  - policy parameters in `evaluation/policies_registry.py`: NominalPlanner window 20 and move cost 0.25,
    Oracle move cost 0.1; documented as chosen on tuning seeds;
  - `time_budget_s = 0.5` (`optimization/coordinator.py:71`).
- **Hidden dependency on an environment variable:** `CoordinatorConfig.backend` reads `MAVRYX_BACKEND` at
  construction (`coordinator.py:72`). The prototype works around this by setting the variable under a lock and
  then asserting the backend (`prototype/registry.py:build_policy`).
- **Coupling:** `replay/trace.py` imports `review.experiment`. The prototype imports `review.adapters._forecast`,
  a private name. `evaluation/policies_registry.py` reads frozen JSON files by path relative to the package.
- **Formatting defect:** `prototype/engine.py:358`. A line continuation was lost, leaving a very long line with
  embedded spaces. It is harmless.

---

## 7. End-to-End Execution Flow

**Research evaluation** (e.g. `run_day2.py eval`): VERIFIED (code). The full suites were not rerun, as
instructed.

1. `evaluation.scenarios.all_scenarios()` builds the 7 scenarios (TUNING plus six held-out families).
   Horizon is 200 (LONG_HORIZON_REPEATED: 600), fleet 20, `max_wait` 4, service 3.
2. `suite.run_suite` creates one cell per (scenario, seed) and runs the cells on a `ProcessPoolExecutor`
   (6 workers).
3. In each cell, `make_trace` generates the demand trace once. For each policy name, `make_policy(name)` →
   `run_episode` → `Simulator.run(policy)`.
4. In each step: arrivals → completions → expiry → shared dispatch → `policy.reposition(obs)` →
   `end_step(orders)`. A planner policy updates its belief, builds bids `V[z,k,u]`, solves the min-cost flow
   over H = 6 and executes only the first step's moves. It then replans at the next step (rolling horizon).
5. `compute_metrics` adds the planner stats (backend, version, solves, fallbacks, coverage) and adaptation
   columns, giving one CSV row per run.
6. `day2_report` / `day3_report` compute paired bootstrap CIs and win/tie/loss. The `results/scripts/`
   generators write `final_tables.md` and `final_numbers.json`.

**Demo** (`start_demo.bat`): VERIFIED (run).

1. `prototype\bin\find_python.bat` finds an interpreter, in this order: `.venv-ortools` → `.venv-demo` →
   `py -3.12` → `python`.
2. `python -m prototype.launch` checks numpy, pandas, networkx and ortools. It picks port 8765 (or the next
   free one) and starts `server.make_server` in live mode, or in recorded mode if the engine cannot load.
3. It writes `prototype/run/demo.json` (pid, port, token), waits for `/api/health` and opens the browser.
4. The page loads `/api/options`, `/api/state` and `/api/results`. Each tick POSTs `/api/step`
   (`{run_id, n}`, n ≤ 25). `Session.step()` advances every `PolicyRun` and the Oracle reference by one
   simulator step, then checks that all are on the same step.
5. `demo_stop.bat` → `prototype.control stop` → POST `/api/shutdown` with the token, then the process is
   ended after 10 s if needed.

---

## 8. Technology Stack and Dependencies

| Item | Requirement | This machine | Status |
|---|---|---|---|
| OS | Windows 10/11, 64-bit (batch launchers; wheels are `win_amd64`) | Windows 11, build 26300 (it was 26200 on 8 Dec) | OK, VERIFIED (run) |
| Python | 3.12 (64-bit) | 3.12.10 in `.venv-ortools`; global `python` also 3.12.10 | OK |
| numpy | 2.5.2 | 2.5.2 | OK |
| pandas | 3.0.6 | 3.0.6 | OK |
| networkx | 3.6.1 | 3.6.1 | OK |
| ortools | 9.15.6755 (with absl-py 2.5.1, protobuf 6.33.6, immutabledict) | 9.15.6755; `min_cost_flow` imports | OK today. **Intermittently blocked** by Windows Application Control (RECORDED in `ENVIRONMENT.md`) |
| matplotlib | 3.11.2 | 3.11.2 | OK (figures, replay) |
| pytest | 9.2.0 | 9.2.0 | OK |
| gymnasium / pettingzoo | 1.4.0 / 1.27.0 | installed | used only by the wrapper test |
| scikit-learn, scipy | not used; sklearn's DLL is blocked by Application Control | not in the venv | the forecaster is pure NumPy instead (a documented deviation) |
| Browser | Edge or Chrome, for the page and for the 22 UI tests | Edge, `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` | OK |
| External services, database, Docker | none | none | n/a: everything is local and offline |
| Environment variables | optional: `MAVRYX_BACKEND`, `MAVRYX_LOG`, `MAVRYX_RUN_DIR`, `MAVRYX_NOPAUSE`, `MAVRYX_BLOCK_ORTOOLS`, `MAVRYX_BLOCK_IMPORTS`, `MAVRYX_SOAK`, `MAVRYX_BROWSER` | none set | no `.env` or `.env.example`, and none needed |

Manifests: `requirements.txt` (research, pinned), `prototype/requirements-demo.txt` (10 pins for the demo),
`prototype/requirements-tests.txt` (6 pins). No `pyproject.toml` or lockfile. The offline wheelhouse
(`prototype/wheelhouse/`, 16 wheels, ignored by git) installs the demo with `pip --no-index`. Nothing was
installed or upgraded during this inspection.

---

## 9. Current Features and Their Implementation Status

| Feature | Status | Evidence |
|---|---|---|
| 8-zone simulator, shared deadline-aware dispatch, no-recall, request identity | **Working** | VERIFIED (run): identity holds for all 6 policies in the smoke run; `tests/test_simulation.py`, `test_dispatch_feasible.py` |
| Poisson demand with SPIKE / COLLAPSE / RAMP, seeded pre-generated traces | **Working** | VERIFIED (run): TUNING zone E rate 0.5 → 3.0 at the spike (×6.00); same seed gives an identical trace |
| 7 evaluation scenarios + NO_SHOCK + exploratory families | **Working** | VERIFIED (code and run) |
| A0, A0_none, GreedyDemand, NominalPlanner, Oracle, CurrentRateOracle | **Working** | VERIFIED (run) for A0, A0_none, NominalPlanner and Oracle |
| A1 (quantile + ACI + reliability + bids + min-cost flow) | **Working** | VERIFIED (run): TUNING seed 0 unmet 12, equal to stored |
| A1 ablations (noACI, horizon1, noReliability, noQuantiles) | **Working** | RECORDED; registered in `policies_registry.py` |
| A1_cd / Nominal_cd (Poisson CUSUM, surge only) | **Working**; collapse branch disabled by config | VERIFIED (run) for A1_cd; RECORDED detection statistics |
| BOCPD | **Not implemented** | README:130; no code |
| Two solver backends, explicit, no silent fallback in research code | **Working** | VERIFIED (run): A1 on NetworkX gives the same unmet 12 on TUNING seed 0; parity 42/42 and 32/42 |
| Greedy solver fallback (exception or > 0.5 s solve) | Implemented; **0 fallbacks observed** | VERIFIED (run): `fallbacks=0` for every planner in the smoke run |
| Synthetic early warnings, logistic estimator, A2, Nominal_warn, RiskHeuristic | **Working in the Day 4 harness** | RECORDED (6300 runs per backend); `tests/test_a2.py`. **Not selectable by name** (`make_policy('A2')` raises `KeyError`) and **not in the prototype** |
| Recommendation cards and template summaries | **Working** | VERIFIED (run): `review.demo` printed cards |
| Approve / reject / modify / delay reviewer, JSON-lines log | **Working** (CLI approves or rejects whole cards; per-move override via the API only) | VERIFIED (run): CLI; tests |
| A2 inside the review layer | **Partial**: the card lists moves only (no A2 adapter) | README:62-69 |
| Simulated reviewer experiment | **Working** (exploratory) | RECORDED: `results/day4b_review_table.csv` |
| Static replay (PNG, HTML) | **Working** | VERIFIED (run): `replay.run`, 6 s, 4 files written to the scratchpad |
| Browser prototype: live lock-step run, maps, charts, intelligence panel, stored-results panel, presets, what-if shock, export/import, demo library, presenter mode, keyboard shortcuts | **Working** | VERIFIED (run): section 11 |
| Recorded-only mode | **Working** | VERIFIED (run) |
| NetworkX fallback banner in the demo | **Working** (per tests) | `tests/test_prototype_phase5.py::test_forced_networkx_fallback` passed; not exercised manually here |
| Offline bundle and offline install | **Built 8 Dec**; hash verified | RECORDED: fresh-install test 8 Dec. **NOT VERIFIED** today on another laptop |
| A2 / early warning in the demo | **Not included** (by design) | `README.md:464` |
| Fairness objectives, real (NYC taxi) data, web reviewer dashboard | **Not built** | `README.md:130-131, 466-467` |
| Stress-test / worst-case report promised in the proposal | **NOT VERIFIED / not found** | earlier report (`results/report/README.md`) |

---

## 10. Actual Project Startup and Execution Results

Working directory `D:\iitb project\MAVRYX` unless stated. Python is `.venv-ortools\Scripts\python.exe` (3.12.10).
`PYTHONDONTWRITEBYTECODE=1` was set so that no `__pycache__` was written. Logs and run files were redirected to
the session scratchpad (`C:\Users\ASUS\AppData\Local\Temp\claude\s\067792303553\scratchpad\`), which is outside
the repository and temporary.

| # | Command | Result | Exit | Output / notes |
|---|---|---|---|---|
| 1 | `git rev-parse`, `status`, `log`, `branch --all`, `tag --list`, `worktree list` | OK | 0 | section 3 |
| 2 | `python -m pip list`; `import ortools … min_cost_flow` | OK | 0 | versions in section 8; the OR-Tools native library loads |
| 3 | `python -m pytest -p no:cacheprovider -q -rA --durations=15 tests` | **453 passed, 5 skipped** | 0 | 340.6 s (section 14) |
| 4 | Scratchpad smoke script `smoke_sim.py` (imports project code, writes nothing) | OK | 0 | 10 s; section 12 |
| 5 | `demo_selfcheck.bat --out <scratchpad>\selfcheck.md` (with `MAVRYX_NOPAUSE=1`) | **PASS** | 0 | 10/10 checks, 14 s; 9/9 parity cells; step latency median 25 ms, p95 59 ms, max 89 ms (5 policies + Oracle) |
| 6 | `start_demo.bat --no-browser` (with `MAVRYX_LOG`, `MAVRYX_RUN_DIR` → scratchpad) | **Started** | 0 after stop | "MAVRYX demo is running: http://127.0.0.1:8765/ · Mode: live engine · Solver: ortools 9.15.6755 (no fallback)" |
| 7 | `curl` probes of the API | OK | – | `/api/health` 200 `{"app":"mavryx","mode":"live","backend":"ortools","fallback":false}`; `/api/options` 200 (11.7 kB); `/api/state` 200; `/api/library` 200; `/api/results` 200 (14 kB, 0.20 s); `/` 200 |
| 8 | Negative API probes | correct refusals | – | POST without the JSON content type → 400; foreign `Host` header → 403; seed −1 → 400 with message; shutdown without token → 403; `/api/step` without the current `run_id` → 409 "this run was reset in another window" |
| 9 | Headless-Edge walkthrough `ui_inspect.py` (project's `prototype/cdp.py`) | 30 functional checks pass | 0 (2nd part) | section 11. My first run stopped at the library step **because of a bug in my script** (it expected `kind == 'recording'`; the server correctly returns `recorded`). The remaining checks were rerun and passed |
| 10 | `demo_stop.bat` | Stopped cleanly | 0 | "Stopping the demo on port 8765 (process 18660)... Stopped cleanly."; health then unreachable |
| 11 | `demo_recorded.bat --no-browser --port 8766` | Started (recorded mode) | 0 | "Mode: RECORDED SESSIONS ONLY … Solver: none"; replay to step 200 ends A0_none 13, A1 12; `/api/reset` correctly refused (400 "the live engine is not running") |
| 12 | `demo_stop.bat` (8766) | Stopped cleanly | 0 | |
| 13 | `python main.py --output-dir <scratchpad>\main_out` | OK | 0 | A0 demo, 4 output files in the scratchpad (the **default** would write into `results/`) |
| 14 | `python -m review.demo --policy NominalPlanner --scenario TUNING --seed 1000 --first 130 --last 135` with "a" piped in | OK | 0 | "Moves proposed 20, rejected 0. Unmet incl. pending 12, solver ortools 9.15.6755" |
| 15 | `python -m replay.run --prefix <absolute scratchpad path>\replay_test` | OK | 0 | 6 s; A0_none 16, NominalPlanner 12, A1_cd 16, Oracle 6 unmet (TUNING seed 1000, OR-Tools) |
| 16 | `python -m prototype.parity --out <scratchpad>` (OR-Tools) | **42 of 42 equal** | 0 | 44 s |
| 17 | `python -m prototype.parity --backend networkx --out <scratchpad>` | **32 of 42 equal** | 1 (expected: unequal cells) | 65 s; the 10 differing cells are 4 NominalPlanner, 5 Oracle and 1 A1_cd; the same count as recorded 8 Dec |

Ports used: 8765 (live) and 8766 (recorded). Both servers were stopped, and no MAVRYX server is left running.
**Manual steps:** none for the demo. `.bat` files pause at the end unless `MAVRYX_NOPAUSE=1` is set. A double-click
opens the browser automatically; I used `--no-browser` and drove a headless Edge instead.

**Failure classification.** No application failure was observed. The only failure in this session was in my
own inspection script (row 9).

---

## 11. Application Screens and UI Inspection

Method: the live server from row 6 was driven by a headless Edge through the project's own CDP helper
(`prototype/cdp.py`) at 1920×1080. Clicks are real mouse events. I viewed the screenshots myself. They are
temporary, in `C:\Users\ASUS\AppData\Local\Temp\claude\s\067792303553\scratchpad\ui\`. The stored screenshots in
`results/prototype_screens/` were **not** regenerated, because `prototype/screens.py` would overwrite them.

| Area | Observation | Status |
|---|---|---|
| Initial screen | Header: TUNING · seed "0 (evaluation (0-29))" · "ortools 9.15.6755" · step "–" · "0 of 200 done". Policies A0_none (left) and A1 (right); all zones show the start layout (3,2,3,2,4,2,2,2); "Ready. Press Start, or Step to process step 0." | VERIFIED (run) |
| Start / Pause / Resume / Step | Start ran 8 steps in 2.5 s at the 300 ms tick; Pause stopped it (no progress in the next 1 s); Step advanced exactly one step; Resume continued | VERIFIED (run) |
| To next shock / To next A1 move / To end | "To next shock" stopped with step 80 (the spike onset) not yet processed; header "79". "To next A1 move" stopped after step 134. "To end" finished at step 200 | VERIFIED (run) |
| Final values | A0_none 13, A1 12 unmet (incl. pending), equal to the stored parity cells | VERIFIED (run) |
| Reset (R key) | Back to step 0; rerunning to the end gave identical values (deterministic) | VERIFIED (run) |
| Seed validation | "abc" refused: "Seed must be a whole number from 0 to 2147483647." | VERIFIED (run) |
| Presets | 5 presets, computed from `results/day2_metrics_rerun_ortools.csv` by stated rules (`engine.py:609-644`): main SHOCK_PLUS_DRIFT seed 8 (A0 9 / A1 5); moving seed 18 (31/23); tuning TUNING seed 11 (24/21); larger LARGER_SPIKE seed 7 (24/24); larger_worst LARGER_SPIKE seed 0 (36/51). Live preset "main" ended A0_none 5, A1 5, equal to recorded | VERIFIED (run) |
| Five policies | Ticking all five gave a 5-policy lock-step run; comparison table rendered (13 rows) | VERIFIED (run) |
| What-if shock | Zone B ×5 for 20 steps: applied, 10 extra requests drawn, red "WHAT-IF SHOCK, not an evaluated scenario" banner; ×50 refused: "Multiplier must be above 1 and at most 15." | VERIFIED (run) |
| Intelligence panel (A1) | "Why this move": "Zone E: forecast 6.236 (interval 0–16) when the vehicles arrive, marginal value 0.548; 1 vehicle proposed from F (travel 3 steps). Value given up at F: 0.09." Coordinator-decisions table and "approximate prices: coordinator output, not an input to planning". Running calibration: 94.7% of 1072 one-step forecasts covered against an 80% target | VERIFIED (run): text from live state (a test checks that every number in the "why" text is in the state) |
| Stored-results panel | Loaded from `/api/results`; the TUNING row shows A1 17.70 and "+2.90 [+1.60, +4.27]" against A0, matching `results/final_tables.md` | VERIFIED (run) |
| Demo library | 5 sessions (tuning_default, larger_spike, shock_plus_drift, five_policies, whatif_shock); loading one shows the "RECORDED SESSION" banner | VERIFIED (run) |
| Presenter mode (`?present=1`) | Larger type; Export and debug controls hidden | VERIFIED (run) |
| Offline operation | No request left 127.0.0.1 during the walkthrough; no JavaScript console errors | VERIFIED (run) |
| Data source | The front end contains no hard-coded result numbers (grep of `static/`); all values come from the API, i.e. live simulation state or stored CSVs | VERIFIED (code) |
| Error state | Server returns 500 with "Press Reset" on a step failure; page shows an alert | VERIFIED (by passing tests `test_a_failed_step_marks_the_session_and_blocks_further_steps` and the UI tests), not triggered manually |
| Responsiveness | 1920×1080: maps fill the first screen; the intelligence panel and stored results are below the fold and need scrolling. 1366×768 was not inspected in this session (RECORDED in Step 4–5 screenshots) | partial |

**Observations relevant to the demonstration** (VERIFIED (run)):

1. **The default run shows almost no difference between the policies.** On TUNING seed 0, A1's first
   repositioning comes at step 134, after the zone-E spike (steps 80–129). The run ends 13 vs 12. This matches
   the stored finding that A1 rarely repositions: 0.3–4.3 repositioning trips per run across the scenarios
   (`results/day3_7scen_table.csv`). The presenter must not imply that A1 "moves ahead of the spike" here.
2. **Preset 1 shows the README's "A0 9, A1 5" only if A0 is ticked.** The default pair is A0_none/A1, which
   ends 5 vs 5. `prototype/README.md` demo step 3 quotes the A0 numbers.
3. **The server holds one shared session.** Reloading the page, including switching to `?present=1`, shows
   whatever session the server last had; in my run that was the recorded library session. A second tab is
   detected (409 → the page reloads state). This is by design, but the presenter should press **Reset** before
   presenting.
4. On the step that the CLI review card showed, a proposed move had destination value 0.022 against 0.049 given
   up at the source. The card says these are "value at the arrival step only, not the planner's full
   multi-step objective". This is correct, but a judge could find it confusing.

---

## 12. Simulator Functionality Verification

Scratchpad script `smoke_sim.py`, VERIFIED (run), 10 s. It imports the project modules and writes nothing.

| Requirement | Result |
|---|---|
| Scenario can be initialised | 7 scenarios; TUNING: horizon 200, fleet 20, `max_wait` 4, service 3, SPIKE E ×6 steps 80–129 and RAMP C 1→3 steps 100–159 |
| Demand can be generated | trace (200, 8), 716 requests for seed 0; same seed identical; seed 1 differs; zone E rate 0.500 → 3.000 at the spike |
| A step executes; a policy decides; resources are allocated | manual `begin_step → reposition → end_step` with A1 for 120 steps in 0.59 s; every order was for an AVAILABLE vehicle (asserted); initial allocation [3,2,3,2,4,2,2,2] |
| Multi-step simulation and metrics | full 200-step episodes for 6 policies (below) |
| Identity total = served + unmet + pending | holds for all 6 |
| Reset / replay reproducibility | A1 rerun gives identical unmet |
| Backend switch | A1 on NetworkX: unmet 12 (same as OR-Tools on this cell) |
| A2 construction by name | `make_policy('A2')` → `KeyError "unknown policy 'A2'"` (A2 is built through `earlywarn.policies` only); the A2 frozen config loads |

TUNING, seed 0, OR-Tools, unmet including pending (live, this session):

| Policy | Unmet | Served | Repositioning trips | Solver fallbacks | Episode time |
|---|---|---|---|---|---|
| A0 | 12 | 704 | 89 | – | <0.1 s |
| A0_none | 13 | 703 | 0 | – | <0.1 s |
| NominalPlanner | 11 | 705 | 28 | 0 | 0.3 s |
| A1 | 12 | 704 | 2 | 0 | 1.2 s |
| A1_cd | 12 | 704 | 2 | 0 | 1.9 s |
| Oracle | 13 | 703 | 95 | 0 | 0.3 s |

All six values equal the stored parity cells (`results/prototype_final_state.md`, from
`results/day3_combined_7scen.csv`). On this single seed, the Oracle has *more* unmet requests than A1. That is
consistent with the documented caveat that the Oracle is a clairvoyant heuristic planner, not a per-seed lower
bound.

---

## 13. Research Methodology and Policy Implementation Review

**No experiment was rerun.** Numbers are RECORDED from `results/final_tables.md` / `final_numbers.json`,
which are generated from the stored CSVs. Each number is given with its backend and seed set.

### 13.1 Implementation matches the described method (VERIFIED (code))

| Claim in the docs | Code |
|---|---|
| A0 = largest-remainder historical layout; A0 returns idle units home, A0_none never repositions | `evaluation/baseline.py`, registry lines 8-9 |
| A1 = NumPy IRLS linear quantile regression (not gradient boosting), ACI per (zone, horizon), reliability blend with Poisson EWMA, marginal-value bids, H = 6 min-cost flow | `forecasting/*`, `agents/a1.py`, `optimization/*`; frozen in `results/a1_frozen_config.json` |
| A1_cd is a *configuration* of A1 plus a CUSUM belief, not a separate algorithm | `agents/a1.py:31-34`, `policies_registry.py:_cd_cfg` |
| CUSUM is surge-only in the frozen config | `a1_frozen_config_v3.json` `detect_down` (read through `_cd_cfg`) |
| Prices are outputs, not inputs | `coordinator.py:252-267`; never read by bids |
| Oracle = same planner with point-mass belief on true future counts, move cost 0.1 | `forecasting/belief.py:44-70`, registry line 16 |
| A2 = A1 plus a warning mixture belief; warnings only through `WarningHarness` | `earlywarn/belief.py`, `earlywarn/policies.py:94` |
| Paired seeds: one trace per cell, fingerprint asserted | `suite.py: run_cell`, `experiments.py: run_paired` |
| Backend recorded per episode; unavailable backend raises | `planner_policy.py:59-60`, `coordinator.py:204-208` |

### 13.2 Findings by evidential status

**Verified findings** (stored, paired 95% bootstrap, 30 evaluation seeds 0–29, OR-Tools 9.15.6755 unless stated):

- **A1 vs A0 (return-home):** significantly fewer unmet requests in **4 of 7** scenarios: TUNING +2.90
  [+1.60, +4.27], COLLAPSE +1.53 [+0.03, +3.00] (borderline; lower bound 0.03–0.07 across bootstrap seeds),
  GRADUAL_DRIFT +4.23 [+2.10, +6.57], SHOCK_PLUS_DRIFT +4.10 [+2.43, +5.70]. Ties in the other 3.
- **A1 vs A0_none:** 0 wins, 6 ties, 1 loss (LARGER_SPIKE −1.07 [−2.23, −0.03], borderline).
- **A1 vs NominalPlanner:** 0 wins, 6 ties, 1 loss (COLLAPSE −1.20 [−2.20, −0.17]).
- **Preregistered success criterion** (Day 2: C1 interval excludes 0 *and* C2 faster adaptation): met in
  **2 of 7** (TUNING, SHOCK_PLUS_DRIFT).
- **Reading:** most of A1's gain over A0 comes from *not sending idle units home*. A0_none and the nominal
  planner tie with A1.
- **CUSUM detection works:**
  - spikes 100% detected, mean delay 1.6–7.4 steps;
  - false alarms 0.17–0.40 per 100 steps;
  - on no-shock demand, 0.40 per 100 steps.
  - It gives **no unmet-demand gain**: A1_cd vs A1 ties in all 7 scenarios (an interval computed in Step 6,
    not stored in a file); Nominal_cd is *worse* than NominalPlanner on TUNING (−1.20 [−2.00, −0.47]).
- **ACI calibration:** coverage of A1's 80% intervals is about 0.80 (Day 4, both backends: 0.802–0.804). This
  is forecast calibration, not an allocation outcome.
- **Day 4 preregistered** (`results/day4_hypotheses.md` committed in `0e54504` before the evaluation; primary
  NetworkX, sensitivity OR-Tools, 6300 runs per backend):
  - **H2 supported:** false alarms cost about +32 repositioning trips per NO_SHOCK run, and +1.35 to +1.69
    unmet requests in the shock scenarios.
  - **H4 supported:** lead-0 runs are identical, which serves as a leak check.

**Inconclusive:**

- **H1** (A2 vs A1, pooled, moderate warnings, lead 5): +0.42 [−0.54, +1.39] on NetworkX; −0.11 [−1.07, +0.84]
  on OR-Tools.
- **H3** (A2 vs Nominal_warn): +0.28 [−0.58, +1.14] / −0.13 [−1.01, +0.69].
- Clean-preset A2 WINs against A1 at leads 2/5/10 are **descriptive**: they were not preregistered and not
  corrected for multiple comparisons.
- Day 4B simulated reviewers are **exploratory**. Approve-all is identical to no review; threshold reviewers
  changed LARGER_SPIKE unmet by about −1 per run with intervals that touch zero.

**Unsupported, or must not be claimed:**

- That "A1 wins" or "outperforms" in general.
- That A1 moves units ahead of spikes. VERIFIED (run): in the default demo run the first A1 move is after the
  spike.
- That calibration helps when the model is wrong. The misspecified-demand experiment is exploratory and post
  hoc, and gives ties.
- That BOCPD, fairness constraints or NYC replay exist.
- That the prices are duals or planning inputs.
- That the horizon-1 ablation tests look-ahead. A1_horizon1 is run-for-run identical to A0_none (210/210),
  so it is not evidence about multi-step planning (errata E3).

**Unverified:**

- The A2 tuning value 19.533 (recorded) against 19.467 (re-run); the cause is unknown (`README.md:119-121`).
- Which solver produced the original Day 2 run: inferred to be OR-Tools from solve times, and confirmed by
  an identical OR-Tools re-run.

### 13.3 Other methodology points

- **Oracle reference.** It is clairvoyant and heuristic: H = 6 and a move penalty. It is **not a lower bound**,
  and it is sensitive to the solver backend's tie-breaking. VERIFIED (run): NetworkX parity differs from
  OR-Tools in 5 of 7 Oracle cells, by up to 6 unmet in a single run (TUNING seed 0: 8 vs 13; GRADUAL_DRIFT
  seed 11: 22 vs 28). Comparable TUNING value: 12.50 (OR-Tools, seeds 0–29). Other values belong to other
  seed sets or backends (`results/oracle_reconciliation.md`).
- **Backends.** A0, A0_none and RiskHeuristic are identical on both backends. A1 and A1_cd differ in 2/150 Day 4
  runs. NominalPlanner, the Oracle, A2 and Nominal_warn differ more often (RECORDED). Every preregistered
  verdict is the same on both backends.
- **Robustness** (fleet 14/20/26, travel ×0.7/×1.3, `max_wait` 3/4/6): ranking stable. A1 beats A0_none
  significantly only at travel ×1.3 (RECORDED, `results/day3_summary.md`).
- **Reproducibility.** Traces are seeded through `SeedSequence`. Day 2 re-run on OR-Tools was identical in all
  2,100 cells (RECORDED). Parity 42/42 was reproduced today, VERIFIED (run). One residual risk is that the
  0.5 s wall-clock solve budget makes the greedy fallback machine-speed-dependent in principle. No fallback
  has been observed: 0 in every recorded evaluation, and 0 in this session.
- **Multiple comparisons.** No correction is applied. The project labels uncorrected wins as descriptive.

### 13.4 Documentation vs code or evidence mismatches

All are documentation-only; none affects a result.

| Document | Statement | Reality |
|---|---|---|
| `prototype/selfcheck.py:284`, `demo_selfcheck.bat:2` | "about 1-2 minutes" | 14 s today; `README.md:441` and `prototype/README.md:29` say 15–20 s |
| `results/a1_frozen_config_v3.json:49` (frozen) | "perfect detection recovers ~10% of the Oracle gap" | 8.5% at the Oracle's move cost; 10% is the best of four move costs (errata E1). The frozen file must stay as it is; the errata cover it |
| `results/day4_summary.md` stage 0 | "All Day-4 runs request backend=networkx" | true for tuning; the evaluation ran on both backends (the same file's new section says so) |
| `results/architecture_figure_notes.md` | A2 evaluation incomplete | completed 6 Dec (`results/day4_eval/`) |
| `results/perceptron_submission_verification.md` | Day 4 "still running"; horizon claim | superseded by errata E2, E3 |
| `results/day2_summary.md` §3 | solve times labelled "(networkx)" | the run appears to be OR-Tools (`README.md:352`) |
| Offline bundle README | older wording | known; the bundle predates the final docs |
| `environment/simulation.py:144` | "TODO(Day 2)" | the benchmark exists |

---

## 14. Existing Test Results

Official commands (`README.md:445-447`): research tests `python -m pytest tests --ignore-glob="*test_prototype*"`;
prototype tests `python -m pytest tests/test_prototype*.py` (they need headless Edge or Chrome); soak tests gated by
`MAVRYX_SOAK=1`. I ran the **whole** `tests/` folder once and split the counts by file. VERIFIED (run):

| Suite | Discovered | Passed | Failed | Skipped | Errors | Warnings |
|---|---|---|---|---|---|---|
| Research (18 files) | 250 | **250** | 0 | 0 | 0 | 0 |
| Prototype (7 files) | 208 | **203** | 0 | 5 (soak, gated) | 0 | 0 |
| **Total** (one run, 340.6 s) | 458 | 453 | 0 | 5 | 0 | 0 |

These equal the counts recorded on 8 Dec (`results/prototype_final_state.md`: 250 passed; 203 passed, 5 skipped).
The soak tests were not run (about 5–10 min, gated). Log lines such as "ERROR … request failed: POST /api/step
… RuntimeError: solver failed" come from **intentional fault-injection tests**, which passed.

Passed per file: a2 12 · change_detection 7 · coordinator 23 · count_models 23 · day2_eval 6 · dispatch_feasible 6 ·
earlywarn_estimator 7 · earlywarn_signals 12 · environment 36 · forecasting 15 · integration_day4_day4b 17 · metrics 9 ·
pettingzoo 4 · replay 4 · review_cards 12 · review_reviewer 29 · review_summary 8 · simulation 20 · prototype 36 ·
prototype_engine 83 · prototype_phase3 25 · prototype_phase4 18 · prototype_phase5 19 · prototype_ui 22.

Slowest: `test_every_number_in_the_why_text_is_in_the_state` 26.3 s; `test_determinism_through_the_ui` 17.2 s;
parity fixture setup 16.9 s; `test_selfcheck_passes` 12.9 s.

**Coverage map** (ASSUMPTION: from test names and imports; no coverage tool was run):

| Area | Coverage |
|---|---|
| Simulator, dispatch, demand, metrics, coordinator (both backends, cost cross-check), forecasting, CUSUM, prototype engine/server/UI/launcher | **Good**: many targeted tests, including parity against stored cells and UI determinism |
| A2 / early warning | Moderate (19 tests; Day 4 harness integration) |
| Review / replay | Moderate (53 / 4) |
| `earlywarn/report.py`, `fa_sweep.py`, `evaluation/day3_report.py` | Thin: only through integration or phase tests |
| `visualization/`, `run_day*.py`, `headroom*.py`, `calibrate.py`, `main.py`, `results/scripts/*` | **None**: scripts, verified only by their stored outputs |

**Side effect of the test run:** the server tests appended to `prototype/logs/server.log` (git-ignored; 06:27 today).
There was no other file change.

---

## 15. Bugs, Errors and Technical Risks

No functional bug was found in the executed paths. The items below are risks and defects found by inspection.

| # | Severity | Issue | Evidence | Impact |
|---|---|---|---|---|
| R1 | **High** | Demo, launchers, prototype tests, Day 4 outputs and final-number documents are untracked; key doc edits are uncommitted; no release tag | `git status` (section 3) | Loss or accidental `git clean` would delete the demo and the Day 4 evidence; provenance of the bundle and library says "tree not clean" |
| R2 | **High (operational)** | OR-Tools may be blocked by Windows Application Control on the day | `ENVIRONMENT.md`; `README.md:406` | The demo switches to NetworkX (visible banner): single-run numbers differ from stored ones (32/42 parity); recorded mode is the backup |
| R3 | Medium | Default-overwrite scripts: `main.py:47` (`--output-dir` default `results/`), `replay/run.py:31` (`day4b_replay`), `review/experiment.py:151` (`day4b_review`), `run_day2.py`, `run_day3.py`, `run_day4.py estimators` | `README.md:93-95` | An accidental run during preparation overwrites stored evidence, and that evidence is uncommitted |
| R4 | Medium (presentation) | The default demo run shows almost no difference, and A1 moves after the spike; preset quotes need A0 ticked | section 11 | Risk of an over- or under-stated live narrative |
| R5 | Low–Medium | Wall-clock solve budget 0.5 s (`coordinator.py:71, 240`) switches to the greedy rule on a slow machine | code | Non-determinism on a much slower laptop; never observed (0 fallbacks); the fallback count is in the A1 internals (`engine.py:245`) but not in the header |
| R6 | Low | `except Exception` in `Coordinator.plan` (`coordinator.py:242`) turns programming errors into counted fallbacks | code | A latent bug would show as "fallback:<Type>" rather than a crash; acceptable for a demo, but hides errors |
| R7 | Low | Single shared server session; page reload keeps the previous session | section 11 | The presenter could start from a stale or recorded state; mitigated by Reset |
| R8 | Low | Inconsistent self-check duration text; stale TODO; one malformed long line | section 13.4, `engine.py:358` | Cosmetic |
| R9 | Low | `conftest.py` switches the *test suite* to NetworkX when OR-Tools is blocked (prints a notice) | `conftest.py` | Tests can pass on a different backend from the demo; documented |
| R10 | Low | Test runs append to `prototype/logs/server.log` | section 14 | Grows an ignored log |
| R11 | Info | A2 is not selectable by name and not in the prototype; no A2 review adapter; `WarningHarness.unnecessary_moves` is wrong if a reviewer changes moves | `README.md:62-69, 123` | Known limitation; out of demo scope |
| R12 | Info | Three superseded bundles (~105 MB) in `prototype/dist/` | `dist/LATEST.txt` | Could be confused with the valid bundle; `LATEST.txt` names the right one |

---

## 16. Security and Configuration Review

VERIFIED (code and run):

- **Network exposure.** Bound to `127.0.0.1` only (`server.py:341`). Requests whose `Host` is not
  `127.0.0.1:<port>` or `localhost:<port>` get 403, which guards against DNS rebinding (tested: 403).
  POST requires `Content-Type: application/json` (tested: 400). That blocks simple cross-site form posts,
  because a cross-origin JSON POST needs a CORS preflight that the server does not grant.
- **Shutdown.** It requires a per-run random token (`secrets.token_hex(16)`, `launch.py:204`) stored in the run
  file (tested: 403 without it). The token is not printed in this report.
- **Input validation.** Seed range, multiplier range (1, 15], duration, zones, batch size ≤ 25, and import size
  limits (`MAX_IMPORT` 60 MB). Imported recordings are schema-validated. All of these refused bad input in tests
  and in my probes.
- **Static files.** Served only from `prototype/static/`. The page makes no external requests (VERIFIED (run)),
  and the self-check confirms "no external references".
- **Secrets.** No `.env`, API keys, passwords or tokens in the repository: grep for key, password, secret,
  bearer and aws found nothing outside documentation. No credentials are needed.
- **Configuration integrity.** The 5 frozen configs and 10 stored result files match the expected SHA-256 and
  git HEAD (self-check, 10 Dec). The hash for `results/day4_eval/*` is checked against `expected_hashes.json`
  only, because those files are untracked ("n/a (no git)").
- **Supply chain.** The offline wheelhouse is pinned; the bundle manifest records the SHA-256 of every file.
  The wheel signatures themselves were NOT VERIFIED.

---

## 17. Performance and Reliability Observations

| Measurement | Value | Source |
|---|---|---|
| One `/api/step` (5 policies + Oracle, step + state JSON) | median 25 ms, p95 59 ms, max 89 ms | self-check, VERIFIED (run) |
| Same, recorded 8 Dec benchmark | median 47.3, p95 71.0, max 173.4 ms (OR-Tools) | RECORDED `results/final_tables.md` §6 |
| Refit steps (forecaster retrain), 5 policies + Oracle | max 212 ms (OR-Tools) | RECORDED |
| Page tick floors | 200 ms (2 policies), 300 ms (3–5), 350 ms (NetworkX) | `prototype/README.md` |
| Full 200-step episode | A1 1.2 s, A1_cd 1.9 s, NominalPlanner/Oracle 0.3 s | VERIFIED (run) |
| 42-cell parity | 44 s (OR-Tools), 65 s (NetworkX) | VERIFIED (run) |
| Self-check | 14 s | VERIFIED (run) |
| Full test suite | 340.6 s | VERIFIED (run) |
| Soak | 15/15 case runs; 5 soak tests passed (557 s and 694 s) | RECORDED 8 Dec |

Reliability: no solver fallback, no server 5xx (server log reviewed), clean stops, deterministic resets. The
latency margin is large: the worst observed step, 89 ms, is under a third of the 300 ms tick floor.

---

## 18. Verified Features versus NOT VERIFIED Features

| VERIFIED (run) in this session | NOT VERIFIED (and why) |
|---|---|
| Test suite 453/5/0; self-check PASS | Soak tests (gated; 5–10 min; recorded PASS on 8 Dec) |
| Live demo start, API, UI walkthrough (30 checks), stop | 1366×768 layout (not rendered today; recorded screenshots exist) |
| Recorded mode start, replay, stop | `demo_install_offline.bat` and the bundle on a **different** laptop (recorded 8 Dec on this laptop only) |
| Parity 42/42 (OR-Tools), 32/42 (NetworkX) | Behaviour when OR-Tools is actually blocked (only the forced-block test path, which passed) |
| Simulator init, demand, stepping, allocation, metrics, identity, reset determinism | The Day 2/3/4 30-seed results (not rerun, as instructed; RECORDED) |
| `main.py`, `review.demo`, `replay.run` CLIs | `run_day2/3/4.py`, `review.experiment`, `calibrate.py` (would overwrite results or are expensive) |
| A2 frozen config loads; `make_policy('A2')` raises | A2 episodes (Day 4 harness not rerun; covered by `tests/test_a2.py`) |
| Bundle SHA-256 equals the recorded value | Contents of the bundle ZIP were not extracted |
| Security probes (Host, Content-Type, token, seed) | Behaviour on a judge's network or with antivirus or other enterprise policy |

---

## 19. P0–P3 Improvement Recommendations

Effort estimates are ASSUMPTIONS for one developer who knows the code.

### P0: critical before the finals

**P0-1. Commit and tag the finals state (after review).**

- *Problem:* the prototype, launchers, prototype tests, `results/day4_eval/`, `final_tables.md`,
  `final_numbers.json`, `errata.md` and the other final documents are untracked. `README.md`, `.gitignore`
  and `results/day4_summary.md` are modified but uncommitted.
- *Evidence:* section 3; bundle manifest `git_tree_clean: false`.
- *Why it matters:* single-copy risk; judges or reviewers cannot reproduce the demo from git; provenance.
- *Solution:* on a new branch, commit in logical groups:
  1. prototype code and tests plus the `.bat` files;
  2. Day 4 evaluation outputs;
  3. the final-numbers, errata and audit documents, plus the README, `.gitignore` and `day4_summary` edits.

  Keep `wheelhouse/`, `dist/` and `logs/` ignored. Decide on `results/prototype_screens/` (7.9 MB) and
  `results/report/`. Tag, for example `finals-v1`. There is no git remote, so also add a private remote and
  push, or at least copy the whole repository (including `.git`) to a second disk or USB stick.
- *Benefit:* recoverability and citable provenance.
- *Complexity:* Low. *Effort:* 1–2 h including review.
- *Risks:* committing large files by mistake (check `git status` against `.gitignore`); do not commit the
  `.venv`.
- *Before finals:* **yes**.

**P0-2. Demo-day check routine and a fallback plan.**

- *Problem:* OR-Tools can be blocked by Application Control. Any machine change can break the live engine.
- *Evidence:* `ENVIRONMENT.md`; section 8 (Windows build changed from 26200 to 26300 since 8 Dec, still PASS).
- *Solution:* no code. On the morning, and again just before the slot:
  1. `demo_selfcheck.bat` must end with `RESULT: PASS`, with "Solver backend: ortools (no fallback)".
  2. Run `start_demo.bat --present` and press Reset.
  3. Keep `demo_recorded.bat` ready.
  4. Bring the verified bundle `MAVRYX_demo_20261208_194418.zip` (SHA-256 `a7edb712…c12`) and a Python 3.12
     installer on USB.

  Rehearse the fallback once with `MAVRYX_BLOCK_ORTOOLS=1` so the presenter has seen the banner.
- *Complexity:* Low. *Effort:* 30 min plus rehearsal.
- *Before finals:* **yes**.

**P0-3. Freeze the code until after the finals.**

- *Problem:* any change to research code, frozen configs or the prototype invalidates the parity, the demo
  library hashes, the expected hashes and the 8 Dec bundle.
- *Solution:* only make documentation and presenter-script changes. If code must change, rerun all of the
  following before the finals, and rebuild the bundle and re-test it on a second machine:
  - the full test suite;
  - `prototype.parity` (42/42);
  - `selfcheck`;
  - `make_library` (only if the recordings change);
  - `selfcheck --write-expected` (only after an intended change).
- *Complexity:* Low (discipline). *Before finals:* **yes**.

### P1: important

**P1-1. Presenter script aligned with what the live demo actually shows.**

- *Problem:*
  - In the default run, A1's first move is after the spike, and the runs end 13 vs 12.
  - Preset 1's "A0 9 vs A1 5" needs A0 ticked; the default A0_none/A1 pair ends 5 vs 5.
  - A single run can go either way (preset 5: A1 did worse, 36 vs 51).
- *Evidence:* section 11; `prototype/README.md` demo steps 2–7.
- *Solution:* update `prototype/RUNBOOK_demo.md` and the presenter notes:
  - "tick A0 before preset 1";
  - "press Reset first";
  - quote only the stored 30-seed table for claims: 4/7 vs A0 with COLLAPSE borderline; 6/7 ties and 1
    loss vs A0_none and vs NominalPlanner; criterion 2/7;
  - use preset 2 (seed 18) for the "A1 repositions" moment.

  Optionally, a one-line code change would make presets also set the policy pair; the next item explains why
  not to.
- *Complexity:* Low. *Effort:* 1 h. *Before finals:* **yes** (document only).

**P1-2. Protect stored evidence from default-overwrite scripts.**

- *Problem:* see R3.
- *Solution:* the minimum is P0-1, since git then protects the evidence. Optionally make the defaults refuse
  to overwrite an existing file unless `--force` is given:
  - `main.py:47`;
  - `replay/run.py:31`;
  - `review/experiment.py:151`;
  - `run_day2.py`, `run_day3.py`, `run_day4.py`.
- *Complexity:* Low–Medium. *Effort:* 1–2 h plus tests.
- *Risks:* this touches research scripts, so it is better left until after the finals.
- *Before finals:* only the commit; the code change can wait.

**P1-3. One "document status" index.**

- *Problem:* superseded statements remain in historical documents (section 13.4).
- *Solution:* add a short `results/DOCUMENT_STATUS.md` that lists which documents are current and which are
  historical, pointing to `errata.md` and `final_tables.md`. Do not edit the frozen or historical files.
- *Complexity:* Low. *Effort:* 30 min. *Before finals:* yes (it helps reviewers).

**P1-4. Re-verify the offline bundle on a second Windows laptop.**

- *Evidence:* recorded only on the development laptop (8 Dec).
- *Solution:*
  1. Extract the bundle on another machine.
  2. Run `demo_install_offline.bat`.
  3. Run `demo_selfcheck.bat`.
  4. Run `start_demo.bat`.
- *Complexity:* Low. *Effort:* 30–60 min. *Before finals:* yes.

### P2: useful

| # | Item | Files | Complexity / effort | Before finals? |
|---|---|---|---|---|
| P2-1 | Show the per-run solver fallback count in the page header (it already exists in the A1 internals) | `prototype/engine.py:245`, `static/app.js` | Low / 1 h | optional, then rerun the tests |
| P2-2 | Make the self-check duration text consistent (14–20 s) | `prototype/selfcheck.py:284`, `demo_selfcheck.bat:2` | Low / 10 min | optional (text only; neither file is in the self-check's hashed static-page set) |
| P2-3 | Clarify the review-card value wording ("arrival-step value only; the planner optimises 6 steps") in the prototype tooltip | `review/summary.py` or `prototype/explain.py` | Low | after finals (`review/` is research code) |
| P2-4 | Remove the stale TODO and fix the malformed line | `environment/simulation.py:144`, `prototype/engine.py:358` | Low | after finals |
| P2-5 | Archive the superseded bundles out of `prototype/dist/` (needs owner approval; they are ignored files) | `prototype/dist/` | Low | optional |
| P2-6 | Let the test suite's server log go to a temp file | `tests/test_prototype*.py` via `MAVRYX_LOG` | Low | after finals |
| P2-7 | Document that `pytest tests` needs Edge or Chrome for 22 UI tests | `README.md:75` | Low | optional |

### P3: future research (not before the finals)

- A2 in the prototype and in `make_policy`, and an A2 review adapter (`earlywarn/`, `review/adapters.py`).
- An ablation that actually tests multi-step look-ahead: H = 6 vs H = 2 or 3 with A1 still repositioning.
- Multiple-comparison correction for descriptive tables.
- BOCPD, as a comparison with CUSUM.
- A nonlinear quantile model, once scikit-learn can load or via a NumPy GBM.
- Fairness constraints (max-min).
- Calibration to real data (e.g. NYC taxi).
- A human-subject reviewer study.
- Replacing the wall-clock solve budget with an iteration or deterministic limit.
- Narrowing `except Exception` in `Coordinator.plan`.

---

## 20. Recommended Development Roadmap

Essential items are marked **[E]**, optional ones [O]. Nothing here has been started.

| Phase | Goal | Work | Files likely affected |
|---|---|---|---|
| 1. Critical fixes and execution reliability | Nothing can be lost; the demo starts on the day | **[E]** P0-1 commit and tag (after review); **[E]** P0-3 code freeze; **[E]** P0-2 check routine and fallback rehearsal | git only; no source changes |
| 2. Core simulator and policy validation | Confirm the frozen state still reproduces | **[E]** after the commit: full test suite, `prototype.parity` (42/42), `selfcheck`; [O] soak (`MAVRYX_SOAK=1`) | none (read-only runs; outputs to `prototype/logs/`, ignored) |
| 3. UI and demonstration improvements | A clear, honest five-minute demo | **[E]** P1-1 presenter script; [O] P2-1 fallback count in the header; [O] presets also set the policy pair | `prototype/RUNBOOK_demo.md`, `prototype/README.md`; optionally `prototype/static/app.js`, `prototype/engine.py` (then rerun tests, parity and screens) |
| 4. Testing and reproducibility | Evidence survives preparation | **[E]** P1-4 second-laptop bundle check; [O] P1-2 overwrite guards (after the finals); [O] P2-6 test log location | `prototype/dist/` (rebuild only if code changed), `main.py`, `replay/run.py`, `review/experiment.py`, `run_day*.py` |
| 5. Final presentation preparation | Consistent claims | **[E]** quote only from `results/final_tables.md`, with backend, seeds and scenario count beside each number; **[E]** P1-3 document-status index; [O] screenshots retaken only if the UI changed (`python -m prototype.screens --set 5` overwrites `results/prototype_screens/`) | `results/DOCUMENT_STATUS.md` (new), slides (outside the repository) |

---

## 21. Exact Startup Instructions

From `D:\iitb project\MAVRYX` on this laptop (Python is found automatically in `.venv-ortools`):

```bat
rem 1. check the machine (about 15 s; must end with RESULT: PASS and "ortools (no fallback)")
demo_selfcheck.bat

rem 2. start the live demo; opens http://127.0.0.1:8765/ (or the next free port) in the browser
start_demo.bat
rem    presenter mode:          start_demo.bat --present
rem    other port:              start_demo.bat --port 8766
rem    force NetworkX:          start_demo.bat --backend networkx
rem    fail instead of falling back to recorded mode:  start_demo.bat --live-only

rem 3. backup: recorded sessions only (no solver, no numpy)
demo_recorded.bat
```

PowerShell equivalent without the `.bat` files:
`& ".\.venv-ortools\Scripts\python.exe" -m prototype` (same options).

On another Windows laptop with Python 3.12 64-bit, from the extracted bundle: `demo_install_offline.bat`, then
`demo_selfcheck.bat`, then `start_demo.bat`.

Tests: `.\.venv-ortools\Scripts\python.exe -m pytest tests --ignore-glob="*test_prototype*"` (research) and
`.\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype*.py` (prototype; needs Edge or Chrome).

---

## 22. Exact Shutdown Instructions

```bat
demo_stop.bat          rem clean shutdown through the token-protected /api/shutdown; ends the process after 10 s if needed
demo_restart.bat       rem stop, then start again (arguments passed to start_demo.bat)
```

Alternatives: Ctrl+C in the launcher window, or close that window. Verified today: `demo_stop.bat` printed
"Stopped cleanly." for both the live (8765) and the recorded (8766) server, and `/api/health` was then unreachable.

**Services still running after this inspection: none.** Both demo servers were stopped. One orphaned headless
Edge process tree, left by my own crashed inspection script, was identified by its temporary profile
`mavryx-ui-…` and ended; its temporary profile folder in `%TEMP%` was removed. Your own Edge windows were not
touched.

---

## 23. Final Git Status and Files Changed

- `git status --short` at the start of the session: 43 lines (3 modified, 40 untracked).
- After all execution, before this report was written: **identical, 43 lines**, checked with `diff`.
- **The only repository file created:** `results/COMPLETE_PROJECT_INSPECTION_REPORT.md` (this report). It appears
  as a new untracked path, `?? results/COMPLETE_PROJECT_INSPECTION_REPORT.md`.
- **Changes caused by execution:** `prototype/logs/server.log` (git-ignored) had lines appended by the
  prototype test suite. Nothing was discarded or reverted.
- **No commits, tags, branch changes, resets, cleans, installs or dependency changes were made.** No
  stored result, frozen configuration or screenshot was regenerated.

Temporary inspection outputs, outside the repository, in
`C:\Users\ASUS\AppData\Local\Temp\claude\s\067792303553\scratchpad\`. They can be deleted at any time:

- `pytest_full.txt`;
- `smoke_sim.py` and `smoke_out.txt`;
- `selfcheck.md`;
- `ui_inspect.py`, `ui_inspect_tail.py` and `ui\` (7 screenshots and the JSON results);
- `parity_ortools.md/.json` and `parity_networkx.md/.json`;
- `main_out\`;
- the `replay_test*` files;
- the server logs, the launcher console output and the `run\` folder;
- the `git status` snapshots.

---

## 24. Final Readiness Assessment for the IIT Bombay Perceptron Finals

| Dimension | Assessment | Basis |
|---|---|---|
| Does it start and run? | **Ready** on this laptop | self-check PASS, live and recorded modes started and stopped, 453 tests passed |
| Live demo reliability | **Ready, with an operational risk** (OR-Tools blocking) | NetworkX fallback and recorded mode both work; the check routine is needed (P0-2) |
| Trustworthiness of shown numbers | **Good** | stored-results panel is read from files; live runs reproduce stored cells 42/42 (OR-Tools); front end has no typed numbers |
| Research claims | **Modest but honestly documented** | 4/7 vs A0 (COLLAPSE borderline), 6/7 ties vs A0_none and vs the nominal planner, 2/7 criterion; A2 H1/H3 inconclusive; errata exist |
| Repository and provenance | **Not ready** | demo and Day 4 evidence untracked; no release tag (P0-1) |
| Portability to another laptop | **Likely, but NOT VERIFIED today** | bundle verified on 8 Dec on the development machine only (P1-4) |
| Presentation | **Needs a short presenter script** | default run shows little; preset quotes need A0 ticked (P1-1) |

**Overall (ASSUMPTION):** MAVRYX is a working, well-tested, carefully documented research prototype. The
highest-value work before 15 December is not new functionality. It is to:

1. commit and tag the current state;
2. freeze the code;
3. rehearse the check-and-fallback routine;
4. align the presenter script with what a single live run actually shows, and with the stored 30-seed evidence.

**Avoid before the finals:**

- changing the simulator, policies, coordinator, frozen configs or stored results;
- regenerating the demo library, expected hashes or screenshots without a reason;
- adding A2 or other new features to the prototype;
- rerunning Day 2–4 experiments;
- upgrading packages in `.venv-ortools`.
