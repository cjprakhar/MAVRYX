# MAVRYX interactive demonstration

A local web page that runs two to five policies (A0, A0_none, NominalPlanner, A1, A1_cd) in lock-step on one
shared demand trace: two of them side by side on zone maps, all of them in the comparison table and charts. It is
a presentation layer over the research code: the simulator, the policies, the solver and the metrics are used
unchanged. It opens on A0_none and A1 on the TUNING scenario, seed 0.

Alongside the chosen policies the server also runs the **Oracle** on the same demand trace: a *clairvoyant
benchmark (sees future demand), not a deployable policy*. It is drawn only as a grey dotted reference line in
the cumulative-unmet chart and is never offered as a policy. The project's existing `OraclePolicy` is used
unchanged (`evaluation.suite.make_policy("Oracle")`, bound to the run's own trace, as the evaluation harness does).

**Step numbering.** Steps are numbered from 0, as in the scenario files (TUNING's spike starts at step 80). The
header shows the *last completed step* and "N of H done"; maps, charts, the intelligence panel, the status line
and the comparison table use the same numbers. A decision made at step s forecasts arrivals from step s+1.

## Launch

**On demo day follow [`RUNBOOK_demo.md`](RUNBOOK_demo.md)**: checklist, banners, and what to do if something goes wrong.

From the project root, double-click a file (or run it from a terminal):

| File | What it does |
|---|---|
| `start_demo.bat` | finds Python (`.venv-ortools`, `.venv-demo`, `py -3.12`, `python`), checks numpy / pandas / networkx / ortools, uses port 8765 or the next free one, starts the server, waits until it answers, opens the browser and prints the address, mode, solver, fallback, log file and how to stop. If a demo started this way is already running it opens that one. If the live engine cannot load it starts **recorded mode** and says so |
| `demo_stop.bat` | clean shutdown through a token-protected `/api/shutdown`; ends the process after 10 s if needed |
| `demo_restart.bat` | stop, then start |
| `demo_recorded.bat` | recorded mode on purpose: the demo library only, no solver, no numpy |
| `demo_selfcheck.bat` | `python -m prototype.selfcheck`: about 15–20 s, one-page summary in `logs/` |
| `demo_install_offline.bat` | creates `.venv-demo` from `wheelhouse/` with `pip --no-index` (add `tests` to also install pytest) |

`python -m prototype` (or `python -m prototype.launch`) runs the same launcher. Stop with Ctrl+C, closing the
window, or `demo_stop.bat`.

| Option | Meaning |
|---|---|
| `--port 8766` | start at another port (`0`: any free port) |
| `--recorded` | recorded mode (demo library only) |
| `--live-only` | never fall back to recorded mode: exit with a message instead |
| `--present` | open the page in presenter mode |
| `--backend auto` (default) | OR-Tools; if it cannot be loaded, NetworkX with a **visible fallback flag** (console warning, `backend.fallback` in every state, notice on the page) |
| `--backend ortools` | OR-Tools or an error: no fallback |
| `--backend networkx` | NetworkX, no flag |
| `--no-browser` | do not open a browser window |

Test switches (never needed on demo day): `MAVRYX_BLOCK_ORTOOLS=1` makes OR-Tools unimportable, so the
NetworkX fallback path can be exercised; `MAVRYX_BLOCK_IMPORTS=numpy,pandas` does the same for any packages
(the launcher then starts recorded mode). `MAVRYX_RUN_DIR` moves the run file (`run/demo.json`), `MAVRYX_LOG`
the log, and `MAVRYX_NOPAUSE=1` stops the .bat files from waiting for a key.

**Presenter mode:** `http://127.0.0.1:8765/?present=1` uses larger type and hides the debug controls (Tick,
Export, Import, the pipeline details and the footer).

**Keys** (not while typing in a field): Space = start / pause, N = one step, R = reset.

**Demo library:** five recorded sessions in `recorded/`, chosen from the *Demo library* menu and replayed with the
RECORDED SESSION banner. Each file's SHA-256 is checked against `recorded/manifest.json`, which also records
scenario, seed, policies, backend, commit and whether the tree was clean. Rebuild them with
`python -m prototype.make_library`. The four evaluated ones end on exactly the stored evaluation values. The fifth
is a what-if shock and is labelled as one.

No internet connection and no extra packages are needed. The page shows which solver is in use. Check it
before a demonstration: Windows Application Control has blocked OR-Tools on the development machine at times,
and `auto` then uses NetworkX, whose runs can differ from the recorded OR-Tools results. The backend is fixed
for the life of the server and never switches silently.

## Controls

| Control | What it does | Enabled when |
|---|---|---|
| Start | starts the browser timer: one `/api/step` call per tick | step 0, not running |
| Pause | stops the timer; the step in flight completes and is shown, nothing is lost | running |
| Resume | restarts the timer from the current step | after step 0, paused, run not finished |
| Step → | advances one step | paused, run not finished |
| To next shock / To next A1 move / To end | run ahead in batches of 25 steps; Pause stops them | paused, run not finished (shock / A1 move: live runs only) |
| Tick | time between steps. Never below 200 ms for 2 policies, 300 ms for 3 to 5, 350 ms on NetworkX (Phase 2 measurements) | always |
| Scenario | the seven evaluated scenarios; changing it starts a new run | not waiting for the server |
| Seed | whole number 0 to 2147483647; Enter or leaving the field starts a new run; anything else is refused with a message | not waiting for the server |
| Policies | tick 2 to 5; each change starts a new run | the last two ticked boxes cannot be unticked |
| Reset | new live run with the scenario, seed and policies shown (also leaves a recorded session); in recorded-only mode it replays the current library session | always |
| Demo library + Load | replays a recorded session (RECORDED SESSION banner) | not waiting for the server |
| Preset | fills in a documented scenario and seed and starts a new run | always |
| Left / Right | which two policies are drawn on the maps (choosing the other side's policy swaps them) | always |
| Focused policy | whose vehicles the "vehicles per zone" chart shows | always |
| What-if shock | zones, multiplier (above 1, at most 15), start step (the next step or later), duration; labelled what-if | paused, live run, not finished |
| Export | downloads the session so far as a JSON recording | paused |
| Import | loads a recording and replays it (no policy code runs; RECORDED SESSION banner) | paused |

## Demonstration workflow (about 5 minutes)

1. **Setting.** Eight zones, 20 vehicles. Every policy starts with the same layout and receives the same
   requests. Each tile shows requests arriving in the last step (red shade and count), available vehicles,
   serving and inbound vehicles, waiting requests and cumulative unmet. Lines are vehicles in transit, with
   destination and steps until arrival.
2. **Default run (TUNING, seed 0, A0_none and A1).** Press **Start**, watch a few steps, **Pause**. Point to the
   difference line under the maps: it is a single run, not an evaluation.
3. **Main preset, seed 8.** **To next shock** (stops before step 90, the spike in zone B), then **Resume** or
   **Step**, then **To end**. Recorded result: unmet A0 9, A1 5.
4. **Preset 2, seed 18.** **To next shock**, then **To next A1 move**: A1 sends a unit from C to B. Read "Why this
   move" and "Coordinator decisions at this step" in the intelligence panel. Recorded result: unmet A0 31, A1 23.
5. **All five policies.** Tick A0, NominalPlanner and A1_cd. The table and charts show all five; pick any two
   for the maps.
6. **Your own shock (what-if).** Pause, open "What-if shock", pick zones, multiplier, start step and duration,
   apply. It is an independent extra Poisson draw for the chosen zones and steps only; every policy receives
   it. The run is labelled "WHAT-IF SHOCK, not an evaluated scenario" and has no stored counterpart.
7. **Honest limits.** Show preset 5 (A1 did worse: unmet A0 36, A1 51) and the 30-seed table at the bottom.

**Reset** restarts the same scenario and seed and reproduces the run exactly.

## Panels below the charts

**Intelligence panel** (choose the policy and zone). For A1 and A1_cd, built only from the `internals` block of
the state and values computed from it on the server (`recording.derive`, the same code for live and replayed
sessions):

- *Why this move*: template sentences (`explain.py`), every number taken from the state (a test checks this).
- *Running calibration*, "computed from this run": share of one-step-ahead (step, zone) forecasts whose 80%
  interval contained the arrivals that then occurred, against the 0.80 target, overall and per zone.
- *Per zone*: waiting, available, busy or inbound, forecast for the next step with its interval, reliability
  (for A1_cd zones on CUSUM hold: "fast-adapting belief (CUSUM hold)" instead of a score), the bid of one more
  vehicle, available vehicles after this step's proposed moves, and the approximate price, labelled
  "coordinator output (approximate), not an input to planning".
- *Forecast history* chart for the chosen zone: forecast mean, interval band and realised arrivals; A1_cd's
  CUSUM alarms as violet markers (also on the demand chart).
- *Coordinator decisions*: proposed moves (from, to, vehicles, travel time, arrival step) and prices.
- *CUSUM* (A1_cd only): upward statistic per zone against the alarm threshold, alarms with their step, zones
  on hold.
- *Pipeline detail* (collapsed): the Phase 1 cards and bid curve for one zone and look-ahead.

For A0, A0_none and NominalPlanner: one line saying what the policy does, and a dash with the reason for each item.

**Stored results.** Read from the result files when the page loads (`GET /api/results`, `results_panel.py`);
every table names its file, backend and seeds, and no number is typed into the page:
A1 against A0 / A0_none / NominalPlanner per scenario (paired mean difference, 95% bootstrap interval, per-seed
counts, neutral reading, pre-set criterion met in 2 of 7); Oracle headroom (OR-Tools, paired seeds) and the Day 4
Oracle on each backend in a separate table; the Day 4 early-warning verdicts and the cost of false alarms; and a
collapsible "What this does and doesn't show" box.

## What to say, and what not to say

Supported by the recorded 30-seed results:

- A1 had fewer unmet requests than A0 on several scenarios, not on all of them.
- Most of that gain comes from not sending idle units home. `A0_none` and the nominal planner tie A1 or beat it.
- A1 rarely repositions: 0.37 repositioning trips per run on SHOCK_PLUS_DRIFT, 0.3-4.3 across the 7 scenarios
  (`repo_trips`, `results/day3_7scen_table.csv`). [corrected 8 Dec 2026, see results/errata.md]

Do not claim that A1 wins in general, that it moves units ahead of spikes, that BOCPD is implemented, or that
the approximate unit prices are inputs to planning (they are coordinator outputs).

Preset 2 was selected *because* A1 repositions after the shock there; only 3 of 30 seeds do. Say so.

## Files

| File | Role |
|---|---|
| `engine.py` | N-policy lock-step `Session`, per-step frames, internals read-out (A1, A1_cd), export, recorded-result lookup (read-only) |
| `registry.py` | the five policies (name, label, factory, config files + hashes) and the backend selection rule |
| `overlay.py` | what-if shock by superposition (own random stream per cell) |
| `recording.py` | schema validator, saved-session replay (standard library only, no policy code) |
| `schema/mavryx_state.schema.json` | the state contract (`schema_version` 2) used by the API and by saved sessions |
| `fixtures/` | a real live state and a real recorded session for front-end work (`python -m prototype.make_fixtures` rebuilds them) |
| `server.py` | standard-library HTTP server and JSON API, loopback only; serves `static/` (known file types, never outside the folder) |
| `benchmark.py` | tick and request latency: `python -m prototype.benchmark` |
| `__main__.py` | command line entry point |
| `static/index.html`, `static/app.css`, `static/app.js` | the page, its styles, and the controls / rendering |
| `static/js/charts.js`, `static/js/map.js` | hand-written SVG charts and the zone map (no library, nothing from the internet) |
| `cdp.py` | minimal headless Edge/Chrome driver (standard library) for the UI test and screenshots |
| `screens.py` | `python -m prototype.screens`: screenshots into `results/prototype_screens/` |
| `explain.py` | "why this move" templates (standard library; numbers printed exactly as in the state) |
| `results_panel.py` | the stored-results panel, read from `results/` at request time (read only) |
| `soak.py` | `python -m prototype.soak [--repeat N]`: the five soak cases, summary in `logs/` |
| `launch.py`, `control.py` | the launcher behind `start_demo.bat` and `stop` / `status` behind `demo_stop.bat` (run file `run/demo.json`) |
| `bin/find_python.bat`, `bin/find_base_python.bat` | used by the .bat files to locate Python |
| `library.py`, `make_library.py`, `recorded/` | the demo library (standard library only to load) and the script that records it |
| `selfcheck.py`, `expected_hashes.json` | the self-check and the expected hashes of the frozen configs and stored results |
| `parity.py` | `python -m prototype.parity [--backend networkx]`: 42 stored cells (7 scenarios × 5 policies + Oracle) |
| `make_bundle.py`, `requirements-demo.txt`, `requirements-tests.txt`, `wheelhouse/`, `dist/` | the offline bundle: `python -m prototype.make_bundle` |
| `RUNBOOK_demo.md` | demo-day runbook |
| `logs/` | `server.log` (one line per request: method, route, status, ms, bytes; errors with traceback), rotated at 1 MB × 3 |
| `../tests/test_prototype.py`, `../tests/test_prototype_engine.py`, `../tests/test_prototype_phase3.py` | engine and server tests |
| `../tests/test_prototype_phase4.py` | Oracle parity, calibration and "why" checks, results panel recomputed from the stored files, logging |
| `../tests/test_prototype_ui.py` | browser test (skips if no Edge or Chrome is installed) |
| `../tests/test_prototype_soak.py` | runs `soak.py` when `MAVRYX_SOAK=1` (skipped otherwise) |
| `../tests/test_prototype_phase5.py` | launcher, stop / restart, port switch, recorded mode without numpy, demo library, forced NetworkX fallback, self-check, .bat files, keys, presenter mode, browser crash |

API: `GET /api/options`, `/api/state`, `/api/export`, `/api/results`; `POST /api/reset` (`scenario`, `seed`, `policies`),
`/api/step` (`run_id`, `n`, `until`), `/api/shock` (`run_id`, `zones`, `multiplier`, `duration`, optional `start`),
`/api/import` (`recording`), `/api/seek` (recorded only), `GET /api/health`, `GET /api/library`,
`POST /api/library/load` (`id`), `POST /api/shutdown` (needs the `X-Mavryx-Token` from the run file).
A1_cd is a separate variant; A2 is not part of this build, and BOCPD is not implemented.

The demonstration writes only its request log (`prototype/logs/server.log`, or the path in `MAVRYX_LOG`).
It reads, never writes, `results/day2_metrics_rerun_ortools.csv`, `results/day3_cd_metrics.csv`,
`results/day3_7scen_table.csv`, `results/day3_combined_7scen.csv`, `results/day2_success.csv`,
`results/day4_eval/{networkx,ortools}/day4_hypotheses_results.csv` and `day4_eval_metrics.csv`, and the two frozen
A1 configuration files.

Connections: the server answers HTTP/1.0 with `Content-Length` and `Connection: close` on every reply, one
thread per request (daemon threads), a 30 s socket timeout and a listen backlog of 64; a client that disconnects
mid-reply is logged as a disconnect, not as an error.

## Limitations

- Demand is synthetic and the parameters are illustrative; this is not a field system.
- One run at a time, kept in memory. A second browser tab shares it; resetting in one reloads the other. A
  closed or crashed browser comes back to the same run when the address is opened again.
- A1's coordinator has a 0.5 s time budget per step and falls back to a greedy rule if it is exceeded, so a
  heavily loaded machine could change a run. The count of fallbacks is shown on the "Min-cost flow" card.
- Only abrupt shocks can be added from the page. Gradual ramps come from the scenarios.
- The Oracle reference adds one more simulation per step (see the latency figures in the Step 4 report).
- A saved session replays recorded values; it cannot be continued with new shocks.
- The change-detection and early-warning variants (A2) are not part of the page.
- The map is a schematic of the travel-time matrix, not a geographic map.
