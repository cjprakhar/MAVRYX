# MAVRYX Step 7: errata and reconciliation before the commits

8 December 2026. Environment: `.venv-ortools` (Python 3.12.10, numpy 2.5.2, pandas 3.0.6, networkx 3.6.1,
ortools 9.15.6755, pytest 9.2.0). Git HEAD `0e54504` (master). **Nothing committed or pushed**; waiting for
`APPROVE COMMITS`.

**Not touched:**
- the simulator, policies, coordinator and frozen configs;
- non-prototype tests, all existing result files (CSV, JSON, logs, `results/day*_summary.md`, Day 2 and Day 3 reports, earlier phase reports);
- prototype code and the page.

Day 4 was not rerun and nothing was deleted. All numbers below come from stored files or from runs made in this
step; anything unverified is marked.

## A. Errata (`results/errata.md`, new)

Six items. Each gives the original wording with file:line, what the stored data support, and the corrected wording.

| # | Item | Finding |
|---|---|---|
| E1 | "~90% of the Oracle's advantage is anticipation" | The current-rate Oracle recovers **8.5%** of the gap at the Oracle's own move cost 0.1 (20.00 vs A0_none 20.47 vs full Oracle 14.97; tuning seeds 1000-1029, OR-Tools). 19.90 (10.3%) is the best of four move costs. The rest of the gap includes knowledge of the realised Poisson noise, so it is not all shock anticipation. |
| E2 | Day 4 evaluation "not run" | It was run on 6 Dec 2026, with the hypotheses committed first (0e54504 at 06:45; the run started 07:22). It used `results/day4_eval/scripts/run_eval.py`: 6300 runs per backend, plus the exploratory false-alarm sweep (750 runs per backend). H1 and H3 inconclusive; H2 and H4 supported. |
| E3 | "Multi-step beats myopic planning" listed as tested | Not tested. A1_horizon1 makes 0 repositioning trips and equals A0_none in 210 of 210 runs. The ablation therefore repeats A1 vs A0_none (6 ties, 1 loss on LARGER_SPIKE) and says nothing about look-ahead. |
| E4 | Day 2 "A0_none ties A1 in 5 of 7" | 6 of 7. One loss, LARGER_SPIKE −1.07 [−2.23, −0.07], which is borderline. |
| E5 | Prototype README "about 0.4 units per run" | **0.37 repositioning trips per run** on SHOCK_PLUS_DRIFT: 11 trips in 30 runs, in 9 of them (`repo_trips` 0.3667 in `results/day3_7scen_table.csv`; `reposition_trips` in `results/day3_combined_7scen.csv`). The adjoining claim "only 2 repositioning moves while a spike was active" could not be verified from any stored file and was removed. |
| E6 | Step 5 report "Tick on refit steps" column | It came from an unsaved run. The saved log (`prototype/logs/benchmark_networkx_20261208.md`) gives median / max: 58.3 / 76.0 (2 policies), 64.2 / 86.0 (2 + Oracle), 118.7 / 157.5 (5), 126.4 / 173.6 (5 + Oracle). **Also found:** `prototype/RUNBOOK_demo.md:88` said refit steps take "up to about 160 ms". The saved logs reach **233 ms** (OR-Tools, 5 policies), still under the 300 ms tick floor. |

## B. Corrections applied to the live documents (complete diffs)

Only the wrong statements were changed. Each changed line carries "[corrected 8 Dec 2026]". Line endings
(CRLF) were preserved. `git diff` on `README.md` against HEAD shows **no deleted line other than the six shown
here** (98, 99, 111, 117, 118, 400).

**`README.md`** (tracked; lines before → after):

```diff
@@ -98,2 +98,2 @@
-& $py run_day4.py eval       # evaluation seeds 0-29. NOT YET RUN - see "Open items" first
-& $py run_day4.py fa_sweep   # exploratory false-alarm sweep. NOT YET RUN
+& $py run_day4.py eval       # evaluation seeds 0-29. Already run (6 Dec 2026) with results/day4_eval/scripts/run_eval.py; outputs in results/day4_eval/ [corrected 8 Dec 2026, results/errata.md]
+& $py run_day4.py fa_sweep   # exploratory false-alarm sweep. Already run (6 Dec 2026) by the same script: results/day4_eval/day4_false_alarm_sweep.md [corrected 8 Dec 2026]
@@ -111 +111 @@
-| Day 4 pre-registered evaluation (seeds 0-29) | none | **Not run.** |
+| Day 4 pre-registered evaluation (seeds 0-29) | `results/day4_eval/day4_hypothesis_evaluation.md`, `results/day4_summary.md` | Run 6 Dec 2026, after the hypotheses were committed (0e54504); NetworkX primary, OR-Tools sensitivity, 6300 runs per backend. H1 (A2 vs A1) and H3 (A2 vs Nominal_warn) **inconclusive** on both backends; H2 (false alarms cost extra trips and unmet requests) and H4 (lead-0 sanity check) supported. The exploratory false-alarm sweep was run too. [corrected 8 Dec 2026, results/errata.md] |
@@ -117,2 +117,2 @@
-* The Day 4 evaluation on seeds 0-29 and the false-alarm sweep have not been run. `run_day4.py` refers to
-  `results/day4_hypotheses.md`, which is not in the repository; write the hypotheses **before** running.
+* The Day 4 evaluation on seeds 0-29 and the false-alarm sweep were run on 6 Dec 2026 (`results/day4_eval/`), after
+  the hypotheses were committed in `results/day4_hypotheses.md` (0e54504). [corrected 8 Dec 2026, results/errata.md]
@@ -400 +400 @@
-| 3 Change detection (NEW) | Poisson CUSUM; …; **no gain** in unmet or adaptation (Nominal_cd is worse than NominalPlanner on TUNING). Diagnostic: *perfect* instantaneous detection recovers only ~10% of the Oracle gap (19.90 vs A0_none 20.47 vs Oracle 14.97) - ~90% of the headroom is foresight. Frozen in `results/a1_frozen_config_v3.json`. |
+| 3 Change detection (NEW) | Poisson CUSUM; …; **no gain** in unmet or adaptation (Nominal_cd is worse than NominalPlanner on TUNING). Diagnostic (tuning seeds 1000-1029, OR-Tools): a planner told the true current rate (no foresight) recovers about 8.5% of the A0_none-to-Oracle gap at the Oracle's own move cost 0.1 (20.00 vs A0_none 20.47 vs full Oracle 14.97); 19.90, about 10%, is the best of four move costs. The rest of the gap also includes the Oracle's knowledge of the realised Poisson noise, so it is not all shock anticipation. [corrected 8 Dec 2026, results/errata.md] Frozen in `results/a1_frozen_config_v3.json`. |
```

(The "…" stands for the unchanged text "spike delay 1.6-7.4 steps (100% detected), 0.4 false alarms/100 steps on no-shock data".)

Two changes were also made to the "Interactive prototype" section that Step 6 appended. That section is uncommitted
and new, so this is not a correction of history:

```diff
-- A1 had significantly fewer unmet requests than the return-home baseline A0 in 4 of 7 scenarios (paired 95% bootstrap CI, 30 seeds, Day 3 table) and tied in 3.
+- A1 had significantly fewer unmet requests than the return-home baseline A0 in 4 of 7 scenarios (paired 95% bootstrap CI, 30 seeds, Day 3 table) and tied in 3. COLLAPSE is borderline: its lower bound is 0.00-0.07 depending on the bootstrap draw (`results/bootstrap_sensitivity.md`).
-**Corrections to earlier sections of this file** (left as written, because they are a development log):
-- The Day 4 evaluation has been run. Results are in `results/day4_eval/` and `results/day4_summary.md`; the preregistration is in `results/day4_hypotheses.md`.
-- The Day 3 statement "~90% of the headroom is foresight" is not supported as worded.
+**Corrections to earlier sections of this file.** Wrong statements in the sections above were corrected in
+place on 8 Dec 2026 and are marked "[corrected 8 Dec 2026]": Day 4 "not run", and the "~90% is foresight"
+diagnostic. Every erratum, with the original wording and the stored evidence, is in **`results/errata.md`**. The
+historical reports in `results/` are left unchanged.
```

**`prototype/README.md`** (untracked; diff against its Step 6 copy in the Step 6 backup ZIP):

```diff
@@ -145,2 +145,2 @@
-- A1 rarely repositions (about 0.4 units per run on SHOCK_PLUS_DRIFT). On SHOCK_PLUS_DRIFT and TUNING,
-  30 seeds each, only 2 repositioning moves were made while a spike was active.
+- A1 rarely repositions: 0.37 repositioning trips per run on SHOCK_PLUS_DRIFT, 0.3-4.3 across the 7 scenarios
+  (`repo_trips`, `results/day3_7scen_table.csv`). [corrected 8 Dec 2026, see results/errata.md]
```

**`prototype/RUNBOOK_demo.md`** (untracked; same comparison):

```diff
@@ -88 +88 @@
-| **Steps are slow** | Check the laptop is plugged in and did not sleep (section 1). A step normally takes 20–90 ms, or up to about 160 ms when a forecaster refits; the page then waits for the tick (300–350 ms). On NetworkX the page never goes faster than 350 ms per step; that is intended. If it stays slow, `demo_restart.bat`, or switch to a Demo library recording. |
+| **Steps are slow** | Check the laptop is plugged in and did not sleep (section 1). A step request normally takes 24–49 ms (median; 95th percentile 42–87 ms). Steps where a forecaster refits take up to about 230 ms (`results/final_tables.md` section 6). The page then waits for the tick: 200 ms for 2 policies, 300 ms for 3–5, 350 ms on NetworkX. [corrected 8 Dec 2026] On NetworkX the page never goes faster than 350 ms per step; that is intended. If it stays slow, `demo_restart.bat`, or switch to a Demo library recording. |
```

**Not changed, though listed in the claims audit:**
- `README.md:394` (correct; COLLAPSE borderline).
- `README.md:402` (no interval; outside the Step 7 list).
- `prototype/README.md:143` (vague, not wrong).

The prototype page and its code were not changed. The page text is not wrong (section C).

## C. Bootstrap sensitivity (`results/bootstrap_sensitivity.md` / `.csv`, script `results/scripts/bootstrap_sensitivity.py`)

**Reproduction.** The script recomputes the stored tables with the project's own functions on the stored per-seed
data (`evaluation.day2_report.summarise` / `success_table` / `head_to_head`, `evaluation.day3_report.paired_table`).
- Reproduced exactly: `day2_success.csv` (diff, CI, adaptation, PASS), `day2_a1_vs_a0none.csv`, `day2_a1_vs_nominal.csv`, and all `vs_*` columns of `day3_7scen_table.csv`.
- The per-seed unmet of A0, A0_none, NominalPlanner and A1 is identical in `day2_metrics.csv` and `day3_combined_7scen.csv`: 840 of 840 runs.
- **Cause of 0.00 vs 0.03.** Both reports draw from one generator shared across all cells, 5,000 resamples: Day 2 with seed 2026, interleaved with gap-closed draws; Day 3 with seed 99. The two COLLAPSE intervals are two random draws of the same quantity. With 30 integer-valued paired seeds, the bounds move in steps of 1/30 = 0.033, so 0.00 and 0.03 are one step apart.

**Sensitivity.** `evaluation.metrics.paired_bootstrap_ci`, **20,000 resamples**, a fresh generator per cell,
**10 bootstrap seeds (0-9)**, three comparisons × 7 scenarios.

| Comparison | CI excludes 0 under every seed | under some seeds | under none |
|---|---|---|---|
| A1 vs A0 | 4: TUNING, COLLAPSE, GRADUAL_DRIFT, SHOCK_PLUS_DRIFT (all WIN) | 0 | 3 |
| A1 vs A0_none | 1: LARGER_SPIKE (LOSS) | 0 | 6 |
| A1 vs NominalPlanner | 1: COLLAPSE (LOSS) | 0 | 6 |

- **No verdict changed between the 10 seeds.**
- **Borderline** (a bound within 0.05 of 0):
  - **COLLAPSE vs A0**: WIN, lower bound +0.033 to +0.067. Only 0.024 of 200,000 bootstrap means are ≤ 0, against the 0.025 cut-off.
  - **LARGER_SPIKE vs A0_none**: LOSS, upper bound −0.033 to −0.067.
  - **SHOCK_PLUS_DRIFT vs A0_none**: tie, upper bound +0.033 to +0.067.
- Answer to "3 or 4 of 7": **4 of 7, COLLAPSE borderline.** The Day 2 value 0.00 is the only draw found in which the bound touches 0.
- **Success criterion.** C2 (faster recovery) has no random component. Re-evaluating C1 under each of the 10 seeds gives **2 of 7 (TUNING, SHOCK_PLUS_DRIFT) every time**. COLLAPSE fails C2, so its borderline C1 cannot change the count.
- **Prototype results panel.** `prototype/results_panel.py` shows the **stored Day 3 table** (5,000 resamples, generator seed 99 shared across cells); it does not resample. Its COLLAPSE A1-vs-A0 row shows [+0.03, +3.00], "A1 fewer (interval above 0)". This **matches** the fixed-seed runs (WIN under all 10, lower bound +0.03 to +0.07). The page text is not wrong and was not changed. It does not mark the cell as borderline; that caveat is in `final_tables.md`, the README section and the claims audit.

## D. TUNING Oracle reconciliation (`results/oracle_reconciliation.md`)

Each value was recomputed from its stored file in Step 7:

| Value | File | Solver | Seeds | Move cost | Comparable with the paired tables? |
|---|---|---|---|---|---|
| 12.50 | `day2_metrics_rerun_ortools.csv`, `day3_combined_7scen.csv`, `day2_metrics.csv`, `day4_eval/ortools/day4_eval_metrics.csv` | OR-Tools 9.15.6755 | evaluation 0-29 | 0.1 | **Yes** (OR-Tools tables) |
| 12.97 | `day4_eval/networkx/day4_eval_metrics.csv` | NetworkX 3.6.1 | evaluation 0-29 | 0.1 | Only with the NetworkX tables |
| 12.67 | `headroom.csv` (Stage A, commit 6272348) | not recorded | evaluation 0-29 | 0.03 | **No; not reproducible; never quote.** The whole file is superseded. |
| 14.97 | `diag_current_rate_tuningseeds.csv` | OR-Tools 9.15.6755 | tuning 1000-1029 | 0.1 | No; Day 3 diagnostic only |
| 15.17 | `a2_frozen_config_v1.json` | NetworkX 3.6.1 | tuning 1000-1029 | 0.1 | No; A2 tuning context only |

Which value to quote:
- headroom on the paired OR-Tools evaluation: **12.50** (39.3% of A0);
- the NetworkX equivalent: **12.97**;
- the Day 3 diagnostic: **14.97**, quoted with 20.00 / 20.47 and its seed set;
- not quoted at all: **12.67**.

## E. Single source of numbers updated

- **Generator scripts moved into the repository:** `results/scripts/make_final_numbers.py` and `make_final_tables.py`. They were in a scratch folder in Step 6, so the JSON's provenance was not reproducible from the repo. They still read stored files only.
- **`results/final_numbers.json`** changes:
  - **added:** per-cell `bootstrap_sensitivity` (ranges, `borderline`), `borderline_cells` in the verdict counts, the Oracle reconciliation pointer, the refit-step latency table, Step 6 and Step 7 test runs, `errata` and `changes_since_step6`;
  - **reworded:** the COLLAPSE note, the diagnostic wording and the horizon-1 wording;
  - **checked:** a field-by-field comparison with the Step 6 version shows **no value from Step 6 changed**. Only wording and the `sources_read` list changed, and fields were added.
- **`results/final_tables.md`:**
  - borderline cells marked † with their ranges;
  - the quotable sentence says "COLLAPSE borderline";
  - a pointer to the Oracle reconciliation, and the preferred diagnostic triple 20.00 / 20.47 / 14.97;
  - a refit-latency table for both backends;
  - a new §7 "Errata and changes since the Step 6 version".
- **`results/consistency_report.md`:** a new "Step 7 update" section with the status of C1-C12 and the list of disagreements still open. The Step 6 table is kept unchanged below it.
- **`results/claims_audit.md`:** a new "Step 7 update" section with the status of every entry, two new entries (runbook line 88; the bundle), and updated quotable wording. The Step 6 entries are kept unchanged.

**Disagreements still open:**
1. A2 tuning value 19.533 (recorded) vs 19.467 (reproduced); cause unknown.
2. **The current offline bundle** `prototype/dist/MAVRYX_demo_20261208_194418.zip` still contains the old prototype README and runbook text (checked: "0.4 units" and "about 160 ms" are present). It is not committed. Rebuilding with `python -m prototype.make_bundle` would fix it, but that was not done without your instruction.
3. The historical reports keep their old wording by rule; the errata cover them.
4. The Day 2 and Day 3 stored intervals still differ by one grid step (0.033).

## F. Tests, backup and commit plan

**Tests** (after all Step 7 edits; uncommitted working tree on HEAD 0e54504). Two separate suites; never add the
counts together.

| Suite | Command | Result | When |
|---|---|---|---|
| Pre-existing (non-prototype) | `python -m pytest tests --ignore-glob="*test_prototype*"` | **250 passed** (85.9 s) | 8 Dec 2026 21:26–21:27 |
| Prototype | `python -m pytest tests/test_prototype*.py -rs` | **203 passed, 5 skipped** (334.2 s); the 5 skipped are the soak tests (`MAVRYX_SOAK` not set) | 8 Dec 2026 21:27–21:33 |

Both match Steps 5 and 6. Step 7 changed only documentation and added analysis scripts and reports. No test reads
the README or runbook files (checked with grep).

**Backup.**
- **The Step 6 backup still exists:** `D:\iitb project\mavryx-step6-backup-20261208.zip`, 16,316,632 bytes, taken 20:51.
- **A new backup was needed:** tracked files changed after it (`.gitignore` and `README.md`), so a new one was made after all Step 7 edits and this report's sections A-F: `D:\iitb project\mavryx-step7-backup-20261208.zip`, 16,383,256 bytes (15.6 MiB), 1213 files (29.4 MiB uncompressed), taken 21:34, `testzip` clean, SHA-256 `8596846113e422d801ea81001a3a2841e2dd899f17f67f1f9ec8b3aaab9c8a0e`
- **New backup contents:** same as Step 6. It includes `.git` and all tracked and untracked work, including `prototype/logs`. It excludes `.venv-ortools`, `prototype/dist`, `prototype/wheelhouse`, `__pycache__` and `.pytest_cache`.
- **Not in the new backup:** the only later change is the line above, which records the backup's own path and size in this report. The rest of this file is in the backup.

**Commit plan (replaces the plan in `results/prototype_phase6_report.md` section 5).**
- All commits go on `master`; nothing is pushed.
- **Coverage:** `git status --porcelain -uall` lists **789 paths**. Every one is in exactly one group.
- **`.gitignore`:** it hides no tracked file (`git ls-files -ci --exclude-standard` is empty).
- **Your decisions applied:** the screenshots commit is kept; the local `C:\Users\ASUS\…` paths in reports are left as they are.
- **Large groups:** no single file is over 5 MB (largest 1.84 MB, `day4_eval_metrics.csv`). Commits 2 and 7 are over 5 MB in total.
- **Line endings:** `core.autocrlf=true`, so text is stored with LF; the `.bat` files check out as CRLF on Windows.
- The corrected `prototype/README.md` and `prototype/RUNBOOK_demo.md` go in with commit 4, because those files are new to git as a whole.

| # | `git add` paths | Files | Size | Message (first line) |
|---|---|---|---|---|
| 1 | `.gitignore` | 1 | <0.01 MiB | `chore: ignore generated prototype files (logs, run, wheelhouse, dist)` |
| 2 | `results/day4_eval results/day4_summary.md` | 635 | 9.54 MiB **(group > 5 MB)** | `results: Day 4 preregistered evaluation outputs (NetworkX primary, OR-Tools sensitivity)` |
| 3 | `results/architecture_figure_notes.md results/fig_mavryx_architecture.pdf results/fig_mavryx_architecture.png results/fig_mavryx_architecture.svg results/perceptron_submission_verification.md results/submission_verification.md` | 6 | 0.81 MiB | `results: corrected architecture figure and submission verification notes` |
| 4 | `prototype start_demo.bat demo_install_offline.bat demo_recorded.bat demo_restart.bat demo_selfcheck.bat demo_stop.bat` | 50 | 1.95 MiB | `prototype: interactive browser demo, launcher, recorded library and offline-bundle tooling` |
| 5 | `tests/test_prototype.py tests/test_prototype_engine.py tests/test_prototype_phase3.py tests/test_prototype_phase4.py tests/test_prototype_phase5.py tests/test_prototype_soak.py tests/test_prototype_ui.py` | 7 | 0.12 MiB | `tests: prototype test suites (engine, server, UI, launcher, soak)` |
| 6 | `results/prototype_phase1_inspection.md results/prototype_phase2_report.md results/prototype_phase3_report.md results/prototype_phase4_report.md results/prototype_phase5_report.md results/prototype_final_state.md` | 6 | 0.15 MiB | `results: prototype phase reports (Steps 1-5)` |
| 7 | `results/prototype_screens` | 70 | 7.65 MiB **(group > 5 MB)** | `results: prototype screenshots (70 PNG)` |
| 8 | `README.md results/claims_audit.md results/consistency_report.md results/final_numbers.json results/final_tables.md results/errata.md results/oracle_reconciliation.md results/bootstrap_sensitivity.md results/bootstrap_sensitivity.csv results/scripts results/prototype_phase6_report.md results/prototype_phase7_report.md` | 14 | 0.29 MiB | `docs: errata, claims audit, single source of numbers, bootstrap and Oracle reconciliation` |

Commit 8 holds the Step 6 and Step 7 documents together, as you asked. `results/scripts` adds 3 files:
`bootstrap_sensitivity.py`, `make_final_numbers.py` and `make_final_tables.py`.

**Message bodies.** Each message ends with the attribution line `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
1. The run-time and build outputs of the prototype are not committed. No tracked file is affected (`git ls-files -ci --exclude-standard` is empty).
2. The 6300 runs per backend, false-alarm sweep, CSVs, reports and scripts written by the Day 4 evaluation on 6 Dec 2026, plus the Day 4 summary as updated by that run. The preregistration, `results/day4_hypotheses.md`, was committed first (0e54504).
3. Architecture figure redrawn without BOCPD, the adapter or "dual prices"; verification notes on the submitted abstract.
4. A local server stepping the unchanged simulator, policies and coordinator; the page; the start/stop/restart/recorded/self-check `.bat` files; 5 recorded sessions; parity, benchmark, soak and bundle scripts; `prototype/README.md` and `RUNBOOK_demo.md` (with the Step 7 corrections).
5. Prototype tests (the soak tests are gated by `MAVRYX_SOAK=1`).
6. Inspection and per-step reports of the prototype work (historical; corrections are in `results/errata.md`).
7. Screenshots used in the phase reports.
8. Every quotable number with its source (`final_numbers.json` / `final_tables.md` and their generator scripts); errata for earlier statements; claims audit; consistency report; bootstrap sensitivity (10 seeds × 20,000 resamples); TUNING Oracle reconciliation; Step 6 and Step 7 reports. README: corrected stale and overstated lines, marked "[corrected 8 Dec 2026]", and the appended "Interactive prototype" section.

Before each commit I will run `git diff --cached --name-only` and check that the staged list is exactly the group.

**Tag (proposed, not created):** annotated `prototype-v1` on commit 8, message:
`MAVRYX interactive prototype v1 (Techfest finals demo), with errata, claims audit and single source of numbers`.

**After the tag:** both suites re-run on the tagged state; hashes and counts reported. Nothing is pushed.

## Not verified

- "Only 2 repositioning moves while a spike was active" (removed from `prototype/README.md`): no stored file gives repositioning by step.
- The cause of A2 19.533 vs 19.467.
- That the Oracle's remaining ~90% splits into "shock" and "Poisson noise" in any particular proportion: no experiment separates them.
- A rebuilt bundle with the corrected documents: not built.
- Soak tests: not re-run in Step 7. No prototype code changed since their Step 5 pass (5 passed).
