# MAVRYX prototype, Step 5: reliable start-up, offline bundle, recorded fallback, final verification

8 December 2026. Team laptop: Windows 11 Home 10.0.26200, Python 3.12.10 (`.venv-ortools`), numpy 2.5.2,
pandas 3.0.6, networkx 3.6.1, ortools 9.15.6755, pytest 9.2.0, Edge (headless) for the browser tests. Git HEAD
`0e54504` (6 Dec 2026), working tree not clean (section 9). Nothing was committed.

Every number below comes from a command run on this laptop on 8 December. Anything not run is marked
**untested**.

## Summary

| Task | Result |
|---|---|
| A. One-command start | `start_demo.bat`, `demo_stop.bat`, `demo_restart.bat`, `demo_recorded.bat` and `demo_selfcheck.bat` work through `cmd /c`. Tested: port switch, "already running", token-protected stop, stale run file, automatic recorded mode when numpy cannot load. Restart via `demo_restart.bat` took 2.0 s. |
| B. Self-check | 10 checks, PASS in 10–19 s, one-page summary in `prototype/logs/`. |
| C. Recorded sessions | 5 sessions in `prototype/recorded/` with a hashed manifest. Recordings 1–4 end on exactly the stored values. Shown in the Demo library menu. A subprocess test confirms loading imports no policy, solver, numpy or pandas code. |
| D. Presenter helpers | Space / N / R keys and `?present=1`; both covered by browser tests. |
| E. NetworkX fallback | Forced with `MAVRYX_BLOCK_ORTOOLS=1`: fallback banner, 350 ms floor (measured), results-panel note and Oracle note all verified. Parity on NetworkX is 32 of 42 cells, explained below. Latency re-measured. |
| F. Offline bundle | `prototype/make_bundle.py` → 50.8 MiB ZIP with 16 wheels. From a fresh extraction with a new venv: offline install (no index), self-check PASS, all prototype tests pass. |
| G. Runbook | `prototype/RUNBOOK_demo.md`. |
| H. Final verification | Pre-existing suite **250 passed**. Prototype tests **203 passed, 5 skipped** (soak gated). Soak **5 passed**. Extended parity **42 of 42** on OR-Tools. Frozen configs identical to HEAD. |
| I. Optional paired study | Not attempted. |

Files changed outside `prototype/`, `tests/test_prototype*.py`, `start_demo.bat`, `demo_*.bat` and the two new
reports: **none**. The screenshots are new files in `results/prototype_screens/` (`*_p5_*.png`).

## A. One-command start that fails safely

`start_demo.bat` locates Python via `prototype\bin\find_python.bat`, trying in order `.venv-ortools`,
`.venv-demo`, `py -3.12` and `python`. It then runs `python -m prototype.launch`, which:

1. prints the Python version and whether numpy, pandas, networkx and ortools import, with versions;
2. if a demo started this way is already running (run file `prototype/run/demo.json` plus a live PID), opens it
   and exits without starting a second one;
3. picks the mode:
   - live normally;
   - **recorded** on request (`demo_recorded.bat` or `--recorded`);
   - recorded automatically when numpy, pandas or networkx cannot be imported, with a printed warning;
   - if only OR-Tools is missing, live on NetworkX, with a warning;
4. uses port 8765, or the next free port of the following 19, and prints the change;
5. starts the server with a random shutdown token. If the live engine raises during start-up it falls back to
   recorded mode; if the server does not answer `/api/health` within 30 s it shuts down and exits 1, leaving
   nothing running;
6. writes the run file, opens the browser (`?present=1` with `--present`) and prints the address, mode, solver,
   fallback status, log path and how to stop;
7. on Ctrl+C or `demo_stop.bat` it shuts the server down, removes the run file and prints "Stopped".

`demo_stop.bat` (`python -m prototype.control stop`):
- posts `/api/shutdown` with the token, waits 10 s, and only then ends the process tree (`taskkill /T /F`);
- removes the run file and confirms the port is free;
- says "not running" when nothing runs, clears an out-of-date run file, and says so when port 8765 hosts a
  MAVRYX server that it did not start.

`/api/shutdown` without the token, or with a wrong one, returns 403 (tested). `demo_restart.bat` is stop then
start; `demo_selfcheck.bat` runs the self-check.

All .bat files are ASCII with CRLF line endings and use no PowerShell (tested). `MAVRYX_NOPAUSE=1` stops them
waiting for a key; the tests use it.

**Tested** (`tests/test_prototype_phase5.py`; processes started as on demo day, each test with its own run
folder):

| Behaviour | Result |
|---|---|
| `start_demo.bat` then `demo_stop.bat` (through `cmd /c`) | server answers; "Stopped cleanly"; launcher exit 0; run file removed |
| `demo_restart.bat` | new server answering **2.0 s** after the restart began (limit 30 s); the first launcher exited 0 |
| `demo_recorded.bat` | `/api/health` mode `recorded`; clean stop |
| numpy, pandas, ortools and networkx all blocked (`MAVRYX_BLOCK_IMPORTS`) | starts in RECORDED mode, says why, serves all 5 library sessions, refuses live reset with a clear message |
| `--live-only` with numpy blocked | exit 1, "Cannot start the live engine…", nothing left running |
| port busy (socket held by the test) | "Port N is busy (another program); using port M instead" |
| second start while running | "already running", nothing new started, same PID in the run file |
| stale run file (dead PID) | "removed an out-of-date record of an earlier run" |
| restart through the launcher | under 4 s in total |

**Untested:**
- a real double-click in Explorer; the tests run the same files through `cmd /c` with full paths;
- the browser actually opening, since every automated test uses `--no-browser` so no windows open on the
  desktop;
- closing the console window with the mouse. That ends the process; the stale run file left behind is
  cleared by the next start (tested).

## B. Self-check (`demo_selfcheck.bat`, `python -m prototype.selfcheck`)

Ten checks, each PASS / WARN / FAIL / SKIP, with a one-page Markdown summary in
`prototype/logs/selfcheck_<time>.md`:

1. Python version;
2. package versions;
3. which solver backend loads;
4. the five frozen configs, present with hashes, compared with `prototype/expected_hashes.json` and with git
   HEAD;
5. the 10 stored result files the page reads;
6. the offline assets: the 5 page files have no external references, and the 7 library files' hashes are
   checked;
7. schema validation of a live state and of a library recording;
8. parity on 9 stored cells in 3 scenarios: A0_none, A1, A0, A1_cd, NominalPlanner and the Oracle;
9. a 60-step latency run (SHOCK_PLUS_DRIFT seed 8, 5 policies + Oracle);
10. whether port 8765 is free.

Results on this laptop:

| Where | Result | Time | Latency (median / p95 / max) |
|---|---|---|---|
| project, `.venv-ortools` | PASS, 9/9 parity | 13 s | 19 / 30 / 64 ms |
| final bundle, fresh `.venv-demo` | PASS, 9/9 parity | 9–10 s | 18 / 29 / 62 ms |

In a bundle there is no git checkout, so check 4 compares with `expected_hashes.json` only and says so.

## C. Recorded sessions and the Demo library

`python -m prototype.make_library` recorded five sessions on OR-Tools at commit `0e54504` (tree not clean; the
manifest records this). Each is a gzip JSON file in `prototype/recorded/`, listed in `manifest.json` with its
scenario, seed, policies, backend, commit, tree status, SHA-256, size, recording time, end values and the stored
end values.

| id | Run | End: unmet incl. waiting (stored) |
|---|---|---|
| `tuning_default` | TUNING 0, A0_none vs A1 | A0_none 13 (13), A1 12 (12), Oracle 13 (13) |
| `larger_spike` | LARGER_SPIKE 7, A0 vs A1 | A0 24 (24), A1 24 (24), Oracle 21 (21) |
| `shock_plus_drift` | SHOCK_PLUS_DRIFT 8, A0 vs A1 | A0 9 (9), A1 5 (5), Oracle 3 (3) |
| `five_policies` | SHOCK_PLUS_DRIFT 18, all five | A0 31, A0_none 25, NominalPlanner 23, A1 23, A1_cd 23, Oracle 14 (all equal to stored) |
| `whatif_shock` | TUNING 0, A0_none / A1 / A1_cd, **what-if** zone B ×6 from step 40 for 20 steps | A0_none 10, A1 10, A1_cd 10, Oracle 9; no stored counterpart, labelled what-if |

The library also holds a snapshot of the stored-results panel (`results.json`) and the page options
(`options.json`), both hash-checked, so recorded-only mode needs no pandas.

- **Page:** a *Demo library (recorded sessions)* menu with **Load** in the setup row replays a session with
  the RECORDED SESSION banner. Reset returns to a live run; in recorded-only mode it replays the session.
- **No policy code:** a subprocess (`python -I`) loads and replays all five recordings to step 200, then
  confirms that no module from numpy, pandas, ortools, networkx, agents, forecasting, optimization,
  environment, evaluation, review or earlywarn was imported (`test_library_loads_without_policy_code`).
- **Tamper test:** a changed recording is refused with "does not match its manifest hash".
- **Recorded mode switch:**
  - `demo_recorded.bat` or `start_demo.bat --recorded`, and automatic recorded mode when the live engine
    cannot load;
  - the page then shows a RECORDED SESSIONS ONLY banner with the reason;
  - it disables scenario, seed, preset and policy choices, and offers the library.

## D. Presenter helpers

- Keys: Space = start / pause, N = one step, R = reset, listed at the start of the help line. They are ignored
  while typing in a field, and Space on a focused button presses that button.
- `?present=1`:
  - body font 1.2× larger, with larger header facts, metrics and tables;
  - hides the debug details: Tick, the Session label, Export, Import, pipeline details and footer.

Browser tests (`test_keyboard_shortcuts_and_help_line`, `test_present_mode`):
- N steps; Space starts and pauses, and play stops;
- an "n" typed into the seed box does not step. It leaves the seed invalid, which correctly blocks R, and R
  resets once the seed is fixed;
- in present mode the font is larger, all `.debug` elements are hidden, the main controls remain, and the keys
  work.

Screens: `results/prototype_screens/*_p5_03_present_mode.png`.

## E. NetworkX fallback path

The switch is `MAVRYX_BLOCK_ORTOOLS=1`, a meta-path import block in `prototype/__init__.py`, so `import ortools`
raises ImportError. The coordinator imports OR-Tools lazily, so this is a true fallback:
`select_backend("auto")` reports active `networkx`, fallback True.

`test_forced_networkx_fallback` (launcher in a subprocess) and `test_networkx_fallback_page` (browser) verified:

- the launcher prints `ortools: NOT AVAILABLE (…)` and `Solver: networkx - FALLBACK`;
- `/api/health` and every state report `networkx`, fallback true;
- the page shows the **SOLVER FALLBACK** banner;
- the tick floor is 350 ms: `minTick()` = 350, and at the fastest setting the measured play rate stayed at or
  below 1 step per 350 ms;
- the results panel shows "This live run uses NetworkX (OR-Tools is not available here). Every stored figure in
  this section comes from OR-Tools runs…" (screen `*_p5_08_networkx_results_note.png`);
- the Oracle line works: a 200-point reference series on `networkx`, with stored value withheld and the reason
  naming OR-Tools. The note under the charts explains that the two solvers can return different plans
  (`*_p5_07_networkx_oracle_note.png`).

**Parity on NetworkX** (`python -m prototype.parity --backend networkx`, same 42 cells as section H): **32 of 42**
equal.

| Cell | NetworkX | Stored (OR-Tools) |
|---|---|---|
| COLLAPSE 7, NominalPlanner | 4 | 5 |
| COLLAPSE 7, A1_cd | 2 | 3 |
| GRADUAL_DRIFT 11, Oracle | 22 | 28 |
| LARGER_SPIKE 3, NominalPlanner | 35 | 39 |
| LONG_HORIZON_REPEATED 27, NominalPlanner | 36 | 35 |
| LONG_HORIZON_REPEATED 27, Oracle | 17 | 22 |
| MULTI_ZONE_SIMULTANEOUS 22, NominalPlanner | 20 | 21 |
| MULTI_ZONE_SIMULTANEOUS 22, Oracle | 14 | 10 |
| SHOCK_PLUS_DRIFT 18, Oracle | 17 | 14 |
| TUNING 0, Oracle | 8 | 13 |

**Explanation.** The differences go both ways, and they fall on the Oracle (5 of 7 scenarios) and
NominalPlanner (4), the policies that call the flow solver for the most decisions. A0 and A0_none matched
everywhere. When a min-cost-flow problem has several optimal plans, OR-Tools and NetworkX can return different
ones. From that step on the vehicles are in different places, and the run diverges. This is expected and is not
a fault. It is why the page says stored figures are OR-Tools runs. Day 4's evaluation stored both backends
(`results/day4_eval/{networkx,ortools}`).

**Latency on NetworkX, with the Oracle.** Source: `python -m prototype.benchmark --backends networkx --reference
both`. Saved in `prototype/logs/benchmark_networkx_20261208.md`; this run overlapped a parity run, and an
earlier run on an idle machine was a few ms lower.

| Setup (TUNING seed 0) | HTTP step median / p95 / max | Tick on refit steps (median / max) |
|---|---|---|
| 2 policies | 23.7 / 41.7 / 74.6 ms | 60.5 / 77.3 ms |
| 2 policies + Oracle | 26.6 / 42.3 / 82.2 ms | 58.7 / 80.7 ms |
| 5 policies | 45.3 / 74.8 / 151.9 ms | 119.0 / 161.1 ms |
| 5 policies + Oracle | 48.8 / 86.7 / 163.1 ms | 124.2 / 161.3 ms |

On this laptop NetworkX is not slower than the OR-Tools figures of Step 4 (5 policies + Oracle: 57.3 / 95.5 ms).
Every figure is well under the 350 ms floor.

## F. Offline bundle

`python -m prototype.make_bundle`:

1. **Discovery.** A separate Python process runs the demo's workload under an audit hook: all 7 scenarios with
   five policies and the Oracle, one full run, a what-if shock, a NetworkX run, the results panel, the library
   and the self-check data. It records the research modules imported and the project files opened.
   - Research packages: `agents`, `environment`, `evaluation`, `forecasting`, `optimization`, `review`, copied
     whole (`.py` only).
   - Data: the 5 frozen configs and 10 stored result files.
2. **Pinned requirements.**
   - `prototype/requirements-demo.txt`: absl-py 2.5.1, immutabledict 4.3.1, networkx 3.6.1, numpy 2.5.2,
     ortools 9.15.6755, pandas 3.0.6, protobuf 6.33.6, python-dateutil 4.0.0, typing_extensions 4.16.0,
     tzdata 2026.6.
   - `prototype/requirements-tests.txt`: pytest 9.2.0 and its 5 dependencies.
3. **Wheels.** `pip download --only-binary=:all: --platform win_amd64 --python-version 3.12` gives 16 wheels
   (48.6 MiB) in `prototype/wheelhouse/`. Internet is used here only; nothing at demo time.
4. **The ZIP**, in `prototype/dist/`, holds:
   - the research packages and data, marked read-only;
   - the whole of `prototype/` except logs, run files, dist and caches;
   - the six demo .bat files and `tests/test_prototype*.py`;
   - `README_BUNDLE.txt` and `BUNDLE_MANIFEST.json` (SHA-256 of every file, build Python, git HEAD, tree
     status, pinned versions, wheel list).

   A `.sha256` file and a copy of the manifest sit next to the ZIP.

**Final bundle:** `prototype/dist/MAVRYX_demo_20261208_194418.zip` (50.8 MiB, 129 files), SHA-256 `a7edb712f5d923866a1f60355513a64747ade2a5b70d01f57884ee8d78299c12`.
`prototype/dist/LATEST.txt` names it. The three earlier builds in the folder must not be used:
- `…_191118` was built before a discovery fix and has no runtime wheels;
- `…_191146` and `…_192204` are superseded: the first has no runbook, the second lacks the last test added.

They were left in place, not deleted.

**Verification**, on this laptop, from a new empty folder:

| Step | Result |
|---|---|
| Extract with the Windows ZIP handler that Explorer uses | all files present; research modules and frozen configs come out **read-only** |
| Every file against the manifest SHA-256 | all equal |
| `demo_install_offline.bat tests`: base Python 3.12 (`py -3.12`), new `.venv-demo`, `pip install --no-index --find-links prototype\wheelhouse`, with `PIP_NO_INDEX=1` and `.venv` folders removed from PATH | installed in about 20 s, exit 0 |
| `demo_selfcheck.bat` in the bundle | **PASS**, 9 s, 9/9 parity |
| `pytest tests` in the bundle | **203 passed, 5 skipped (the 5 soak tests); 2739 s, because the laptop was in Modern Standby 19:46:42–20:28:39 during the run. Self-check afterwards: PASS, 10 s** |

**Requirements.**
- Python must already be installed on the target machine; the bundle does not contain Python.
- Supported: Python 3.12, 64-bit, Windows 10/11. The wheels are cp312 / win_amd64.

**Untested:**
- other Python versions;
- 32-bit or ARM Windows;
- a second physical laptop.

## G. Runbook

`prototype/RUNBOOK_demo.md` covers:
- the pre-flight checklist: mains power, sleep and hibernate off (Settings path and `powercfg` commands, which
  were not run here), Do not disturb, display, F11 and zoom, self-check, a full test run, USB backup;
- start, stop and restart, and presenter mode, keys and the Demo library;
- what each banner means and what to say;
- a 5-minute rehearsal;
- an "if X happens" table: server will not start, fallback banner, blank page, slow steps, browser crash,
  server stopped, port busy, already running, wrong seed, live engine misbehaving (switch to recorded), laptop
  failure;
- the offline bundle.

It states that the three slow requests in Step 4 were the laptop in Modern Standby. The **browser-crash** advice
was tested (`test_browser_crash_reopen_continues_the_same_run`): the whole browser process was ended at step 12,
and a new browser opened at the same step and run and continued.

## H. Final verification

Each suite was run separately in the project with `.venv-ortools`. None is mixed with the historical 233/250.

| Suite | Command | Result |
|---|---|---|
| Pre-existing (non-prototype) tests | `pytest tests --ignore-glob="*test_prototype*"` | **250 passed** (49 s) |
| All prototype tests | `pytest tests/test_prototype*.py` | **203 passed, 5 skipped** (241 s); the 5 skipped are the soak tests |
| Soak | `MAVRYX_SOAK=1 pytest tests/test_prototype_soak.py` | **5 passed** (694 s, of which 379 s the laptop was in Modern Standby, 19:35:21–19:41:40; about 315 s awake, as in Step 4) |
| Prototype tests inside the final bundle | `pytest tests` in the extracted bundle | **203 passed, 5 skipped (the 5 soak tests); 2739 s, because the laptop was in Modern Standby 19:46:42–20:28:39 during the run. Self-check afterwards: PASS, 10 s** |

Prototype tests by file:
- `test_prototype.py`, `test_prototype_engine.py` and `test_prototype_phase3.py`: earlier steps;
- `test_prototype_phase4.py`: 18;
- `test_prototype_ui.py`: 22;
- `test_prototype_phase5.py`: **19, new**;
- `test_prototype_soak.py`: 5.

**Extended parity** (`python -m prototype.parity`, OR-Tools; `prototype/logs/parity_ortools_20261208_190802.md`):
**42 of 42 cells equal**, covering 7 scenarios × (A0, A0_none, NominalPlanner, A1, A1_cd, Oracle), one seed per
scenario. The cells are listed in `results/prototype_final_state.md`.

**Frozen configs vs git HEAD:** all five are tracked, with no diff against HEAD, and their git blob IDs equal
HEAD's (listed in the final-state file).

**Screenshots:** `python -m prototype.screens --set 5` produced 16 files, `{1366x768,1920x1080}_p5_01…08`: live
page with the library menu, five-policy library replay, present mode, recorded-only mode, its results snapshot,
the NetworkX fallback banner, the Oracle note and the results note. No page errors.

## Remaining risks

1. **Machine sleep.** The laptop entered Modern Standby three more times today during test runs (19:29:34–19:30:03,
   19:35:21–19:41:40 with reason "Idle Timeout", and 19:46:42–20:28:39). All tests still passed; only the
   run times grew. Sleep must be off on demo day (runbook section 1).
2. **Untested hardware:** a projector, a second laptop, other Python versions.
3. **OR-Tools blocked by Windows Application Control**, as happened earlier on this machine. The fallback is
   tested, but single runs then differ from the stored figures (32 of 42 cells equal), so the presenter must
   say so.
4. **The bundle reflects an uncommitted tree** (`git_tree_clean: false` in the manifest). If files change
   later, rebuild with `python -m prototype.make_bundle`. The library manifest likewise records the tree
   state at recording time.
5. **Real double-click and browser opening** were not exercised by automated tests (section A).
