# MAVRYX prototype, Phase 3: interactive frontend

Date: 8 Dec 2026. Scope: Step 3 of the prototype plan (user interface on top of the Phase 2 engine).
Nothing was committed. No simulator, policy, coordinator, frozen configuration, pre-existing test or
existing result file was changed.

## 1. What was built

The page at `http://127.0.0.1:8765/` (started by `start_demo.bat`) now runs 2 to 5 of the five registered
policies (A0, A0_none, NominalPlanner, A1, A1_cd) on one shared demand trace. It opens on **A0_none and A1,
TUNING, seed 0**.

- **Header:** scenario (with "+ what-if" once a shock is added), seed and seed set, the solver backend actually
  in use with its version, and the step counter with a progress bar.
- **Persistent banners:** solver fallback (amber; shows the reason and that the stored figures are OR-Tools
  runs), RECORDED SESSION (navy, in replay), and WHAT-IF SHOCK (red outline; lists every added shock).
- **Error banner:** says what went wrong and has a **Reset now** button.
- **Status line:** Ready / Running / Paused after step N / Run complete / End of the recorded session.
- **Two map panels**, left and right. Any two of the policies in the run can be picked; picking the other
  side's policy swaps the two. Each panel has:
  - an eight-zone map with a fixed A–H layout following the travel matrix;
  - each tile shaded red by the requests that arrived in the last step, with the count printed;
  - per tile: available vehicles (green), serving and inbound vehicles, a red "N waiting" badge, and cumulative
    unmet;
  - vehicles in transit drawn as curved lanes between zones: dispatch dashed grey, repositioning solid in the
    policy's colour, a dot showing progress, and a label "→F in 3" giving the destination and the steps until
    the first vehicle arrives;
  - the current step;
  - a metrics strip: served, unmet, waiting and vehicle trips (large figures).
- **Difference line:** right minus left for the four figures, as signed numbers in neutral ink with no
  "winner" wording, captioned "Single run, not an evaluation: see stored 30-seed results."
- **Comparison table:** every policy in the run, twelve rows (requests, served, unmet, waiting, unmet incl.
  waiting, service rate, mean response, dispatch trips, repositioning trips, served per trip, utilisation, and
  the stored full-run figure for this seed). A null value shows "–" with its reason, e.g. "(no trip yet)",
  "(what-if shock added: no stored counterpart)", "(no stored run for … seed …)".
- **Four charts** (hand-written SVG, one fixed x-axis over the horizon, redrawn each step):
  - demand per step, with scheduled shocks as dashed red lines and what-if shocks as a solid red line plus a
    band;
  - cumulative unmet for every policy in the run, each with its own colour, its own dash pattern and a direct
    label;
  - vehicles per zone now for a chosen "focused policy" (available, inbound, serving);
  - movement history: one row per policy, one cell per step, shaded by trips started; a teal mark means the
    policy repositioned that step.
- **Kept from Phase 1:**
  - the "Why A1 does what it does" panel, now for whichever A1-family policy you choose: A1 or A1_cd. It shows
    the seven pipeline cards, the forecast and bid charts, the coordinator decision and the all-zones table.
    The price column is labelled "approx. price (output)", with the note that it is a coordinator OUTPUT and
    never a planning input. Reliability that A1_cd's change-detection hold makes unavailable shows a dash and
    the reason.
  - the hover tooltips;
  - the presets;
  - the "To next shock" and "To next A1 move" buttons;
  - the stored 30-seed evidence table.
- **Step 4 placeholders,** clearly marked:
  - "A1 / A1_cd intelligence panel". It only lists what each policy's `internals` block contains at this step:
    decision step, model fitted or not and its fit count, solver status, forecast and bid grid size, whether
    prices are present, and, for A1_cd, the CUSUM detections and zones on hold. For a policy without
    internals, it shows the stated reason.
  - "What 30 stored seeds say", the existing evidence table with its caveats. The caveats now also state that
    A1_cd is a separate variant, that A2 is not part of the demonstration and never runs together with CUSUM,
    and that BOCPD was not implemented.

No JavaScript library is used, so there is nothing to vendor and no `static/vendor/` folder. Charts and map
are plain SVG built by `static/js/charts.js` and `static/js/map.js`. No web fonts are used (system font
stack), there is no CDN and no runtime network call outside the local server.

**Policy colours.** Each policy has one colour fixed by identity and its own dash pattern:

| Policy | Colour | Dash |
|---|---|---|
| A0 | blue `#1f5fbf` | 7 4 |
| A0_none | orange `#e0701f` | 2 3 |
| NominalPlanner | brown `#8c6d1f` | 12 4 3 4 |
| A1 | teal `#0f9488` | solid |
| A1_cd | violet `#8b5cf6` | 9 3 |

- Checked with the dataviz palette validator over all pairs:
  - lightness, chroma, contrast at least 3:1, and normal-vision separation pass (worst ΔE 15.2);
  - the closest colour-blind pair is A0_none and NominalPlanner: ΔE 6.7 (protan), a WARN. That band is allowed
    only with a second encoding, which every chart has: dash patterns, direct labels and legends (the legends
    draw each line's actual dash).
- A first choice for A1_cd (magenta `#b5338a`) failed the colour-blind check against A1 (ΔE 5.3) and was
  replaced.
- Red stays for demand and shortage, green for served and available.

## 2. Files added or changed (Phase 3)

| File | Status | What |
|---|---|---|
| `prototype/static/index.html` | rewritten | new layout (header, banners, controls, two panels, table, charts, explanation, placeholders) |
| `prototype/static/app.css` | rewritten | light theme, body 16 px, large key figures, no horizontal scroll at 1366 and 1920 px |
| `prototype/static/app.js` | rewritten | state handling, controls, browser timer, rendering, errors, export/import; read-only `window.MAVRYX` hook for the UI test |
| `prototype/static/js/charts.js` | new | SVG line chart (direct labels, shock marks, hover layer), stacked vehicle bars, movement raster, policy colours |
| `prototype/static/js/map.js` | new | eight-zone map per policy, transit lanes, map legend |
| `prototype/engine.py` | changed | `Session.inject_shock(..., start=None)`: a what-if shock may start at the next step or later, never earlier; `UI_DEFAULT`, `TICK_MS`, `evaluated_scenarios()`; `options()` adds `evaluated`, `ui_default`, `tick_ms` |
| `prototype/server.py` | changed | opens on TUNING / A0_none + A1; serves files under `static/` (html, js, css, svg, txt only; never outside the folder); passes `start` to the shock |
| `prototype/cdp.py` | new | minimal headless Edge/Chrome driver (DevTools protocol over one WebSocket, standard library), logs page requests and script errors |
| `prototype/screens.py` | new | `python -m prototype.screens`: the screenshots below |
| `prototype/README.md` | changed | control table, new workflow, file list |
| `tests/test_prototype_phase3.py` | new (25 tests) | default session, scenario flags, tick floors, shock start step, static serving and path safety, no internet URLs in page files |
| `tests/test_prototype_ui.py` | new (18 tests) | browser test (section 5) |
| `results/prototype_screens/*.png` | new (24 files) | screenshots |
| `results/prototype_phase3_report.md` | new | this report |

`start_demo.bat` was not changed. `tests/test_prototype.py` and `tests/test_prototype_engine.py` were not
changed in this phase and still pass.

## 3. What each control does

| Control | Action | Enabled when |
|---|---|---|
| Start | starts the browser timer; each tick calls `POST /api/step` (n = 1), and the next tick is scheduled only after the reply is drawn, so requests never overlap | step 0, not running |
| Pause | stops the timer; a step already in flight completes and is shown; nothing is lost (tested: step, metrics and header unchanged after 1 s paused) | running, or running ahead |
| Resume | restarts the timer from the current step | step > 0, paused, not finished |
| Step → | one step | paused, not finished |
| To next shock | batches of 25 steps until the next scheduled abrupt shock (stops before processing it) | paused, live, a later scheduled shock exists |
| To next A1 move | batches until an A1-family policy repositions, or the end | paused, live, A1 or A1_cd in the run |
| To end | batches of 25 to the horizon; Pause stops it | paused, not finished |
| Tick | 200, 300, 350, 500, 800 or 1200 ms per step. Options below the floor are disabled: 200 ms for 2 policies, 300 ms for 3 to 5, 350 ms on NetworkX | always |
| Scenario | the seven evaluated scenarios (those with stored 30-seed results; NO_SHOCK is left out); a change starts a new run | not waiting for the server |
| Seed | whole number 0 to 2147483647; Enter or leaving the field starts a new run. Anything else shows "Seed must be a whole number…", marks the field invalid and changes nothing | not waiting for the server |
| Policies | 2 to 5 checkboxes; each change starts a new run; the last two ticked cannot be unticked | not waiting |
| Reset | new live run with the shown scenario, seed and policies; also leaves a recorded session and recovers from errors and lost connections | always |
| Preset | fills scenario and seed from the documented presets and starts a new run | always |
| Left / Right | which policies the two map panels show | always |
| Focused policy | whose vehicles the "vehicles per zone" chart shows | always |
| Explanation: Policy, Zone, Look ahead; click a tile | which A1-family policy, zone and horizon the explanation panel shows | always |
| What-if shock: zones, multiplier, start step, duration, Apply | adds a superposition shock (Phase 2 overlay; independent stream per seed, step, zone and multiplier). Invalid values are refused on the page with a message, and also by the server. After applying: the WHAT-IF banner, "+ what-if" in the header, red outline on active zones, a mark on the demand chart, and "no stored counterpart" in the table | paused, live, not finished (disabled while running and in replay) |
| Export | downloads `mavryx_<scenario>_seed<seed>_step<t>.json` (the Phase 2 recording format) | paused |
| Import | loads a recording and replays it through the same controls; RECORDED SESSION banner; shocks, To next shock and To next A1 move disabled; a bad file is refused with the server's reason | paused |

## 4. Screenshots (`results/prototype_screens/`)

All screenshots exist at both 1366x768 and 1920x1080, so there are 24 files, named
`<width>x<height>_<name>.png`. Every one shows a real session from the local server.

| Name | What it shows |
|---|---|
| `01_initial` | default page: TUNING, seed 0, A0_none and A1, step 0 |
| `02_midrun` | after Start, running to about step 45, then Pause |
| `03_whatif_shock` | after a what-if shock in zone B ×6 for 20 steps, 6 steps later: banner, header, red outline |
| `04_scheduled_spike` | maps at step 86, during TUNING's scheduled spike in zone E |
| `04b_scheduled_spike_charts` | the charts at the same step |
| `05_five_policies` | 5 policies at step 95, with A1_cd and A1 on the maps |
| `05b_five_policies_table` | the 5-policy comparison table |
| `05c_five_policies_charts` | the 5-policy charts |
| `05d_explanation_and_placeholders` | the explanation panel and the Step 4 placeholders |
| `06_recorded_session` | the fixture `recording_tuning_seed0_whatif.json` replayed to step 26: RECORDED SESSION and WHAT-IF banners |
| `07_error_state` | after a forced failure |
| `08_fallback_banner` | a server with OR-Tools treated as unavailable |

Two screens use deliberately forced conditions, and the page text says so:

- `07`: one policy's `step` was replaced by a function that raises. This is the real failure path: HTTP 500,
  then the session is marked failed and further steps get 409.
- `08`: the server was started with `BackendInfo(fallback=True)` and the reason text "OR-Tools treated as
  unavailable for this screenshot (forced fallback); the run really uses NetworkX". The run does use NetworkX.

Regenerate with `.venv-ortools\Scripts\python.exe -m prototype.screens` (about 80 s).

## 5. Verification

### Browsers

The tests ran headless in Microsoft Edge 158.0.4370.45 (all tests) and Google Chrome 158.0.8127.38 (smoke
test), on Windows 11 with Python 3.12.10 and OR-Tools 9.15.6755.

### UI test (`tests/test_prototype_ui.py`, 18 tests)

The test starts the server inside the test process, opens a headless browser and drives the page with real
mouse clicks and keyboard input. The one exception is `<select>` elements, which are set by value plus a
change event, because a headless browser cannot open a native dropdown. In order, the tests check:

1. Default session (TUNING, seed 0, A0_none and A1 on the left and right), header, backend text, banners
   hidden, the minimum-two-policies lock, the neutral difference caption, and no script errors.
2. Step, and the tick floor: 200 ms for 2 policies (350 ms on NetworkX).
3. Start, Pause, Resume. The shock button is disabled, and a click on it does nothing, while running. Nothing
   changes during 1 s of pause. Start gives way to Resume after the first step.
4. What-if shock:
   - an invalid multiplier (20) is refused on the page and nothing is sent;
   - a valid shock at a future start step shows the banner, "+ what-if" in the header and "no stored
     counterpart" in the table;
   - the banner is still there after more steps.
5. Scenario change to LARGER_SPIKE (new run, banner cleared).
6. Seed validation: `12x` is refused with a message and the field marked invalid; seed 7 is applied.
7. Five policies:
   - table columns and order;
   - tick floor 300 ms;
   - legends of the unmet chart and the movement history;
   - left/right choice and swap;
   - focused policy;
   - no horizontal scroll;
   - back to two policies.
8. Export, then import:
   - the downloaded file is a valid recording with 7 frames;
   - replay shows the RECORDED SESSION banner with shock controls disabled;
   - stepping through the replay to the end gives a comparison table identical to the live one;
   - "End of the recorded session" is shown;
   - Reset returns to a live run.
9. Importing the Phase 2 fixture: the WHAT-IF banner appears only once replay reaches the shock's start step.
10. Importing a broken file: the server's refusal ("not a valid recorded session") is shown and the live run
    stays.
11. **Determinism through the UI:**
    - Run 1: TUNING seed 3; Start, Pause at step ≥15, wait, Resume, Pause at step ≥30, then To end.
    - Run 2: Reset, then To end directly.
    - The comparison table text, both metrics strips and every policy's final metrics are identical.
    - The same test checks the exhausted horizon: "Run complete" shown, and Step, Start, Resume and To end
      disabled.
12. To next shock stops at step 80 (TUNING onset); To next A1 move stops on an A1 move or at the end; the
    preset "main" loads SHOCK_PLUS_DRIFT seed 8.
13. Forced failure:
    - the error banner shows the message and "Press Reset";
    - all stepping controls are disabled and the status reads "Run stopped after an error";
    - the header is still shown (no blank page);
    - "Reset now" recovers.
14. Layout at 1366×768 and 1920×1080: `scrollWidth ≤ innerWidth`, and body font size at least 16 px.
15. **Offline check:** every request the page made during the whole test (logged from the browser's network
    events) went to `http://127.0.0.1:<port>/` or was a `blob:` download. No script errors.
16. Lost connection: with the server shut down, Step shows "Lost connection to the simulation server…" with
    the recovery steps, and stepping is disabled.
17. Fallback banner (separate server with forced fallback): banner text, "(FALLBACK)" in the header, tick
    floor 350 ms, stepping works.
18. Chrome smoke: Start, Pause, Step, five policies, no horizontal scroll, no outside requests, no script
    errors.

**How the browser test skips.** If no browser is installed, all 18 tests skip with: "no headless browser found
(Edge or Chrome); install one or set MAVRYX_BROWSER to its path". This was checked by simulating an empty
browser list. `test_prototype_phase3.py::test_page_loads_nothing_from_the_internet` also checks that no page
file contains an `http(s)://` URL, `@import` or web-font reference.

### Test results

Each suite was run separately; the two sets of figures are not combined, and are not comparable with the
historical counts (233 at `integration-v1`, 250 at the earlier merge).

| Suite | Passed | Failed | Skipped | Time |
|---|---|---|---|---|
| (a) Pre-existing suite: every file in `tests/` except `tests/test_prototype*.py` | 250 | 0 | 0 | 101 s |
| (b) Prototype tests, all four files | 162 | 0 | 0 | 195 s |

The prototype figure breaks down as:

| File | Tests |
|---|---|
| `test_prototype.py` | 36 |
| `test_prototype_engine.py` | 83 |
| `test_prototype_phase3.py` | 25 |
| `test_prototype_ui.py` | 18 |

Both runs were the final runs, after the last code change, with OR-Tools available. On a machine without
OR-Tools, the tests that need it report as skipped. On a machine without Edge or Chrome, the 18 browser tests
report as skipped.

**Repeatability.** After the last test fix (the import-error test was checking before the page had read the
file), the UI test passed in 9 consecutive full runs (18/18 each). One earlier run, made before that fix,
ended with `ConnectionAbortedError` (WinError 10053) on the browser connection in 5 tests. It was not
reproduced, and its cause is not established. The screenshot script exited 0 in 5 of its last 6 runs. The
other run's output was filtered and not kept, so whether it failed is not known.

### In-browser cost per step

This measures 5 policies on OR-Tools, TUNING seed 0, steps 151–190, from the click to the page being
redrawn, through the headless driver:

| Measure | Median | p95 | Max |
|---|---|---|---|
| Click to redrawn | 118 ms | 167 ms | 407 ms |
| Network request alone (fetch plus JSON parse) | 65 ms | 113 ms | 347 ms |

The state at step 190 is 177 KB. The 300 ms tick floor for 3 to 5 policies leaves room at the median and at
p95. The forecaster refits every 20 steps from step 40, and those steps take longer; the timer then waits for
the reply instead of piling up requests.

## 6. Remaining UI issues

1. **Crowded transit labels.** When several lanes meet at one tile (e.g. F→C and C→E at the same time), their
   "→X in k" labels can sit close together. They stay readable thanks to the white halo, but at peak load the
   map is busy.
2. **Short scroll at 1366×768.** Seeing the metrics strip under the maps needs a short scroll; an open what-if
   panel pushes the maps further down. There is no horizontal scroll.
3. **Two step numbers.** The header counts processed steps ("95 / 200"), while the explanation panel names the
   0-based index of the last decision ("Decision made at step 94"). Both are correct but may confuse; harmonise
   in Step 4.
4. **Mouse-only tooltips.** Per-step hover tooltips need a mouse; there is no keyboard equivalent for past
   steps. Current values are always in the table.
5. **Slow import feedback.** Importing a large recording (5 policies × 200 steps is about 5.4 MB) takes about
   2 s with only disabled controls as feedback.
6. **Replay and the policy boxes.** In replay, the policy checkboxes show the recording's policies. Changing
   one leaves the replay and starts a live run (by design, stated in the banner).
7. **Thin raster cells.** On LONG_HORIZON_REPEATED (600 steps), movement-history cells are under 1 px wide at
   1366 px, so single steps are not distinguishable.
8. **Full redraw.** The page redraws its SVG each step. No flicker was seen in headless runs, but it was not
   measured on a slower presentation laptop.
9. **No projector check.** Contrast and sizes follow the brief but were not checked on a real projector.
10. **Start vs Resume.** After the first step, Start is disabled and Resume continues the run. A new run starts
    with Reset.
11. **Unconfirmed one-offs.** The single `ConnectionAbortedError` UI run and the one unconfirmed screenshot run
    described in section 5.

## 7. Commands

From the project root `D:\iitb project\MAVRYX`:

```powershell
# start the demonstration (opens http://127.0.0.1:8765/)
.\start_demo.bat
.\.venv-ortools\Scripts\python.exe -m prototype --backend auto

# prototype tests, including the browser test (skips without Edge/Chrome)
.\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype.py tests/test_prototype_engine.py tests/test_prototype_phase3.py tests/test_prototype_ui.py -q -rs

# browser test only; another browser: $env:MAVRYX_BROWSER = "C:\path\to\chrome.exe"
.\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype_ui.py -q -rs

# pre-existing suite only
.\.venv-ortools\Scripts\python.exe -m pytest tests -q --ignore-glob="tests/test_prototype*.py"

# screenshots into results/prototype_screens/
.\.venv-ortools\Scripts\python.exe -m prototype.screens
```

## 8. Changes outside the prototype

None. `git status` shows no tracked file modified except `results/day4_summary.md`, which was already
modified before Phase 2 began. The new files are all under `prototype/`, `tests/test_prototype*.py`,
`results/prototype_screens/` and this report. The frozen A1 and A2 configuration files are unchanged
(`git diff` empty). Nothing was committed.
