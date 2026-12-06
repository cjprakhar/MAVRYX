# MAVRYX unification report

Date: 2026-12-06 (machine clock). Canonical project: `D:\iitb project\MAVRYX`, branch `master`.

## Starting state

One Git repository with two linked worktrees. Common ancestor: `dc6ca3d` (Day 3).

| | `D:\iitb project\MAVRYX` | `D:\iitb project\MAVRYX-day4b` |
|---|---|---|
| Branch | `master` | `day4b-review-replay` |
| Head before | `e61ded0` | `eb47072` |
| Since the ancestor | Day 4 stages 0-2: `earlywarn/` (signals, config, estimator), `evaluation/run_meta.py`, `no_shock()` scenario, `run_day4.py`, calibration results, tests | Day 4B stages 1-4: `review/` and its tests |
| Uncommitted before | `run_day4.py`; five `earlywarn/` modules; frozen A2 config; tuning log and meta; `tests/test_a2.py` | `replay/`, six `results/day4b_*` files, `tests/test_replay.py` |
| Tests before | 180 passed | 202 passed |

## Safety copies

* Branches `backup/master-before-day4b-merge` (`e61ded0`) and `backup/day4b-before-merge` (`eb47072`).
* `D:\iitb project\mavryx-premerge-backup.zip`: uncommitted files, all `results/` files of both worktrees,
  tracked diffs, status listings, a Git bundle of all refs and a SHA-256 manifest.

## Process

1. `4bcb5cb` — `.gitignore` now excludes `.venv/` and `.venv-*/` (the 6,942 untracked environment files
   are no longer listed).
2. `2ba3f8a` — remaining Day 4 work committed on `master`.
3. `30cff47` — replay code and Day 4B artifacts committed on `day4b-review-replay`.
4. `35ba56b` — `git merge --no-ff day4b-review-replay`.
5. `e2e7987` — README and integration tests.
6. This report, committed on top.

No rebase, squash, reset, clean or push was used. No directory or branch was deleted.

## Conflicts

**None.** Relative to `master` the merge only added files (`review/`, `replay/`, their tests, Day 4B results).
The expected conflict in `evaluation/scenarios.py` did not exist: Day4B never modified that file, so the
`master` version, including `no_shock()`, was kept by ordinary three-way merge. The differences seen when
comparing the two branches were Day 4 additions on `master`. No existing module was edited for integration
and no import or path needed changing.

## Changes beyond the merge

* Day 4 commit message changed from the suggested "complete ... evaluation" because the evaluation was not run.
* README rewritten at the top; the earlier text is kept below as a development log. The committed README
  had been double-encoded since before the merge; the encoding is repaired.
* New `tests/test_integration_day4_day4b.py` (17 tests): scenarios from both lines, reviewer over A2
  (approve-all equals unreviewed; reject-all moves nothing), module imports.

## Tests

`.venv-ortools\Scripts\python.exe -m pytest -v` (Python 3.12.10, OR-Tools 9.15.6755 importable):
**250 passed, 0 failed, 0 skipped.** That is the 233 tests of the two branches plus 17 new ones. Includes the
OR-Tools vs NetworkX cross-check and the PettingZoo API test.

## Smoke tests (MAVRYX_BACKEND=networkx, outputs written outside the project)

| Check | Result |
|---|---|
| `main.py` A0 demo | ran |
| Day 4, tuning seeds 1000-1029, against the frozen config | A0_none 20.467, A1 20.300, NominalPlanner 21.167, Oracle 15.167, Nominal_warn 19.800 reproduced. **A2: recorded 19.533, now 19.467** (see below) |
| Day 4 pipeline, 5 scenarios x 5 policies, tuning seeds 1000-1001 | 50 rows, 0 solver fallbacks; report tables build |
| Replay rebuilt | per-policy traces identical to the recorded trace (only the commit stamp differs); HTML and both PNGs rendered |
| Reviewer experiment, evaluation seeds 0-2 | 72 runs identical to the recorded rows; the recorded table matches the recorded 720-run metrics |
| Command-line reviewer with scripted input | 26 approvals and 1 rejection logged |

Expensive historical experiments were not re-run. Day 4 smoke tests used tuning seeds only, so evaluation
seeds were not exposed to warning-informed policies by this work (one test in `tests/test_a2.py` and the
existing suite use their own small seeds, e.g. seed 3, for mechanical checks).

**Preservation check:** all 71 files saved from `MAVRYX` and all 68 saved from `MAVRYX-day4b` exist in the
unified tree with identical content (line endings normalised). Frozen configurations were not touched.

## Remaining limitations

1. The Day 4 pre-registered evaluation (seeds 0-29) and false-alarm sweep **have not been run**; no
   `day4_eval_metrics.csv`. `results/day4_hypotheses.md`, which `run_day4.py` refers to, is not in the repository.
2. `a2_frozen_config_v1.json` states 19.533 for "A2 (selected)"; `day4_tuning_log.csv` and re-runs on both the
   pre-merge and merged code give 19.467. Not caused by the merge; cause unknown. Left unedited.
3. The frozen config's metadata records pandas 2.3.3; `requirements.txt` and `.venv-ortools` have 3.0.6.
4. A2 works under the review layer only as `ReviewedPolicy(WarningHarness(a2, signals), ...)`, with moves-only
   cards. There is no A2 review adapter, A2 is not selectable by name in `replay.run` / `review.demo`, and
   replays show no warnings. The reverse wrapping order silently drops the warnings.
5. `results/day4_summary.md` still says "Work in progress" and that OR-Tools was blocked; it records the state
   at the time of writing.
6. BOCPD and max-min fairness are not implemented.

## Final commit

Integration code and documentation: `e2e798774f7bfc79980edcb8123953bbb411c6e9`. The branch head is the later
commit that adds this report (a commit cannot contain its own hash); see `git log -1`.

## Opening the project

Open the folder `D:\iitb project\MAVRYX` in VS Code, then:

```powershell
cd "D:\iitb project\MAVRYX"
.\.venv-ortools\Scripts\python.exe -m pytest -v
start .\results\day4b_replay.html
```

`MAVRYX-day4b` is still a linked worktree. It can be removed with `git worktree remove` once you approve; the
branch stays.
