# MAVRYX demo runbook (Techfest finals, 15–18 Dec 2026)

One page for whoever runs the laptop. Everything below was tested on the team laptop (Windows 11,
Python 3.12.10, Edge) on 8 Dec 2026 unless it says **untested**.

## 1. The day before, and again 30 minutes before

| ✓ | Check | How |
|---|---|---|
| ☐ | **Mains power** connected and charging | Battery icon shows the plug. On battery, Windows may slow the CPU and sleep sooner. |
| ☐ | **Sleep and hibernate off while plugged in** | Settings → System → Power → Screen and sleep: all "When plugged in" values = **Never**. Or, in a Command Prompt: `powercfg /change standby-timeout-ac 0`, `powercfg /change hibernate-timeout-ac 0`, `powercfg /change monitor-timeout-ac 0`. (The commands were **not run** during testing; they change this laptop's settings.) |
| ☐ | **Notifications off** | Settings → System → Notifications → **Do not disturb** on. Close chat, mail and update pop-ups. |
| ☐ | **Display** | Projector connected and set to *Duplicate* (Win + P) or *Second screen only*. Resolution 1366×768 or 1920×1080; both were tested on the laptop screen. **Untested: a real projector.** |
| ☐ | **Self-check passes** | Double-click `demo_selfcheck.bat`. Takes about 15–20 s. It must end with **RESULT: PASS**. A one-page summary is saved in `prototype\logs\`. |
| ☐ | **Full test run** | `start_demo.bat`, then run the whole demo once end to end (section 4). Then `demo_stop.bat`. |
| ☐ | **Browser** | After `start_demo.bat` opens the page: **F11** for full screen, **Ctrl + 0** to reset zoom, then **Ctrl + plus** once or twice if the room is large. Or use presenter mode (below). |
| ☐ | **Backup** | The bundle ZIP and the Python 3.12 installer on a USB stick (section 6). |

Why sleep matters: during testing the laptop entered Modern Standby twice. Three requests then took 331–710 s, one
of them a plain export. The Windows System log matches the stalls to the second (Step 4 report). The
software was waiting for the machine to wake. It was not a software fault.

## 2. Start, stop, restart

All files are in the project folder. Double-click them; no typing is needed.

| File | What it does |
|---|---|
| `start_demo.bat` | Checks Python and the packages and finds a free port (8765, or the next free one). It starts the server, waits until it answers and opens the browser. The window prints the address, the mode, the solver, whether it fell back, the log file and how to stop. **Keep this window open**; closing it stops the demo. |
| `demo_stop.bat` | Shuts the server down cleanly. If it does not stop within 10 s, it ends the process. It says "Stopped cleanly" or "Stopped (the process had to be ended)". |
| `demo_restart.bat` | Stop, then start. Took under 4 s in testing; the limit is 30 s. |
| `demo_recorded.bat` | Starts **recorded mode**: saved sessions only, no live engine. Use it if the live engine will not start. |
| `demo_selfcheck.bat` | The checks from section 1. |
| `demo_install_offline.bat` | Only on a new laptop: installs the packages from `prototype\wheelhouse` without internet (section 6). |

If `start_demo.bat` is run while the demo is already running, it opens the running demo and starts nothing new.

**Presenter mode:** open `http://127.0.0.1:8765/?present=1`, or run `start_demo.bat --present`. It uses larger
type and hides the debug controls (tick speed, Export/Import, pipeline details, footer). Everything else
works the same.

**Keys** (when the cursor is not in a text box): **Space** = start / pause, **N** = one step, **R** = reset.

**Demo library** (setup row, *Demo library (recorded sessions)* → **Load**): five saved runs, all made with
OR-Tools at commit 0e54504:

1. TUNING, seed 0: A0_none vs A1. The default story.
2. LARGER_SPIKE, seed 7: A0 vs A1.
3. SHOCK_PLUS_DRIFT, seed 8: A0 vs A1.
4. SHOCK_PLUS_DRIFT, seed 18: all five policies.
5. A what-if shock on TUNING seed 0: zone B ×6 from step 40 for 20 steps. This is **not** an evaluated
   scenario.

Recordings 1–4 end on exactly the values in the stored evaluation. Press **Reset** to leave a recording and
return to a live run.

## 3. What each banner means

| Banner | Meaning | What to say / do |
|---|---|---|
| *(no banner)* | Live engine, OR-Tools solver. | The normal case. |
| **SOLVER FALLBACK** (yellow) | OR-Tools could not be loaded, so this run uses NetworkX. | The demo still works. The page enforces a minimum of 350 ms per step. Stored figures remain OR-Tools runs; a live NetworkX run can end a few units away from them, because the two solvers can pick different equally good plans. In testing, 32 of 42 cells matched exactly. |
| **RECORDED SESSIONS ONLY** (yellow) | The server was started in recorded mode: `demo_recorded.bat`, or automatically because numpy, pandas or networkx could not be loaded. | Choose a run from the Demo library. Scenario, seed and policies cannot be changed. The "Solver backend" in the header is the solver the recording was made with; nothing is solved now. |
| **RECORDED SESSION** (dark blue) | A saved replay is on screen. | No policy code is running and what-if shocks cannot be added. Press Reset to return to a live run (or to replay it, in recorded-only mode). |
| **WHAT-IF SHOCK** (red) | The run contains an injected shock. | It is not an evaluated scenario and has no stored counterpart. |
| *Lost connection to the simulation server…* | The page cannot reach the server. | See "Server stopped" below. |

Fixed wording rules for the talk: approximate unit prices are **coordinator outputs**; A2 and CUSUM never
run together; BOCPD was **not** implemented; never say A1 "wins". Use the stored results panel and its
intervals.

## 4. A full test run (about 5 minutes)

1. `demo_selfcheck.bat` → PASS.
2. `start_demo.bat` → the browser opens on TUNING seed 0, A0_none vs A1.
3. Space (play), Space (pause), N a few times, then **To next shock** and **To end**.
4. Load library item 4 (five policies), then **To end**.
5. Press R (back to live), scroll to *What the stored 30-seed results show*.
6. `demo_stop.bat` → "Stopped cleanly".

## 5. If X happens

| Problem | What to do |
|---|---|
| **Server will not start** (window shows "Cannot start…" or closes) | Read the last lines of the window; it says why. Run `demo_selfcheck.bat`. If a package is missing, run `demo_install_offline.bat`. To show the demo now, use **`demo_recorded.bat`**. If the live engine cannot load, `start_demo.bat` switches to recorded mode by itself and says so. |
| **SOLVER FALLBACK banner** | Carry on (section 3). For OR-Tools again: `demo_stop.bat`, `demo_install_offline.bat`, `start_demo.bat`. |
| **Blank page** | Press **Ctrl + F5**. Check the start window is still open and shows "MAVRYX demo is running". If it closed, run `start_demo.bat`. If the page is still blank, run `demo_restart.bat`. |
| **Steps are slow** | Check the laptop is plugged in and did not sleep (section 1). A step request normally takes 24–49 ms (median; 95th percentile 42–87 ms). Steps where a forecaster refits take up to about 230 ms (`results/final_tables.md` section 6). The page then waits for the tick: 200 ms for 2 policies, 300 ms for 3–5, 350 ms on NetworkX. [corrected 8 Dec 2026] On NetworkX the page never goes faster than 350 ms per step; that is intended. If it stays slow, `demo_restart.bat`, or switch to a Demo library recording. |
| **Browser crashed or was closed** | Open the address shown in the start window again, e.g. `http://127.0.0.1:8765/`. The run lives in the server, so the page comes back at the same step (tested: the browser was ended at step 12, reopened at step 12 and continued). |
| **Server stopped** ("Lost connection…") | Run `start_demo.bat` again, then press Reset in the page (or reload). |
| **Port busy** | Nothing to do: `start_demo.bat` uses the next free port and prints the new address (tested). If 20 ports are busy, restart the laptop. |
| **"The demo is already running"** | A demo started earlier is still running; the browser opens it. To start fresh, run `demo_restart.bat`. |
| **Wrong scenario or seed on screen** | Check the header (SCENARIO, SEED). Pick the right **Preset** or Demo library item, or set Scenario and Seed and press Reset (R). A seed that is not a whole number blocks Reset, and the page says so. |
| **Live engine misbehaves during the talk** | Switch to the Demo library, or run `demo_stop.bat`, then `demo_recorded.bat`. The recordings need no solver and no numpy. |
| **Laptop fails completely** | Second laptop with the bundle (section 6). **Untested on a second laptop.** |

Logs: the server log path is printed at start (normally `prototype\logs\server.log`). Self-check summaries are
saved in `prototype\logs\selfcheck_*.md`.

## 6. On another laptop (offline bundle)

Needs **Python 3.12, 64-bit, Windows 10/11** installed first; Python is not in the bundle. Other versions are
not supported: the wheels are cp312 / win_amd64.

1. Copy `MAVRYX_demo_<date>.zip` from `prototype\dist\` and extract it to a short path, e.g. `C:\MAVRYX_demo`.
   The research modules, frozen configs and stored results come out read-only on purpose.
2. Double-click `demo_install_offline.bat`. It creates `.venv-demo` from the wheelhouse with no internet. Took
   20 s in testing.
3. Double-click `demo_selfcheck.bat` → PASS, then `start_demo.bat`.

Tested on this laptop from a fresh extraction with a new virtual environment: offline install, self-check PASS,
201 prototype tests passed. **Untested: a second physical laptop.**
