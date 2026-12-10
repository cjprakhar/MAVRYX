# MAVRYX Step 6: claims audit, single source of numbers, repository hygiene, prepared commits

8 December 2026. Environment: `.venv-ortools`, Python 3.12.10, numpy 2.5.2, pandas 3.0.6, networkx 3.6.1,
ortools 9.15.6755, pytest 9.2.0. Git HEAD `0e54504fd376b7913af399376a8d2c706c5e93dd` (master). **Nothing committed**
(waiting for `APPROVE COMMITS`).

Not touched in Step 6: the simulator, every policy, the coordinator, the five frozen configs, the non-prototype
tests, every existing results file, and the prototype page. Day 4 was not rerun and no file was deleted.

## 1. Findings

**A. Claims audit** (`results/claims_audit.md`, 23 entries).
- **The prototype page is clean**, so nothing under `prototype/` was edited.
  - BOCPD appears only as "not implemented".
  - Prices are labelled approximate outputs.
  - No "wins".
  - The forbidden claims appear only in the "Not supported by the data" list.
  - The page says A1_cd and A2 are separate and that the Oracle is "not a guaranteed lower bound".
- **Severity A**, a judge would be misled:
  - the "~90% is anticipation/foresight" wording in `README.md:400`, `day3_summary.md:180,309`, `day3_text_cd.md:12` and `day3_text_tail.md:12`;
  - the stale "Day 4 evaluation: Not run" (`README.md:111`);
  - the horizon-1 "planning beats myopic" row (`day3_summary.md:327`, `day3_text_tail.md:30`).
- **Severity B**, stale or imprecise:
  - `README.md:98-99,117-118,402`;
  - `day2_summary.md:218` and `day2_interpretation.md:8` ("5 of 7" should be 6 of 7);
  - `prototype_phase1_inspection.md:14,527`;
  - `prototype/README.md:143,145,146`.
- **Two new analytical findings** (both from stored files):
  1. **The horizon-1 ablation is not a horizon test.** With a one-step horizon, frozen A1 never repositions: A1_horizon1 equals A0_none in 210 of 210 runs, with 0 repositioning trips. `day2_a1_vs_h1.csv` has the same values as `day2_a1_vs_a0none.csv`.
  2. **The 19.90 current-rate diagnostic is the best of four move costs.** At the Oracle's own move cost (0.1) the value is 20.00, which is 8.5% of the gap, not 10%.
- **Verified in Step 6:**
  - "A1 lost to A0 on LARGER_SPIKE seed 0 (36 vs 51)" is correct as a single-seed example.
  - "0.4 units per run" (`prototype/README.md:145`) should read 0.37 repositioning trips.
- **Unverified:** "only 2 repositioning moves while a spike was active" (`prototype/README.md:146`); no stored file gives it.

**B. Single source of numbers**
- `results/final_numbers.json` holds every value with its source file and the SHA-256 of each source.
- `results/final_tables.md` renders it in 6 sections:
  1. 7-scenario comparison;
  2. Oracle headroom, OR-Tools and NetworkX separate;
  3. Day 3: detection, A1_cd vs A1, Nominal_cd vs NominalPlanner, the diagnostic with its seed set, and the TUNING Oracle reconciliation;
  4. horizon-1 ablation with the identity check;
  5. Day 4: H1–H4, A2 by preset and lead, pooled means, false-alarm cost, win/tie/loss, coverage, backend agreement;
  6. prototype latency, parity, soak, and test counts per suite.
- **Computed in Step 6** rather than read from a stored file, each marked as such in the JSON:
  - the A1_cd vs A1 paired CIs (5000 resamples, rng 99);
  - the horizon-1 identity check;
  - backend-agreement counts (they equal `day4_backend_comparison.md`);
  - the A1 reposition-trip means;
  - the OR-Tools HTTP-step benchmark (`prototype/logs/benchmark_ortools_20261208.md`, new run).
- **A bug was found and fixed while generating the tables.** The win/tie/loss table first dropped the `policy` column, so the OR-Tools cells came from RiskHeuristic rows. It now keys on (policy, reference, group), and every row was checked against both CSVs. The JSON was not affected.
- **Consistency** (`results/consistency_report.md`): 12 conflicts with file:line and the supported value:
  - COLLAPSE CI lower bound 0.00 vs 0.03, two bootstraps, which gives 3 vs 4 significant wins against A0;
  - the LARGER_SPIKE bound −0.07 vs −0.03;
  - TUNING Oracle 12.50 / 12.97 / 12.67 / 14.97 / 15.17;
  - 19.90 vs 20.00;
  - A2 19.533 vs 19.467;
  - "5 of 7" vs 6 of 7;
  - **my own Step 5 report's "Tick on refit steps" column** (`prototype_phase5_report.md:204-207`), which came from an unsaved run and does not match the saved log;
  - the remaining wording and unit mismatches.

**C. Repository hygiene**
- Backup ZIP verified (section 3).
- `.gitignore`: added `prototype/logs/`, `prototype/run/`, `prototype/wheelhouse/`, `prototype/dist/`.
  - `git ls-files -ci --exclude-standard` is empty, so no tracked file is hidden.
  - A global `*.log` rule was tried and removed: it would have hidden 4 tracked `results/*.log` files and `results/day4_eval/logs/*.log`.
  - Each of those prototype directories is created by the code when needed, so a fresh clone works without them (`server.py:49`, `launch.py:114`, `selfcheck.py:310`, `parity.py:85`, `make_bundle.py:182,259`).
- README: an "Interactive prototype" section was appended (56 lines added, 0 changed). It also lists the corrections to the earlier README sections, which were not rewritten.

## 2. Files created or changed in Step 6

| File | Status |
|---|---|
| `results/final_numbers.json`, `results/final_tables.md` | new (generated by a scratch script that reads stored files only) |
| `results/claims_audit.md`, `results/consistency_report.md`, `results/prototype_phase6_report.md` | new |
| `.gitignore` | 4 directory rules + comments added |
| `README.md` | section appended at the end only |
| `prototype/logs/benchmark_ortools_20261208.md` (+ empty `.err`) | new log, ignored, not committed |

## 3. Backup

`D:\iitb project\mavryx-step6-backup-20261208.zip`: 16,316,632 bytes (15.6 MiB), 1204 files (29.2 MiB
uncompressed), `testzip` clean. SHA-256 `243d17cac83c984ae2b9a4754cfb8d11f24aa1f36da28441d4e0fb677ccc005e`.
- **Taken** after `claims_audit.md` and `consistency_report.md` were written, and before the `.gitignore`, README and this report were changed.
- **Includes** `.git` (2.8 MB), all tracked files and all untracked work, including `prototype/logs`.
- **Excludes** `.venv-ortools` (337 MB, rebuildable from `requirements.txt` / the wheelhouse), `prototype/dist` (157 MB of bundle ZIPs), `prototype/wheelhouse` (49 MB of downloaded wheels), `__pycache__` and `.pytest_cache`.
- The worktree `D:\iitb project\MAVRYX-day4b` (branch `day4b-review-replay`, already merged) is not inside the ZIP and was not touched.
- The earlier backup `D:\iitb project\mavryx-premerge-backup.zip` is kept.

## 4. Bundles in `prototype/dist/` (none deleted)

| ZIP | Size | Status |
|---|---|---|
| `MAVRYX_demo_20261208_191118.zip` | 3.9 MiB | **incomplete** (no runtime wheels; built before a discovery fix); do not use |
| `MAVRYX_demo_20261208_191146.zip` | 50.8 MiB | superseded |
| `MAVRYX_demo_20261208_192204.zip` | 50.8 MiB | superseded |
| `MAVRYX_demo_20261208_194418.zip` | 50.8 MiB | **current**: named in `LATEST.txt`, SHA-256 `a7edb712f5d923866a1f60355513a64747ade2a5b70d01f57884ee8d78299c12` |

Each has a `.manifest.json` and a `.zip.sha256`. The folder is now ignored. The three older ZIPs (about 105 MiB) can
be deleted by hand once you agree. I did not delete them.

## 5. Proposed commits (in order; none made yet)

All on `master` (the branch the work is on; nothing pushed). 781 paths in total, every changed path in exactly one
group. No single file is over 5 MB: the largest are 1.84 MB and 1.82 MB (`day4_eval_metrics.csv`, one per backend).
Two **groups** are over 5 MB: commit 2 (9.5 MiB) and commit 7 (7.7 MiB); see the flags. `core.autocrlf=true` is
set, so text files are stored with LF and checked out with CRLF on Windows. The `.bat` files therefore stay CRLF on
this laptop; a clone on another OS would get LF `.bat` files, which do not matter there.

| # | Paths (`git add`) | Files | Size | Message (first line) |
|---|---|---|---|---|
| 1 | `.gitignore` | 1 | <0.01 MiB | `chore: ignore generated prototype files (logs, run, wheelhouse, dist)` |
| 2 | `results/day4_eval results/day4_summary.md` | 635 | 9.54 MiB **(group > 5 MB)** | `results: Day 4 preregistered evaluation outputs (NetworkX primary, OR-Tools sensitivity)` |
| 3 | `results/architecture_figure_notes.md results/fig_mavryx_architecture.pdf results/fig_mavryx_architecture.png results/fig_mavryx_architecture.svg results/perceptron_submission_verification.md results/submission_verification.md` | 6 | 0.81 MiB | `results: corrected architecture figure and submission verification notes` |
| 4 | `prototype start_demo.bat demo_install_offline.bat demo_recorded.bat demo_restart.bat demo_selfcheck.bat demo_stop.bat` | 50 | 1.95 MiB | `prototype: interactive browser demo, launcher, recorded library and offline-bundle tooling` |
| 5 | `tests/test_prototype.py tests/test_prototype_engine.py tests/test_prototype_phase3.py tests/test_prototype_phase4.py tests/test_prototype_phase5.py tests/test_prototype_soak.py tests/test_prototype_ui.py` | 7 | 0.12 MiB | `tests: prototype test suites (engine, server, UI, launcher, soak)` |
| 6 | `results/prototype_phase1_inspection.md results/prototype_phase2_report.md results/prototype_phase3_report.md results/prototype_phase4_report.md results/prototype_phase5_report.md results/prototype_final_state.md` | 6 | 0.15 MiB | `results: prototype phase reports (Steps 1-5)` |
| 7 | `results/prototype_screens` | 70 | 7.65 MiB **(group > 5 MB)** | `results: prototype screenshots (70 PNG)` |
| 8 | `README.md results/claims_audit.md results/consistency_report.md results/final_numbers.json results/final_tables.md results/prototype_phase6_report.md` | 6 | 0.15 MiB | `docs: claims audit, single source of numbers, README prototype section` |

`git add prototype` adds only the 50 non-ignored files: 26 at the top level, plus `bin/` 2, `fixtures/` 2, `recorded/` 8,
`schema/` 1 and `static/` 5. Before each commit I will run `git diff --cached --stat` and check that the staged list is
exactly the group.

Message bodies (each message ends with the attribution line `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`):
1. The run-time and build outputs of the prototype are not committed. No tracked file is affected (`git ls-files -ci --exclude-standard` is empty).
2. The 6300 runs per backend, CSVs, reports and scripts written by the Day 4 evaluation on 6 Dec 2026, plus the Day 4 summary as updated by that run. Preregistration: `results/day4_hypotheses.md` (0e54504).
3. Architecture figure redrawn without BOCPD, adapter or "dual prices"; the verification notes on the submitted abstract.
4. A local server stepping the unchanged simulator, policies and coordinator; the page; start/stop/restart/recorded/self-check `.bat` files; 5 recorded sessions; parity, benchmark, soak and bundle scripts; `README.md` and `RUNBOOK_demo.md`.
5. Prototype tests (soak tests gated by `MAVRYX_SOAK=1`).
6. Inspection and per-step reports of the prototype work.
7. Screenshots used in the phase reports (1366×768 and 1920×1080).
8. `final_numbers.json` / `final_tables.md` (every quotable number with its source), claims audit, consistency report, Step 6 report, and an appended "Interactive prototype" section in README.

**Flags for you to decide before approving:**
- Commits 2 and 7 are each over 5 MB in total (no single file is). If you would rather keep the screenshots out of git, drop commit 7 and add `results/prototype_screens/` to `.gitignore` instead; tell me and I will change the plan.
- Three reports name the local Windows user folder (`C:\Users\ASUS\…`): `results/prototype_final_state.md:11`, `results/perceptron_submission_verification.md:124`, `results/submission_verification.md:5`. They hold no other personal data. Not edited.

**Tag (proposed, not created):** `prototype-v1` (annotated) on commit 8:
`MAVRYX interactive prototype v1 (Techfest finals demo), claims audit and single source of numbers`.

## 6. Test runs in Step 6 (on the uncommitted working tree, HEAD 0e54504)

Two separate suites. Never add the counts together.

| Suite | Command | Result | When |
|---|---|---|---|
| Pre-existing (non-prototype) tests | `python -m pytest tests --ignore-glob="*test_prototype*"` | **250 passed** (61.8 s) | 8 Dec 2026 20:53–20:54 |
| Prototype tests | `python -m pytest tests/test_prototype*.py -rs` | **203 passed, 5 skipped** (272.3 s); the 5 skipped are the soak tests (`MAVRYX_SOAK` not set) | 8 Dec 2026 20:54–20:59 |

Both match Step 5 (250; 203 + 5 skipped). Both suites ran after the `.gitignore` and README changes. The soak
suite was not rerun in Step 6: no prototype code changed since its Step 5 pass. The suites will be run again on
the tagged state after the commits.

## 7. Verified vs not verified

| Verified (run or read in Step 6) | Not verified |
|---|---|
| Every value in `final_numbers.json` against its stored source (SHA-256 recorded) | "2 repositioning moves while a spike was active" (`prototype/README.md:146`) |
| Horizon-1 ≡ A0_none (210/210 runs); 19.90 = best of four move costs; the fa_sweep was run (750 runs per backend, exploratory), so `README.md:99` is stale | The fa_sweep numbers themselves (not part of the brief's list; not in `final_numbers.json`) |
| Backend-agreement counts equal `day4_backend_comparison.md` | The external `Downloads/*.docx` documents (outside the repository) |
| LARGER_SPIKE seed 0: A0 36, A0_none 48, A1 51 | A fresh clone actually running (only checked by reading the directory-creating code) |
| Backup ZIP readable (`testzip`), SHA-256 recorded | Real projector (from the runbook; unchanged) |
| `.gitignore` hides no tracked file; README change is append-only | |
| Prototype page wording (all text sources and the rendered strings checked by the existing UI tests) | |
