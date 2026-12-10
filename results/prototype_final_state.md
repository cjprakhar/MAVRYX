# MAVRYX prototype: final state (8 December 2026)

The state of the demonstration prototype at the end of Step 5, before the 12 December feature freeze. Every value
was produced on the team laptop on 8 December 2026 by the command shown. Nothing has been committed.

## Environment

| Item | Value |
|---|---|
| OS | Windows 11 Home 10.0.26200 (64-bit) |
| Python | 3.12.10 (`.venv-ortools`; base interpreter `C:\Users\ASUS\AppData\Local\Programs\Python\Python312`) |
| Packages | numpy 2.5.2, pandas 3.0.6, networkx 3.6.1, ortools 9.15.6755, pytest 9.2.0, pip 26.3 |
| Browsers used by the tests | Edge (headless), found by `prototype/cdp.py`; Chrome also installed |
| Git HEAD | `0e54504fd376b7913af399376a8d2c706c5e93dd` (6 Dec 2026), working tree **not clean** (see the file list) |
| Supported for the demo | Python 3.12, 64-bit, Windows 10/11 (bundle wheels: cp312 / win_amd64) |

## Frozen configs (unchanged)

All five are tracked, `git diff HEAD` is empty for each, and the working-tree blob equals HEAD's blob
(`git rev-parse HEAD:<file>` vs `git hash-object <file>`).

| File | git blob (HEAD = working tree) | SHA-256 of LF-normalised content |
|---|---|---|
| `results/a1_frozen_config.json` | `2eb1db128c83c3554fe2d8678246313bebe357b6` | `b50b664ccaeb4b2171b07adc8eb436587ee1f0ded3ccffe4dcc730ad83742c95` |
| `results/a1_frozen_config_v3.json` | `1eebaa8d07e9ad85898d450907b947ccaf1b96cb` | `2254640cec247ae9f756c143b0e41a97650ebe1d737dce650ba1a0f8f573b672` |
| `results/a2_frozen_config_v1.json` | `ece3788e6a98dafa4c751072dfdcc8413ab3e27b` | `99d0d052a4211a3550d6a122fa8c6ec6ff386fff6504cb56d6eb446f4e895f1a` |
| `results/day4_estimators.json` | `ed3ffd1f924acf9b3128cfd508e7ca6e49ba7941` | `71a4d44e2de680208b583e168d82c9eb6cf7cb4ba3827d9290c1127df7a1d2bd` |
| `results/day4_hypotheses.md` | `6d241ea37379a73d28132e0f22e5177d0a425f3b` | `623dd83fc86d9233eea2cf0ba76fe6046a964fb2357f961ab8f0f626480c4c53` |

## Stored result files the page reads (read only)

SHA-256 of LF-normalised content, as checked by the self-check (`prototype/expected_hashes.json`).

| File | SHA-256 |
|---|---|
| `results/day2_metrics_rerun_ortools.csv` | `384b53071878d73b2e5c06e55d8410d980e777e38606270f8cbe236ecbef16d8` |
| `results/day3_cd_metrics.csv` | `501318a9322a1c2b350bbb40caa1c51d9b167b4b2515abaaedae85fa1edd8563` |
| `results/day3_7scen_table.csv` | `1fff1e5db1cb055f90d8b54f264257f6204ddc3f2fe38f4bf18135e891cc6e2a` |
| `results/day3_combined_7scen.csv` | `1b5700794bc661c625f0b4575b7bb9ccf1845e545982874dc77b24714cce153f` |
| `results/day2_success.csv` | `7ab3eca93fb4b68bbb92352766cb5d6534b1bb9df927668aa0d331b52dfeffab` |
| `results/day4_eval/networkx/day4_hypotheses_results.csv` | `025d8e8fc04cceae87452c75cb001e705aca96f5d4f07d542001c0dc850eae3b` |
| `results/day4_eval/ortools/day4_hypotheses_results.csv` | `c3493f1cfbc67e4bbce999adf84a89ac253ea6fdf2de339d0797b0930314ae16` |
| `results/day4_eval/networkx/day4_eval_metrics.csv` | `2647a01b4053fc3e115d5f6338963e4990e71e4495c14a618f579bf01f3411bb` |
| `results/day4_eval/ortools/day4_eval_metrics.csv` | `3f28497914a4e40e36438ec58be583f880aa3fefc0021268e486542c7efeb2e3` |
| `results/day4_eval/day4_hypothesis_evaluation.md` | `5dc48bc0f146bfb5578370d1ce48c0d2c9b7a96bac9cd1583dd4c7002d6861da` |

## Demo library (`prototype/recorded/`, recorded on OR-Tools at `0e54504`, tree not clean)

| id | File | SHA-256 | Bytes |
|---|---|---|---|
| `tuning_default` | `tuning_default.json.gz` | `5b9c147e5c30dd9aafd52ff38ee6e52d4cabcfbb762f20137dadf362a8eafcdf` | 183,367 |
| `larger_spike` | `larger_spike.json.gz` | `8f16577286f3288817ee9357e7fe1b499653931b9cab390bc7f9b4ff1ec2363a` | 192,719 |
| `shock_plus_drift` | `shock_plus_drift.json.gz` | `2ffbfd6e19030e8c9d168d282a11d9dfa7a07cb7b63d4fcaf9b78755722938a4` | 194,381 |
| `five_policies` | `five_policies.json.gz` | `4f5df986e6cace92723e95097494bf1e89ea25ebab83d3ff2986239c7eb36f48` | 261,399 |
| `whatif_shock` (what-if) | `whatif_shock.json.gz` | `8b65382842de51d62032a25b543a204051ab898d5cd6cebbac29a02d37121647` | 229,740 |
| page options | `options.json` | `73af79d6e6f987ddbae0e9911fb335f3b228937e302ae20b0ae08d32944fceaa` | |
| results snapshot | `results.json` | `e92c3d5554d1760945b5fef12fa898b7b165dae6dd6d70fb13039a3bea9ede8c` | |

## Offline bundle

| Item | Value |
|---|---|
| File | `prototype/dist/MAVRYX_demo_20261208_194418.zip` (named in `prototype/dist/LATEST.txt`) |
| SHA-256 | `a7edb712f5d923866a1f60355513a64747ade2a5b70d01f57884ee8d78299c12` |
| Size / files | 50.8 MiB; 127 files in the manifest, plus `BUNDLE_MANIFEST.json` and `README_BUNDLE.txt` |
| Contents | research packages `agents`, `environment`, `evaluation`, `forecasting`, `optimization`, `review` (read-only); 5 frozen configs and 10 stored results (read-only); `prototype/` incl. `recorded/` and `wheelhouse/` (16 wheels); 6 demo .bat files; `tests/test_prototype*.py` |
| Manifest | build Python 3.12.10, git HEAD `0e54504…`, `git_tree_clean: false`, pinned versions, SHA-256 of every file |
| Do not use | `…_191118.zip` (incomplete: no runtime wheels), `…_191146.zip` and `…_192204.zip` (superseded) |

## Test counts (each suite separate; not comparable with the historical 233/250)

| Suite | Command | Result |
|---|---|---|
| Pre-existing (non-prototype) tests | `.venv-ortools\Scripts\python.exe -m pytest tests -q --ignore-glob="*test_prototype*"` | **250 passed** (49 s) |
| Prototype tests | `.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype*.py -q` | **203 passed, 5 skipped** (241 s); the skipped 5 are the soak tests |
| Soak | `set MAVRYX_SOAK=1` then `… -m pytest tests/test_prototype_soak.py -q` | **5 passed** (694 s, of which 379 s the laptop was in Modern Standby) |
| Prototype tests in the extracted bundle (fresh `.venv-demo`, offline install) | `demo_install_offline.bat tests`, then `.venv-demo\Scripts\python.exe -m pytest tests -q` | **203 passed, 5 skipped (the 5 soak tests); 2739 s, because the laptop was in Modern Standby 19:46:42–20:28:39 during the run. Self-check afterwards: PASS, 10 s** |

Prototype tests by file (208 collected): `test_prototype.py` 36, `test_prototype_engine.py` 83,
`test_prototype_phase3.py` 25, `test_prototype_phase4.py` 18, `test_prototype_phase5.py` 19, `test_prototype_ui.py`
22, `test_prototype_soak.py` 5.

Self-check: `demo_selfcheck.bat` (or `python -m prototype.selfcheck`). It was PASS in the project (13 s) and PASS
in the final bundle (9 s); 9 of 9 parity cells equal in both.

## Extended parity, OR-Tools: 42 of 42 cells equal

Command: `.venv-ortools\Scripts\python.exe -m prototype.parity`. Output: `prototype/logs/parity_ortools_20261208_190802.md`
and `.json`, 47 s. The value is unmet demand including waiting at the end of the run, compared with
`results/day3_combined_7scen.csv`.

| Scenario | Seed | A0 | A0_none | NominalPlanner | A1 | A1_cd | Oracle |
|---|---|---|---|---|---|---|---|
| COLLAPSE | 7 | 8 = 8 | 3 = 3 | 5 = 5 | 3 = 3 | 3 = 3 | 0 = 0 |
| GRADUAL_DRIFT | 11 | 30 = 30 | 29 = 29 | 31 = 31 | 29 = 29 | 29 = 29 | 28 = 28 |
| LARGER_SPIKE | 3 | 44 = 44 | 34 = 34 | 39 = 39 | 34 = 34 | 34 = 34 | 31 = 31 |
| LONG_HORIZON_REPEATED | 27 | 38 = 38 | 34 = 34 | 35 = 35 | 35 = 35 | 34 = 34 | 22 = 22 |
| MULTI_ZONE_SIMULTANEOUS | 22 | 23 = 23 | 20 = 20 | 21 = 21 | 20 = 20 | 19 = 19 | 10 = 10 |
| SHOCK_PLUS_DRIFT | 18 | 31 = 31 | 25 = 25 | 23 = 23 | 23 = 23 | 23 = 23 | 14 = 14 |
| TUNING | 0 | 12 = 12 | 13 = 13 | 11 = 11 | 12 = 12 | 12 = 12 | 13 = 13 |

(live = stored in every cell.) On NetworkX (`--backend networkx`) the same 42 cells give 32 equal. The 10 that
differ are listed and explained in `results/prototype_phase5_report.md` section E.

## Exact commands

```bat
rem demo day
demo_selfcheck.bat
start_demo.bat                 rem add --present for presenter mode
demo_stop.bat
demo_restart.bat
demo_recorded.bat              rem recorded sessions only, no live engine

rem another laptop (Python 3.12 64-bit installed first)
demo_install_offline.bat       rem add "tests" to also install pytest

rem maintenance (project root, .venv-ortools)
.venv-ortools\Scripts\python.exe -m prototype.make_library     rem re-record the demo library
.venv-ortools\Scripts\python.exe -m prototype.selfcheck --write-expected   rem only after an intended change
.venv-ortools\Scripts\python.exe -m prototype.parity [--backend networkx]
.venv-ortools\Scripts\python.exe -m prototype.benchmark --backends ortools networkx --reference both
.venv-ortools\Scripts\python.exe -m prototype.screens --set 5
.venv-ortools\Scripts\python.exe -m prototype.make_bundle [--no-download]
```

## Modified and untracked files (`git status`, 8 Dec 2026)

Tracked and modified: **`results/day4_summary.md`** only. It was last written on 6 Dec 2026 by the Day 4 work
(30 added lines), not by the prototype. The prototype did not touch it.

Untracked:

| Path | What it is | Commit? |
|---|---|---|
| `prototype/*.py`, `prototype/README.md`, `prototype/RUNBOOK_demo.md` | prototype code and docs | yes |
| `prototype/static/`, `prototype/schema/`, `prototype/bin/` | page, schema, Python finders for the .bat files | yes |
| `prototype/expected_hashes.json`, `prototype/requirements-demo.txt`, `prototype/requirements-tests.txt` | self-check reference hashes and pinned requirements | yes |
| `prototype/recorded/` (8 files, 1.0 MiB) | demo library | yes (small, and needed for recorded mode) |
| `prototype/fixtures/` (2 files, 0.6 MiB) | front-end fixtures used by the UI tests | yes |
| `prototype/logs/` (0.9 MiB) | request log, self-check, parity and benchmark outputs | **no** (machine-specific; quote results in the reports instead) |
| `prototype/run/` | run file of a running demo (empty when stopped) | **no** |
| `prototype/wheelhouse/` (16 wheels, 48.6 MiB) | third-party wheels | **no** (large binaries; rebuilt by `make_bundle`) |
| `prototype/dist/` (4 ZIPs with manifests, 156.3 MiB) | bundles | **no** (large; keep on the USB stick) |
| `prototype/__pycache__/` etc. | caches | no (already in `.gitignore`) |
| `start_demo.bat`, `demo_*.bat` (6 files) | demo launch files | yes |
| `tests/test_prototype*.py` (7 files) | prototype tests | yes |
| `results/prototype_phase1_inspection.md`, `prototype_phase2_report.md` … `prototype_phase5_report.md`, `prototype_final_state.md` | prototype reports | yes |
| `results/prototype_screens/` (70 PNG, 7.7 MiB) | screenshots | optional (large-ish); at least the `*_p4_*` and `*_p5_*` sets if the report links are to work |
| `results/day4_eval/` (634 files, 9.5 MiB) | Day 4 evaluation outputs (pre-existing, read by the page) | owner's decision; not created by the prototype. The bundle includes the 5 files the page reads |
| `results/architecture_figure_notes.md`, `results/fig_mavryx_architecture.{pdf,png,svg}`, `results/perceptron_submission_verification.md`, `results/submission_verification.md` | earlier non-prototype work | owner's decision; not created in Step 5 |

Suggested `.gitignore` additions if the prototype is committed (not made, since `.gitignore` is outside the files
Step 5 may change): `prototype/logs/`, `prototype/run/`, `prototype/wheelhouse/`, `prototype/dist/`.
