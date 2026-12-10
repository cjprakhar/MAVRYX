# results/report: MAVRYX complete technical report

Written 9 December 2026 from the repository at git HEAD `0e54504` plus the uncommitted working tree.
Documentation only: no experiment was rerun, no test was rerun, and no file outside this folder was created or
changed. Nothing was committed.

## Files

| File | What it is |
|---|---|
| `MAVRYX_Complete_Technical_Report.md` | The report (sections 0–12, appendices A–D). Images are linked by relative path: `figures/…`, `../fig_mavryx_architecture.png`, `../prototype_screens/…` |
| `figures/fig01_a1_vs_baselines_forest.png` | A1 vs A0, A0_none and NominalPlanner, paired CIs. Source `results/day3_7scen_table.csv` |
| `figures/fig02_unmet_by_policy_with_oracle.png` | Mean unmet by policy, with the Oracle. Source `results/day3_7scen_table.csv` |
| `figures/fig03_cusum_detection.png` | CUSUM spike delay and false alarms. Source `results/day3_detection.csv` |
| `figures/fig04_day4_lead_time_a2_vs_a1.png` | A1 − A2 by preset and lead, both backends. Source `results/day4_eval/{networkx,ortools}/day4_lead_time_table.csv` |
| `figures/fig05_false_alarm_sweep.png` | False-alarm sweep (exploratory). Source `results/day4_eval/{networkx,ortools}/day4_fa_sweep_table.csv` |
| `figures/fig06_day4b_simulated_reviewers.png` | Simulated reviewers, A1 (exploratory). Source `results/day4b_review_table.csv` |
| `figures/SOURCES.txt` | Source file and caveat of each figure |
| `scripts/make_report_figures.py` | Regenerates the figures from stored files only |
| `scripts/check_report_numbers.py` | Extracts every number in the report and looks it up in the stored summary tables, reports, configs, code and git log; recomputes the few means taken from a per-run file |
| `number_check.txt` | Output of the number check |

Commands (project root): `.venv-ortools\Scripts\python.exe results\report\scripts\make_report_figures.py`, then
`.venv-ortools\Scripts\python.exe results\report\scripts\check_report_numbers.py`.

## Number check

- 2,154 number tokens checked against a **strict** corpus: summary tables only, not the large per-run CSVs, which would match almost any two-decimal number by accident. A test confirmed that the strict corpus rejects made-up values such as 17.71 and 12.68.
- 3 tokens were unmatched: 359, 419 and 529 in the LONG_HORIZON_REPEATED row. These are derived last steps of shock windows (start + duration − 1), so they are correct.
- Means computed directly from `results/day2_metrics_rerun_ortools.csv` (GreedyDemand values; ablation spread; A1_horizon1 equal to A0_none) were recomputed by the script and agree.
- Limitation: a match shows the number exists in a source file, not that it is attached to the right quantity. Small integers match trivially. The figures were also cross-read against the cited tables by hand.

## NOT VERIFIED (also marked in the report)

1. Whether `MAVRYX_Abstract_Fixed.pdf` is byte-for-byte the file submitted in Round 1. The upload is not visible to us.
2. The cause of A2's recorded tuning value 19.533 against the reproduced 19.467 (consistency report C6, open).
3. The backend of the **original** Day 2 run. It was not recorded; the OR-Tools re-run is identical. `day2_summary.md` §3 labels solve times "(networkx)", which looks wrong.
4. The superseded Oracle value 12.67 (`results/headroom.csv`): not reproducible.
5. "Only 2 repositioning moves while a spike was active" (old prototype README): no stored file supports it; removed in Step 7 and not used here.
6. Test counts were **not** re-run for this report. Every count is as recorded in its source, per suite, date and commit.
7. Screenshot captions are taken from the file names and the Step 4–5 reports; the images were not opened one by one.
8. That a fresh clone of the repository runs the prototype (Step 6 checked this only by reading the code).
9. A systematic stress test or worst-case report (promised in the proposal): none was found.
10. The A1 − A1_cd intervals (Day 3) come from a Step 6 computation that is not stored in a CSV.

## Discrepancies found between documents (details in report §10.4)

- `results/architecture_figure_notes.md` says the A2 evaluation is not completed. It was run on 6 Dec 2026.
- `results/perceptron_submission_verification.md` Part 4 says Day 4 is "still running" and that horizon 1 "is not worse". Both are superseded (errata E2, E3).
- The tuning log in `results/a1_frozen_config_v3.json` says "~10%". The corrected figure is 8.5% (E1). The file is frozen and was not edited.
- `results/day2_summary.md` §3 labels its solve times "(networkx)" for what was an OR-Tools run.
- `results/day4_summary.md` stage 0 says all Day 4 runs use NetworkX. That held for tuning; the evaluation ran both backends.
- The prototype engine's constructor default (`DEFAULT_POLICIES` = A0, A1 on SHOCK_PLUS_DRIFT) differs from what the page opens on (`UI_DEFAULT` = A0_none, A1 on TUNING). This is not an error, only easy to misread.
- The offline bundle `MAVRYX_demo_20261208_194418.zip` still carries the pre-Step 7 documentation wording (already listed in `results/consistency_report.md`).

## Figures and tables not produced

- No new figure for the bootstrap sensitivity, the robustness grid or the exploratory family. They are given as tables in the report.
- The prototype screenshots are reused as captured; none were re-taken.
- No Mermaid render was made. The diagram is given as Mermaid source in report §2.1, next to the existing architecture PNG.
