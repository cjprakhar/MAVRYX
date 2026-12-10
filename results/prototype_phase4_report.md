# MAVRYX prototype — Step 4 report: intelligence panel, stored-results panel, Oracle reference, stability

Date: 8 December 2026. Machine: Windows 11, Python 3.12.10 (`.venv-ortools`), OR-Tools 9.15.6755, Edge 158.
Scope: files under `prototype/`, `tests/test_prototype*.py`, this report, and screenshots in
`results/prototype_screens/`. No simulator, policy, coordinator, frozen config, non-prototype test or stored
result file was changed. Day 4 was not rerun, there is no Day 5 work, and nothing was committed.

## 1. Files added or changed

| File | Status | What changed |
|---|---|---|
| `prototype/explain.py` | new | "Why this move" templates, standard library only. Every number is printed with `str()` of the state value. |
| `prototype/results_panel.py` | new | Stored-results panel, read from `results/` at request time (read only). |
| `prototype/soak.py` | new | The five soak cases (`python -m prototype.soak --repeat N`). |
| `prototype/logs/` | new (generated) | `server.log` (request log), `soak_server.log`, `soak_*.json` summaries. |
| `prototype/registry.py` | changed | `ORACLE_LABEL`; `REFERENCES = {"Oracle": …}`, kept apart from the policy registry. |
| `prototype/engine.py` | changed | Optional Oracle reference run on the shared trace; `reference_block`, `stored_oracle`; `oracle_label` in options. |
| `prototype/recording.py` | changed | `forecast_history`, `running_calibration`, `allocation`, `derive()` (shared by live and replay), `reference_at`. |
| `prototype/server.py` | changed | Request and error log; `GET /api/results`; connection handling (section 4); `reference` on reset (default on). |
| `prototype/__main__.py` | changed | Prints the log path. |
| `prototype/cdp.py` | changed | Answers WebSocket pings; `Browser.new_tab()`; event list capped. |
| `prototype/screens.py` | changed | `--set 4` (default): the Step 4 screens. The Step 3 set still works with `--set 3`. |
| `prototype/benchmark.py` | changed | `--reference on/off/both`. |
| `prototype/schema/mavryx_state.schema.json` | changed | Documents `forecast_history`, `calibration`, `allocation`, `why` and `reference`, all optional, so Step 3 recordings still load. |
| `prototype/README.md` | changed | Panels, Oracle, step numbering, log, files, connection handling. |
| `prototype/static/index.html`, `app.css`, `app.js` | changed | Intelligence panel, stored-results panel, Oracle line and note, metrics above the maps, step numbering. |
| `prototype/static/js/charts.js` | changed | Gaps for missing values, alarm markers, reference lines. |
| `prototype/static/js/map.js` | changed | Grouped, de-overlapped transit labels; map clock uses the shared numbering. |
| `tests/test_prototype_phase4.py` | new | 18 tests (section 6). |
| `tests/test_prototype_soak.py` | new | 5 soak tests, run only when `MAVRYX_SOAK=1`. |
| `tests/test_prototype_ui.py` | changed | New step-numbering assertions; 4 new browser tests (22 in total). |

Existing non-prototype files changed: **none**. `git status` lists `results/day4_summary.md` as modified, but
its timestamp is 6 Dec 09:06, from the Day 4 work. Since the Step 3 report, the only files changed outside
`prototype/` are the three prototype test files above, this report and the new screenshots. `start_demo.bat`
is unchanged.

## 2. What each panel shows and where each number comes from

**Step numbering (shown in the page help line).** Steps are numbered from 0, as in the scenario files. The
header shows the *last completed step* ("–" before step 0) and "N of H done". The map clock, status line,
table heading, charts (x = step index) and intelligence panel use the same numbers. A1's decision at step
*s* forecasts arrivals from *s*+1; the panel says so.

### 2.1 Intelligence panel (A1, A1_cd)

| Item | Source |
|---|---|
| Forecast and 80% interval per zone | `internals.zones[z].horizons[0]` (mean, lo, hi), as the policy computed it. |
| Forecast history chart (chosen zone) | `forecast_history`: the one-step forecast from each past decision, plotted at the step it forecasts, with `demand[step]` as the realised arrivals. For A1_cd, steps on CUSUM hold are a separate violet "fast-adapting belief" series. |
| Running calibration, labelled "computed from this run" | `recording.running_calibration`: counts (step, zone) forecasts with `lo ≤ realised ≤ hi`, only for steps that have happened. Shown overall and per zone against `coverage_target` (0.80). Example, A1 at step 134 on TUNING seed 0: 94.7% (1015 of 1072). The page notes that whole-number interval ends push coverage above nominal. |
| Reliability per zone | `zones[z].reliability` and `reliability_flag`. For A1_cd zones on hold: "fast-adapting belief (CUSUM hold)", no score. |
| Bid of one more vehicle | `horizons[0].bids[idle]`. Beyond the bid curve it shows "–" with the reason; it is never filled with 0. |
| Vehicles after this step's moves | `allocation` (server-side): idle − sent + received from this step's `moves`. |
| Approximate prices | `internals.prices`, labelled "coordinator output (approximate), not an input to planning" in the zone table and in the decisions block; `price_note` appears as a tooltip. A dash with a reason when not computed (no idle vehicle). |
| Coordinator decisions | `moves` (from, to, vehicles, travel, arrival step = decision step + travel, bid gained, bid given up), plan horizon and move penalty, and the last 5 entries of `move_log`. |
| CUSUM (A1_cd only) | `internals.cusum`: `stat_up` per zone against `threshold`, `detections` (step, zone, direction), zones on hold until step N, and `hold_steps`. Alarms are also violet markers on the demand chart and on the forecast-history chart. |
| Why this move | `explain.why(policy)`: fixed templates from internals, moves and allocation only. Example (A1, step 134): "Zone E: forecast 6.236 (interval 0–16) when the vehicles arrive, marginal value 0.548; 1 vehicle proposed from F (travel 3 steps). Value given up at F: 0.09." |
| A0, A0_none, NominalPlanner | One line with the policy's own label, then six rows with "–" and the policy's `internals_reason`. |

The derived fields (`calibration`, `allocation`, `why`) are computed in `recording.derive`, which needs only
the standard library. Live and replayed sessions therefore produce identical values, and replay still imports
no numpy, pandas, solver or policy code (the existing isolation test passes).

### 2.2 Stored-results panel (`GET /api/results`, `results_panel.py`)

Every table carries its files, backend and seeds. The static files contain no result values, and a test
checks for that.

| Table | Files | Backend / seeds |
|---|---|---|
| A1 vs A0, A0_none, NominalPlanner per scenario: paired mean difference (reference − A1), 95% bootstrap interval, per-seed fewer/equal/more counts, neutral reading, pre-set criterion (C1, C2, met) | `results/day3_7scen_table.csv`, `results/day3_combined_7scen.csv`, `results/day2_success.csv` | OR-Tools, seeds 0–29 |
| Summary row | the same files | Readings: vs A0, 4 "A1 fewer", 3 "no clear difference", 0 "A1 more"; vs A0_none, 0/6/1; vs NominalPlanner, 0/6/1. Criterion met in **2 of 7** scenarios (TUNING, SHOCK_PLUS_DRIFT). |
| Oracle headroom: A0, A1, Oracle, A1 − Oracle, share of the gap closed | `day3_combined_7scen.csv`, `day3_7scen_table.csv` | OR-Tools, paired seeds; TUNING Oracle 12.50 |
| Oracle on each backend (separate table, never mixed) | `results/day4_eval/{networkx,ortools}/day4_eval_metrics.csv` | Same seeds 0–29; TUNING 12.97 (NetworkX), 12.50 (OR-Tools) |
| Day 4 hypotheses: H1 inconclusive, H2 supported, H3 inconclusive, H4 supported (trivially: a sanity and leak check), with every part's diff [CI] and outcome per backend | `results/day4_eval/{networkx,ortools}/day4_hypotheses_results.csv`; verdict text `results/day4_eval/day4_hypothesis_evaluation.md` | NetworkX primary, OR-Tools sensitivity |
| Cost of false alarms (H2a extra repositioning trips per NO_SHOCK run, H2b extra unmet requests in shock scenarios) | the same | OR-Tools: +31.37 [+27.53, +35.37] trips; +1.35 [+0.54, +2.16] unmet. NetworkX: +32.47 [+28.60, +36.47]; +1.69 [+0.78, +2.57]. |

"What this does and doesn't show" is a closed `<details>` box. It lists:

- **Allowed:** calibrated forecasting and coordinated allocation run end to end; false alarms have a measurable cost.
- **Not allowed:** A1 always beats A0; A1 beats the strong baselines; A2 beats A1; ACI improves allocation; early warning always helps; MAVRYX beats the Oracle.
- **Scope:** all simulation, no real data.
- **Caveats:** A2 is not in the demo and never runs with CUSUM; BOCPD was not implemented; prices are outputs.

Wording and colour are neutral: no green or red cells, and the readings are "A1 fewer", "no clear difference"
and "A1 more". The word "wins" does not appear on the page (tested).

### 2.3 Oracle reference line

The Oracle is the project's existing `OraclePolicy` (`evaluation.suite.make_policy("Oracle")`). It is bound to
the session's own trace with `bind_oracle(sim.oracle_demand_trace())`, exactly as the evaluation harness does,
and steps in lock-step with the policies on the shared trace. It is not a selectable policy and does not
appear in the comparison table. On the cumulative-unmet chart it is a grey dotted line labelled "Oracle:
clairvoyant benchmark (sees future demand), not a deployable policy". The note under the chart gives this
run's value and the stored value for the seed, or the reason there is none: a what-if run, a NetworkX
backend, or a seed with no stored run.

**Exact match with the stored cells.**

- A live Oracle on TUNING seed 0 ends at 13 unmet including waiting, equal to `day2_metrics_rerun_ortools.csv` (`test_oracle_reference_matches_the_stored_cell`).
- The soak test matched **150 stored Oracle cells** across 7 scenarios × several seeds (3 runs × 50 sessions), plus LONG_HORIZON_REPEATED seed 0 with 5 policies.
- Every stored policy cell met in the same runs also matched (300).

**Finding shown on the page.** On TUNING seed 0, A1 ends at 12 and the Oracle at 13, and both equal their
stored values. The Oracle is a clairvoyant *planner*, not a guaranteed per-seed lower bound. The note under
the chart now says so in words and names any policy that ended below the Oracle in this run. It points to the
seed averages, where the Oracle is lower in all 7 scenarios.

## 3. UI fixes

- **Transit labels:**
  - one label per origin–destination pair, whatever the trip kind, in the form "×3 →F in 2";
  - a label that would overlap one already placed is pushed outwards (5 offsets) or dropped; its lane and tooltip remain;
  - a browser test checks the format and that no two label boxes overlap.
- **1366×768:** the metrics strip now sits above each map in a compact single row, and the map height is capped at 46vh. A test asserts the metrics of both panels and the header clock lie within the first 768 px (see `1366x768_p4_01_first_screen.png`).
- **Step numbering:** a single convention throughout (section 2), plus the help line under the map legend.

## 4. The Step 3 connection abort: investigation and fix

**What was recorded in Step 3.** One UI run ended with `ConnectionAbortedError` (WinError 10053) in 5 tests.
That error was on the **DevTools WebSocket between the test and Edge**, not on the demo's HTTP server.

**Findings.**

1. **The client ignored WebSocket ping frames.** `cdp.py` never answered pings with a pong. RFC 6455 §5.5.2–5.5.3 requires a pong, and a peer may close the connection without one. *Fixed:* pings are answered and pongs are ignored.
2. **Input to a background tab is slow and fragile.** With two tabs open, a mouse event dispatched to the tab that is not in front took 5.03 s to acknowledge, against near-instant otherwise (bounded reproduction). In the first two-tab soak attempt, the browser then closed that tab's DevTools connection ("browser closed the connection"). *Fixed in the harness:* `Page.bringToFront` before a tab is used, as a person switching tabs would. The Step 3 UI test used one tab, so this cannot be the whole explanation of the Step 3 event.
3. **HTTP server settings.** This server was not implicated, but it was hardened so a failure there would be visible and contained:
   - `protocol_version = HTTP/1.0`, with `Content-Length` and `Connection: close` on every reply: one request per connection, so no half-open keep-alive sockets;
   - a 30 s socket timeout, so a stalled client cannot hold a thread;
   - `request_queue_size = 64` (was 5);
   - `ThreadingHTTPServer` daemon threads, so one thread per request, none left behind at exit;
   - the reply is flushed inside `try`, and `ConnectionAbortedError`, `ConnectionResetError` and `BrokenPipeError` are caught in `_send` and `handle_error` and logged as a disconnect (info), never as a traceback;
   - every request is logged: method, route, status, ms, bytes;
   - every unexpected error is logged with its route and traceback in `prototype/logs/server.log` (rotating, 1 MB × 3).
4. **Tests:** clients that reset the connection before or during the reply (export, state, static file) and a POST whose body never arrives leave the server answering normally, with no traceback in the log (`test_request_log_and_client_disconnects`).

**Status.** The exact Step 3 event was not reproduced, so its cause is still not established. Since the fixes:

- the full browser suite passed in **5 consecutive runs** (22/22 each), with no connection error;
- the three soak repetitions, which start 6 browser instances (one two-tab and one clicking browser per repetition), had no connection error;
- the gated soak tests passed under pytest.

**Separate finding: Modern Standby stalls.** In soak run 1, three requests took 331–710 s, one of them a plain
export. The Windows System log shows the laptop entering Modern Standby at 15:22:25 and leaving at 15:34:39,
and entering again at 15:40:20 and leaving at 15:52:09, matching the stalls to the second. This is the machine
sleeping, not the software. For the demonstration, keep the laptop on mains power with sleep disabled.

## 5. Soak results

Command: `python -m prototype.soak --repeat 3` (OR-Tools, Edge). Summary:
`prototype/logs/soak_20261208_161624.json`. All 15 case runs passed.

| Case | Per run | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|
| 50 consecutive full sessions (7 scenarios in turn, seeds 0–29, A0_none + A1 + Oracle, state + export each) | 12,800 steps; stored cells equal: 100 policy, 50 Oracle | pass, 2025 s (includes about 30 min of standby) | pass, 310 s | pass, 325 s |
| Long run: LONG_HORIZON_REPEATED, 5 policies + Oracle, 600 steps, one step per request | all 5 policies equal their stored values | median 114 ms, p95 283 ms | 128 / 342 ms | 113 / 297 ms |
| Two tabs, 25 rounds (A playing while B resets and steps) | conflicts reported in A: 25 of 25; B steps: 75; page errors: 0 | pass | pass | pass |
| Rapid clicking, 400 random Start/Pause/Resume/Step/Reset clicks (0–60 ms apart) | acted on 170 / 146 / 169, the rest refused while disabled; page errors: 0; series length = t afterwards | pass | pass | pass |
| Export → import → replay to the end, 30 cycles (10 with a what-if shock) | 630 fields equal per run (metrics, zones, series, internals, calibration, why, allocation) plus the Oracle series | pass | pass | pass |

**HTTP totals (full run only, from the server log).**

- 6238 × 200 and 78 × 409, where 409 is the intended "run was reset by another tab" reply.
- No 4xx other than these, no 5xx, no tracebacks, no disconnects logged.
- The API client's own 5112 requests were all 200.

**Gated tests.** `MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py`: **5 passed** (557 s).

**Latency** (`python -m prototype.benchmark --backends ortools`, TUNING seed 0, ms):

| | tick median / p95 | HTTP step median / p95 |
|---|---|---|
| 2 policies | 9.3 / 22.7 | 29.8 / 53.8 |
| 2 policies + Oracle (page default) | 16.1 / 31.7 | 38.0 / 67.1 |
| 5 policies | 31.5 / 50.3 | 52.1 / 80.8 |
| 5 policies + Oracle | 33.3 / 54.0 | 57.3 / 95.5 |

These timings fit within the tick floors kept from Step 2 (200 ms for 2 policies, 300 ms for 3 to 5) on OR-Tools.

## 6. Tests

Counts are kept apart from the historical totals (233 and 250 from earlier steps).

| Suite | Passed | Failed | Skipped |
|---|---|---|---|
| Pre-existing, non-prototype (`pytest tests --ignore-glob="tests/test_prototype*"`) | 250 | 0 | 0 |
| Prototype, all files (36 + 83 + 25 + 18 + 22, plus 5 soak) | 184 | 0 | 5 (soak, gated) |
| Soak, `MAVRYX_SOAK=1` | 5 | 0 | 0 |

New in `test_prototype_phase4.py` (18):

- Oracle parity with the stored cell;
- shared trace, and the Oracle not listed as a policy;
- stored value withheld for a what-if run, NetworkX, or reference off;
- calibration recomputed independently at 6 points;
- **every number in the "why" text appears in the state** (3 runs, 3 policies, every step, over 500 numbers checked);
- moves and holds mentioned, and no "wins" or "BOCPD" in the "why" text;
- allocation arithmetic;
- price labels;
- replay keeps the reference and the derived fields;
- **results table recomputed with the project's own `paired_table`** (`evaluation/day3_report.py`, seed 99, 5000 resamples) **and the per-seed file**;
- criterion and counts;
- Oracle headroom, with the backends kept apart;
- Day 4 verdicts and false-alarm cost read back from both CSVs;
- claims box;
- **no stored value typed into the static files**;
- `/api/results` equals the module;
- request log and client disconnects;
- errors logged with their route.

New in `test_prototype_ui.py` (4):

- intelligence panel for A1, checked cell by cell against the state, plus the Oracle line and note, and the baseline dashes;
- A1_cd with an alarm: alarm list, demand-chart markers, held zones;
- results panel against `results_panel.build()`, using the page's own number format, and the claims box closed then opened;
- layout: metrics above the fold at 1366×768, label format, no overlapping labels.

**Offline check.**

- Every `href`, `src` and `fetch` in `prototype/static` is relative or `data:`, and there is no CDN, web font or `@import`.
- The browser test `test_no_request_leaves_the_local_server` passed: every request went to the local server.

## 7. Screenshots (`results/prototype_screens/`, real sessions, `python -m prototype.screens --set 4`)

Each name exists at 1366x768 and at 1920x1080 (30 files). The Step 3 screenshots were kept unchanged.

| File suffix | Shows |
|---|---|
| `_p4_01_first_screen` | first screen: header, controls, both metrics strips without scrolling |
| `_p4_02_a1_move_maps` | TUNING seed 0, step 134: A1's first repositioning (F → E), grouped transit labels |
| `_p4_03_intel_a1`, `_p4_04_intel_a1_zones_history` | intelligence panel for A1: why, calibration, zone table, forecast history, decisions |
| `_p4_05_oracle_line_end_of_run` | Oracle reference line and note at the end of the run (stored value 13 matched) |
| `_p4_06_a1_cd_alarm_charts` | CUSUM alarm markers on the demand chart (zone E, steps 80 and 94) |
| `_p4_07`, `_p4_08`, `_p4_09` | intelligence panel for A1_cd with the alarm: hold label, belief series, CUSUM chart and alarm list |
| `_p4_10_intel_baseline` | A0_none in the panel: one line and dashes with the reason |
| `_p4_11`, `_p4_12`, `_p4_13` | stored-results panel: per scenario, Oracle headroom on both backends, Day 4 and the opened claims box |
| `_p4_14_whatif_shock`, `_p4_15_whatif_shock_charts` | what-if shock (zone B ×6 from step 40), banner, charts |

## 8. Remaining issues

1. **Step 3 abort cause not established.** Two contributing client-side behaviours are fixed (section 4), and nothing has failed since, but the original event was not reproduced.
2. **The Oracle is not a per-seed lower bound.** A policy can end below it on a single seed (A1 12 vs Oracle 13 on TUNING seed 0). The page says so; presenters should too.
3. **Machine sleep stalls the demo.** Disable sleep and stay on mains power (section 4).
4. **Background-tab input is slow in headless Edge.** This only affects automation, which now brings the tab to the front first.
5. **Short lanes.** On E–F, the dispatch and repositioning labels sit close together. They do not overlap (tested), but they are dense.
6. **Calibration is computed on whole-number intervals.** Coverage runs above 0.80 (about 0.95 on TUNING seed 0), as the panel says. This is a property of the integer bounds, not evidence that ACI improves allocation.
7. **Approximate prices are often 0** for zones with no idle vehicle, and are not computed at all when no vehicle is idle. They are shown as they come out of the coordinator.
8. **`prototype/logs/` holds generated files.** Exclude it from any commit.
9. **Optional F (mini paired study) was not built.**
10. **NetworkX latency was not re-measured with the Oracle** (OR-Tools only; the Step 2 NetworkX floor of 350 ms stays).

## 9. Exact commands (PowerShell, project root)

```powershell
# pre-existing suite (non-prototype)
.\.venv-ortools\Scripts\python.exe -m pytest tests -q --ignore-glob="tests/test_prototype*"
# all prototype tests (soak skipped)
.\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype.py tests/test_prototype_engine.py tests/test_prototype_phase3.py tests/test_prototype_phase4.py tests/test_prototype_ui.py tests/test_prototype_soak.py -q
# soak, under pytest and from the command line
$env:MAVRYX_SOAK = "1"; .\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype_soak.py -q; Remove-Item Env:MAVRYX_SOAK
.\.venv-ortools\Scripts\python.exe -m prototype.soak --repeat 3
# latency, with and without the Oracle
.\.venv-ortools\Scripts\python.exe -m prototype.benchmark --backends ortools --reference both
# screenshots (Step 4 set)
.\.venv-ortools\Scripts\python.exe -m prototype.screens --set 4
# run the demo
.\start_demo.bat
```
