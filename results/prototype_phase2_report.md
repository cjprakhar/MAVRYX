# MAVRYX prototype, Phase 2: simulation engine audit and hardening

Written for: the team lead approving Step 3 (Perceptron 2026 finals prototype).
Date: 6 December 2026. Nothing was committed. No research code, frozen file, existing test or existing
result was changed (see "Changes outside the prototype" at the end).

Scope as approved: live A0, A0_none, NominalPlanner, A1 and A1_cd on one shared trace, in lock-step; OR-Tools
by default with a visible NetworkX fallback; standard-library HTTP server; browser-side Start/Pause timer.
A2 and the reviewer layer are not built. A1_cd is a separate variant; nothing here implies A2 and CUSUM run
together. BOCPD is not implemented. Approximate unit prices are coordinator outputs, labelled as such.

## 1. Audit of the existing prototype (before changes)

| file | what it did | keep | changed, and why |
|---|---|---|---|
| `prototype/engine.py` | `PolicyRun` (one policy on one `Simulator`), `Session` (baseline + A1 in lock-step), explanation read-out, shock injection, recorded-result lookup, presets, evidence table | stepping logic, trip and series bookkeeping, recorded-result lookup, presets, evidence | see findings E1-E10 |
| `prototype/server.py` | `ThreadingHTTPServer`, one in-memory session behind one lock, JSON API, loopback and Host-header checks | all of the HTTP handling, the lock, the error mapping | S1-S4 |
| `prototype/__main__.py` | command line, opens the browser | yes | M1 |
| `prototype/static/*` | page, styles, inline-SVG charts | yes | a 20-line `adapt()` maps the new state onto the names the page used; badge shows fallback / recorded / what-if (Step 3 will redo the page) |
| `prototype/README.md` | operator notes | yes | file list, API, backend rule, what-if wording |
| `start_demo.bat` | launcher, prefers `.venv-ortools` | yes | unchanged |
| `tests/test_prototype.py` | 36 tests | yes | mechanical move to the new API (`Session(..., policies=...)`, `session.run("A1")`, `state["policies"]`) |

Findings (each one fixed unless marked kept):

| # | finding | kind | fix |
|---|---|---|---|
| E1 | `Session` was hard-wired to two runs (`baseline`, `a1`) | scope | N-policy `Session(scenario, seed, policies, backend)`, 1-5 policies from a registry |
| E2 | **Live shock regenerated the whole trace from the seed**; Phase 1 measured that this re-draws about 47 % of the other zones' future counts | desync of "same world" | replaced by the superposition overlay (section 4); the old code path is gone |
| E3 | **Silent fallback:** `resolve_backend("auto")` picked NetworkX when OR-Tools was missing and only the version string showed it | silent fallback | `registry.select_backend` returns `requested`, `active`, `fallback`, `reason`; `--backend ortools` now fails instead of switching; every state carries the flag; console warning at start |
| E4 | `build_policy` changed `os.environ` without a lock | thread safety | done once per policy under a lock, then the coordinator's backend is checked (mismatch = error) |
| E5 | **Desynchronisation on error:** a step advanced the baseline, then A1; if A1 raised, the baseline was one step ahead and the session's step counter (read from A1) hid it | desync | after each tick all simulators must share one step; any exception marks the session `failed`, further steps and shocks raise `SessionError` (HTTP 409 "press Reset"), the state shows `failed` |
| E6 | Explanation was computed only on the last step of a batch | completeness | internals are read every step (needed for saved sessions); cost measured in section 7 |
| E7 | The explanation code assumed plain A1 (`belief.forecaster`, `belief.cfg.quantiles`); it would fail on A1_cd | bug for new scope | reads the wrapped A1 belief (`belief.base`) for A1_cd; adds CUSUM state |
| E8 | Reliability was read from `agent.last_reliability` directly; for A1_cd zones on detector hold this scores a forecast that is not in use | wrong value for A1_cd | uses `adapter.reliability()` (null on hold, with the reason) |
| E9 | Stored-result CSVs were re-read with pandas on every `/api/state` | performance | read once and cached (files are read-only) |
| E10 | `compute_metrics` (DataFrame build) on every snapshot took about half of each tick | performance | the same definitions read from the simulator's request list; a test pins every shown metric equal to `compute_metrics` at steps 1, 7, 60, 120, 200 for all five policies |
| E11 | `shock_onsets()` mixed injected shocks into an `or` expression | clarity | rewritten: scenario abrupt shocks, ramps only if there are none |
| S1 | `/api/shock` coerced `"6"` to 6 and `2.5` to 2 steps | input handling | strict types; rejected with 400 |
| S2 | no export, import or replay | scope | `/api/export`, `/api/import`, `/api/seek` |
| S3 | a broken session returned 500 on every later step | robustness | 409 with "press Reset"; Reset always works |
| S4 | thread safety | checked, kept | one lock around every API call: requests are served one at a time, so two steps can never interleave; a rejected reset leaves the running session in place (tested) |
| M1 | the console printed the *requested* backend | visibility | prints the active one and a WARNING on fallback |

Hard-coded numbers that remain (none is a model output shown as one): `BID_UNITS = 8` (bid curves are sent for
the first 8 units, display limit); `MAX_SEED`; shock multiplier at most 15; `MAX_BATCH = 25` steps per request;
request body limits; last 60 moves in `move_log`; `REPOSITION_AFTER_ONSET = (1, 17, 18)` (seeds found by an
earlier full live run; the tests re-check these three, not the other 27). Definitions to state when presenting:
the page's "service rate" is served ÷ (served + unmet), labelled so, whereas the research metric divides by all
requests; "utilisation" is over elapsed steps (equal to the research value at the end of a run; tested).

Values not taken from a model output: none found. Every number in the state is a simulator count, a policy or
coordinator attribute, or arithmetic on them stated in the schema.

## 2. Final file list (all new or changed files)

| path | status | role |
|---|---|---|
| `prototype/engine.py` | changed | N-policy lock-step `Session`, per-step frames, internals read-out, export |
| `prototype/registry.py` | new | five policies: name, label, factory (`evaluation.suite.make_policy`), config files and their hashes; backend rule |
| `prototype/overlay.py` | new | what-if shock by superposition |
| `prototype/recording.py` | new | schema validator, `RecordedSession` replay; standard library only |
| `prototype/schema/mavryx_state.schema.json` | new | state contract, schema_version 2 |
| `prototype/fixtures/state_live_a0_a1_a1cd_step100.json` | new | real live state, TUNING seed 0, step 100, A0 + A1 + A1_cd (74 KiB) |
| `prototype/fixtures/recording_tuning_seed0_whatif.json` | new | real saved session, TUNING seed 0, A0 + A1_cd, 40 steps, what-if at step 20 (512 KiB) |
| `prototype/make_fixtures.py` | new | rebuilds both fixtures from real runs |
| `prototype/benchmark.py` | new | latency measurement (section 7); writes nothing |
| `prototype/server.py`, `__main__.py`, `static/app.js`, `README.md` | changed | see audit |
| `tests/test_prototype.py` | changed | moved to the new API, same 36 tests |
| `tests/test_prototype_engine.py` | new | 83 tests (section 6) |
| `results/prototype_phase2_report.md` | new | this report |

## 3. State contract

One schema for the API and for saved sessions: `prototype/schema/mavryx_state.schema.json`
(`schema_version` 2; JSON Schema 2020-12 subset, validated by `prototype.recording.validate`, no extra package).

| block | content |
|---|---|
| `schema_version`, `kind` (`live` / `recorded`), `banner` | the banner states "LIVE SIMULATION" or "RECORDED SESSION ... no policy code is running" |
| `session` | `id`, `run_id`, `complete` |
| `meta` | scenario, `evaluated_scenario` (false after a what-if), seed, seed set, horizon, fleet, wait limit, service time, zones, travel matrix, shocks (with `injected`), `modified` |
| `backend` | `requested`, `active`, `fallback`, `reason`, `solver_version` |
| `t`, `done`, `failed` | steps processed; failure text if a step raised |
| `trace` | `shared: true`, `sha256` (whole counts array), `prefix_sha256` (processed steps), `what_if`, `what_if_label`, `overlays` (what was added, per zone, and the random stream) |
| `demand`, `true_rate` | per step and zone, processed steps only |
| `policies[]` | `id`, `label`, `kind`, `config_source`, `config_sha256`, `initial`; per zone idle / travelling / serving / pending / cumulative unmet and served; `vehicles` (id, status, zone or destination, free step); `in_transit` (vehicle, kind, from, to, depart, arrive); `moves`; `series` (per step: unmet, served, cumulative unmet, pending, unit states, moves); `move_log`; `metrics` (requests = served + unmet + pending, unmet incl. pending, units moved, trips, rates) |
| `policies[].internals` | A1 / A1_cd only, else `null` with `internals_reason`. Kind, step, cold-start flag, quantile levels, refits, coverage target, 80 % interval level, move penalty, horizon, solver status / time / objective / fallbacks; per zone: arrivals, pending, units, reliability and flag, coverage, calibration error, price, `change_hold`; per horizon: forecast mean and 80 % interval, raw quantiles (null in cold start), ACI alpha, bids; `coordinator_moves` (with bid-based benefit); `prices` + `price_note` ("a coordinator OUTPUT, never a planning input"); `cusum` (A1_cd: threshold, ratio, hold length; per zone statistics, run lengths, baseline rate, hold, onset estimate; detections) or null with `cusum_reason`; `unavailable` (field to reason) |
| `recorded` | stored OR-Tools unmet-including-pending per policy for this scenario and seed; null for custom or what-if runs |

A saved session (`kind: recording`) holds the header blocks, the whole trace (counts and rates, overlays
included), the policy headers and one `policy_frame` per policy per step (frame 0 = before the first step).
`RecordedSession.state()` rebuilds exactly the live state shape from it.

## 4. Safe what-if shock overlay

Method: demand is `count ~ Poisson(rate)`. A multiplier `m` on a zone and future window is applied by adding an
independent `Poisson((m - 1) x rate)` draw to each affected cell; the sum is exactly `Poisson(m x rate)`. The
rate matrix is multiplied by `m` in that window. The draw for cell (step, zone) comes from its own stream
`SeedSequence([seed, 0x53484F43, step, zone, round(1000 x m)])`. It starts at the paused step (the next
unprocessed one), and the arrays are shared, so every policy reads the same new future. All arguments are
validated before anything is written (all or nothing). The old whole-trace regeneration is removed.

Verified properties (tests in `tests/test_prototype_engine.py`):

| property | test |
|---|---|
| only the chosen zones and the steps from the paused step to the end of the window change; counts only increase; rates scale by exactly `m` there and nowhere else | `test_overlay_changes_only_the_chosen_zone_and_future_steps` |
| the past is never changed, also with two stacked overlays (which multiply) | `test_stacked_overlays_multiply_and_never_touch_the_past` |
| all five policies read the same arrays; each policy's total requests equals the overlaid trace total | `test_overlay_is_identical_for_every_policy_and_all_demand_is_served_or_counted` |
| deterministic; the first 8 steps of a 20-step overlay equal an 8-step overlay (per-cell streams) | `test_overlay_is_deterministic_and_independent_of_how_it_was_built` |
| the extra draw does not depend on which policies ran or on any other random state | `test_overlay_does_not_depend_on_policy_or_demand_stream_state`, `test_global_random_state_is_untouched_by_a_run` |
| added demand matches the Poisson model (within 4 standard deviations over 190 steps) | `test_overlay_extra_matches_the_poisson_rate_model` |
| every modified state says "what-if shock, not part of the evaluated scenarios", `evaluated_scenario: false`, no recorded counterpart | `test_overlay_labels_every_modified_state` |
| 13 kinds of invalid input change nothing; no overlay after the run ends | `test_invalid_overlays_change_nothing`, `test_overlay_after_the_run_ends_is_refused` |

The predefined evaluated scenarios remain the primary option (presets and the scenario list are unchanged).

## 5. Parity cells

Five policies stepped together, tick by tick, by the prototype engine on one shared trace (OR-Tools 9.15.6755),
compared with the stored rows on 7 fields (total requests, served, unmet, unmet incl. pending, units moved,
dispatch trips, repositioning trips). Sources: `results/day2_metrics_rerun_ortools.csv` (A0, A0_none,
NominalPlanner, A1) and `results/day3_cd_metrics.csv` (A1_cd).

| scenario, seed | A0 | A0_none | NominalPlanner | A1 | A1_cd |
|---|---|---|---|---|---|
| TUNING, 0 | identical | identical | identical | identical | identical |
| SHOCK_PLUS_DRIFT, 8 | identical | identical | identical | identical | identical |
| LARGER_SPIKE, 0 | identical | identical | identical | identical | identical |

15 of 15 cells identical on all 7 fields. In addition, A1_cd's change-detection log on TUNING seed 0
(`80:4:up;94:4:up;146:2:up`) equals the stored `cd_log`, and no solver fell back to greedy in any of the 15 runs.
The older `tests/test_prototype.py` adds 2 more stored cells (A0 and A1 on SHOCK_PLUS_DRIFT 8 and LARGER_SPIKE 0,
two-policy sessions) and an equality check against `run_episode` on SHOCK_PLUS_DRIFT seed 18.
These parity tests need OR-Tools; on a machine without it they are reported as skipped, not passed.

## 6. Tests

Run on 6 December 2026, Python 3.12.10, `.venv-ortools`, OR-Tools importable.

| suite | command | passed | failed | skipped |
|---|---|---|---|---|
| (a) pre-existing suite (all tests except the two prototype files) | `python -m pytest tests --ignore=tests/test_prototype.py --ignore=tests/test_prototype_engine.py -q` | 250 | 0 | 0 |
| (b) prototype tests | `python -m pytest tests/test_prototype.py tests/test_prototype_engine.py -q -rs` | 119 (36 + 83) | 0 | 0 |

Runtimes: (a) 93 s, (b) 139 s. The historical counts (233 at `integration-v1`, 250 at the earlier merge) are
not comparable with these; (a) happens to equal 250 because no research test was added or removed since.

What (b) covers, per requirement: parity (15 cells + A1_cd log + no greedy fallback); pause/resume with a real
pause and a `deepcopy` checkpoint, both equal to an uninterrupted run; same seed identical, different seeds
differ; policy set and order and solver backend do not change demand; overlay properties (section 4);
`total = served + unmet + pending` and fleet conservation at every step for every policy in the three parity
sessions; backend fallback explicit (forced unavailable: flag, reason, NetworkX coordinators, `--backend ortools`
raises, server and options carry the flag, flag never changes during a session); schema validation of live
states (before the first step, mid-run with all five, finished, after a what-if, after a failure) and of
exports; 15 kinds of broken documents rejected; export then import reproduces the live states at steps 10, 37
and 200 (what-if added at 20; hidden before step 20 in replay); replay imports no NumPy, pandas, OR-Tools,
NetworkX or research package (checked in a fresh interpreter); partial export; server: 8 threads stepping and
3 reading at once give exactly 24 steps, every read is a consistent whole step and the result equals a
sequential run; concurrent reset and step return only 200 or 409; invalid scenario, seed (negative, text,
2^40), policies, step size, `until`, shocks, seek, import; stepping past the horizon changes nothing; reset
mid-run; a failed step returns 500, then 409 "press Reset", and Reset recovers; internals provenance (refits,
solver status, prices equal `plan.prices`, move penalty), baselines `null` with a reason, A1_cd CUSUM and hold
consistency, no NaN; frozen file hashes unchanged.

Also checked by hand: the page loads in headless Edge on the new state ("step 0 of 200", solver badge, no error).

## 7. Latency

`python -m prototype.benchmark`, OR-Tools and NetworkX, TUNING seed 0 (200 steps) unless stated.
Machine: Ryzen 7 7435HS, Windows 11 10.0.26200, Python 3.12.10; no other Python process; CPU load 4 % when
sampled after the run (one Node process open). Tick = `Session.step()` for all policies, including the
internals read-out and the per-step frame. Request = what the server adds per click (`state()` + JSON); the
HTTP row is the real loopback round trip of `/api/step` with `n = 1`.
Policy sets: 2 = A0, A1; 3 = A0, A1, A1_cd; 5 = all.

| ms (median / p95 / max) | 2 policies | 3 policies | 5 policies |
|---|---|---|---|
| OR-Tools: tick, all steps | 14.8 / 19.6 / 137.6 | 30.2 / 40.7 / 278.9 | 33.8 / 41.0 / 273.0 |
| OR-Tools: tick, refit steps (n = 9) | 109.4 / 137.0 / 137.6 | 222.9 / 275.5 / 278.9 | 219.7 / 271.7 / 273.0 |
| OR-Tools: tick, other steps | 14.8 / 17.8 / 19.8 | 30.0 / 34.8 / 44.8 | 33.5 / 38.4 / 41.9 |
| OR-Tools: state() + JSON | 10.1 / 14.3 / 48.6 | 12.7 / 17.9 / 68.7 | 14.8 / 20.2 / 84.3 |
| OR-Tools: HTTP step request | 26.7 / 41.4 / 119.2 | 43.7 / 72.5 / 235.0 | 49.4 / 84.6 / 245.0 |
| NetworkX: tick, all steps | 20.3 / 27.8 / 140.9 | 41.3 / 98.5 / 319.8 | 50.7 / 94.5 / 338.5 |
| NetworkX: tick, refit steps (n = 9) | 131.8 / 139.6 / 140.9 | 221.7 / 304.5 / 319.8 | 242.3 / 315.7 / 338.5 |
| NetworkX: HTTP step request | 31.9 / 57.7 / 122.1 | 54.2 / 85.6 / 239.2 | 66.0 / 97.8 / 237.5 |

SHOCK_PLUS_DRIFT seed 8 with 5 policies: OR-Tools tick median 33.2, p95 41.4, max 278.0 ms; NetworkX 51.2 / 104.7
/ 288.2 ms. Before fix E10 the 5-policy OR-Tools tick median was 60.8 ms.

Reading. The slow steps are the forecaster refits (every 20 steps from step 40); A1 and A1_cd refit on the
same steps, so with both present a refit tick costs about 0.22-0.34 s. A full 5-policy, 200-step saved session
is 5.4 MB (export 0.65 s; import with validation 1.9 s; replay state 2 ms). The live state at step 200 with 5
policies is 217 KiB.

**Recommended minimum tick interval** (time between the starts of two browser steps; the page sends one
request at a time, so a slow step delays the next one but never overlaps it): **200 ms for 2 policies, 300 ms
for 3-5 policies** on this machine (covers the worst refit request, about 245 ms, with margin), 350 ms if the
venue laptop falls back to NetworkX. For a slower venue laptop, re-run `python -m prototype.benchmark` there
and use about 1.2 x the maximum HTTP step time. Batch steps ("Run to shock", "Run to end") of 25 steps take
about 1-2 s per request with 5 policies, during which `/api/state` waits (single lock, by design).

## 8. Commands

```powershell
# start (default backend auto = OR-Tools, NetworkX with a visible fallback flag)
.\start_demo.bat
.\.venv-ortools\Scripts\python.exe -m prototype --no-browser --port 8765
.\.venv-ortools\Scripts\python.exe -m prototype --backend networkx

# tests
.\.venv-ortools\Scripts\python.exe -m pytest tests --ignore=tests/test_prototype.py --ignore=tests/test_prototype_engine.py -q
.\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype.py tests/test_prototype_engine.py -q -rs

# latency and fixtures
.\.venv-ortools\Scripts\python.exe -m prototype.benchmark
.\.venv-ortools\Scripts\python.exe -m prototype.make_fixtures      # rewrites prototype/fixtures only
```

API: `GET /api/options | /api/state | /api/export`; `POST /api/reset {scenario, seed, policies}`,
`/api/step {run_id, n (1-25), until}`, `/api/shock {run_id, zones, multiplier, duration}`,
`/api/import {recording}`, `/api/seek {run_id, step}` (recorded sessions only).

## 9. Known issues

1. The page still shows one baseline and A1. The engine and API carry five policies, A1_cd internals,
   vehicles, backend fallback and recorded mode; showing them is Step 3.
2. Refit ticks take up to about 0.3 s with A1 and A1_cd together (section 7).
3. The solver time (`internals.solver.ms`) is a wall-clock measurement, so two identical runs differ in that one
   field; every other value is identical (tests compare everything else).
4. One session per server. A second browser tab shares it; `/api/state` waits during a 25-step batch.
5. In a replayed session, `trace.sha256` is the hash of the final recorded trace (`prefix_sha256` matches live).
6. Saved sessions are large (5.4 MB for 5 policies x 200 steps). Fine on a laptop; not compressed.
7. Stacked what-if shocks multiply, and the second uses the already raised rate, so the order of two overlays
   on the same cells matters (deterministic for a given order).
8. On a machine without OR-Tools, the OR-Tools-only tests (18 in `test_prototype_engine.py`, 5 in
   `test_prototype.py`) are skipped, and NetworkX runs can differ from
   the stored figures (for example, TUNING Oracle 12.50 on OR-Tools versus 12.97 on NetworkX).
9. Two prototype definitions differ from the research metrics and are labelled on the page: service rate is
   served ÷ (served + unmet); utilisation is over elapsed steps.
10. A2 and the reviewer are not in this build (as decided). `review.adapters` still has no A2 adapter.

## Changes outside the prototype

None. Changed or created files are only under `prototype/`, `tests/test_prototype.py`,
`tests/test_prototype_engine.py` and this report. `git status` shows the same tracked change as before Phase 2
(`results/day4_summary.md`, from the Day-4 completion work earlier in this session). All five frozen files are
identical to HEAD (`git diff` empty; hashes b50b664c, 2254640c, 99d0d052, 71a4d44e, 623dd83f as in Phase 1),
and a test re-checks the two the registry reads. Nothing was committed.
