# MAVRYX consistency report (Step 6, 8 December 2026)

Numbers that appear in more than one document with **different values**. For each: where each value appears
(file:line), why they differ, and which value the stored data supports. The single source for quoting is
`results/final_numbers.json` (rendered as `results/final_tables.md`). No file listed here was edited, except the
new files of Step 6.

Each row was checked against the stored CSV/JSON named. "Supported" means the stored data reproduces the value.

## Step 7 update (8 December 2026): status of each conflict

The Step 6 table further down is kept unchanged. This section records what Step 7 did about each conflict.
"Resolved" means the value to quote is settled and documented. Historical files keep their old values by rule;
`results/errata.md` records the corrections.

| # | Status after Step 7 | Where resolved |
|---|---|---|
| C1 COLLAPSE lower bound 0.00 vs 0.03 | **Resolved.** Both stored tables were reproduced exactly with the project's code: they are two random draws, 5,000 resamples each, from one generator shared across cells. Under 10 fixed bootstrap seeds × 20,000 resamples COLLAPSE vs A0 is a WIN every time (lower bound 0.033-0.067). It is only just a WIN: 0.024 of the bootstrap means are ≤ 0. Quote "4 of 7, COLLAPSE borderline". The success criterion (2 of 7) is the same under all 10 seeds: COLLAPSE fails C2. | `results/bootstrap_sensitivity.md`; `final_tables.md` §1 (marked †) |
| C2 LARGER_SPIKE A1 vs A0_none upper bound −0.07 vs −0.03 | **Resolved.** A LOSS under all 10 seeds, with the upper bound −0.03 to −0.07: borderline. | same |
| C3 COLLAPSE A1 vs NominalPlanner CI | **Resolved.** A LOSS under all 10 seeds (upper bound −0.17 to −0.20); not borderline. | same |
| C4, C4b, C4c TUNING Oracle 12.50 / 12.97 / 12.67 / 14.97 / 15.17 | **Resolved.** Each value is traced to its file, solver, seed set and move cost. Quote 12.50 (OR-Tools, paired), 12.97 (NetworkX), 14.97 (diagnostic only), 15.17 (A2 tuning only). Never quote 12.67. The whole of `headroom.csv` is superseded. | `results/oracle_reconciliation.md` |
| C5 19.90 vs 20.00 | **Resolved.** Quote 20.00 (8.5%, move cost 0.1); 19.90 only as "best of four". README corrected in place. The Day 3 and Day 4 summaries are unchanged (historical). | `results/errata.md` E1 |
| C6 A2 tuning 19.533 vs 19.467 | **Not resolved.** The cause is still unknown. Re-runs give 19.467. Quote 19.47 with "tuning seeds, no CI". | – |
| C7 Day 2 "5 of 7" vs 6 of 7 | **Resolved.** 6 of 7 is correct. Day 2 files unchanged (historical). | `results/errata.md` E4 |
| C8 Step 5 refit latency column | **Resolved.** The saved-log values are now in `final_tables.md` §6. `prototype/RUNBOOK_demo.md:88` ("up to about 160 ms") was corrected to "up to about 230 ms". The Step 5 report is unchanged (historical). | `results/errata.md` E6 |
| C9 "A1 beat A0 in 2 of 7" (phase 1 inspection) | **Not corrected** (historical report). The wording to use is in `claims_audit.md` #14. | `results/claims_audit.md` |
| C10 "0.4 units per run" | **Resolved.** `prototype/README.md` now says 0.37 repositioning trips per run. The unverified "2 moves while a spike was active" was removed. | `results/errata.md` E5 |
| C11 horizon-1 reading | **Resolved.** The ablation does not test multi-step vs myopic planning. Day 3 files unchanged (historical). | `results/errata.md` E3 |
| C12 NominalPlanner pooled 21.45 vs 21.89 | Not a conflict (two backends). | – |

### Disagreements still open after Step 7

1. **C6**: the recorded A2 value 19.533 vs the reproduced 19.467; cause unknown.
2. **The offline bundle has the old documentation text.** `prototype/dist/MAVRYX_demo_20261208_194418.zip`, the one `LATEST.txt` names, contains the pre-Step 7 `prototype/README.md` ("about 0.4 units per run") and `prototype/RUNBOOK_demo.md` ("up to about 160 ms"). The bundle is generated and not committed. Rebuilding it (`python -m prototype.make_bundle`) would fix this, but it was not done in Step 7, because it changes the demo artefact the runbook points to.
3. **The historical reports keep their old wording by rule:**
   - `results/day2_summary.md`, `day2_interpretation.md`, `day3_summary.md`, `day3_text_*.md`;
   - `results/day4_summary.md:18` (uses 19.90);
   - `results/prototype_phase1_inspection.md`, `prototype_phase5_report.md`;
   - `results/unification_report.md:78`.

   Readers are pointed to `results/errata.md` from the README.
4. **Two pairs of bootstrap intervals for the same comparison stay in the stored files:** the Day 2 and Day 3 tables (C1-C3). They differ by one grid step (1/30 = 0.033), and no verdict except COLLAPSE C1 depends on it.

## Step 6 table (8 December 2026, unchanged)

| # | Quantity | Value / location | Value / location | Cause | Use |
|---|---|---|---|---|---|
| C1 | A1 vs A0, COLLAPSE, paired 95% CI lower bound | **0.00** [0.00, 2.97]: `results/day2_summary.md:40`, `:215`; `results/day2_interpretation.md:5`; `results/day2_success.csv` | **0.03** [0.03, 3.00]: `results/day3_summary.md:69`; `results/day3_7scen_table.csv` | Two bootstrap runs over the same 30 paired runs (`evaluation/day2_report.py` vs `evaluation/day3_report.py`). The bound sits on 0, so the verdict flips (tie vs WIN). Consequently "significant wins vs A0" is **3 of 7** on the Day 2 bootstrap and **4 of 7** on the Day 3 table. | Both are supported by their own files. Quote "4 of 7 (Day 3 table)" with the source, and say COLLAPSE is borderline. The criterion count (2 of 7) uses Day 2 and is unaffected (COLLAPSE fails C2 anyway). |
| C2 | A1 vs A0_none, LARGER_SPIKE, CI upper bound (A0_none − A1) | **−0.07** [−2.23, −0.07]: `results/day2_a1_vs_a0none.csv`, `results/day2_a1_vs_h1.csv`; as the sign-flipped [0.07, 2.23] in `results/day2_summary.md:218`, `results/day2_interpretation.md:8`, `results/day3_summary.md:34` | **−0.03** [−2.23, −0.03]: `results/day3_summary.md:55`, `results/day3_7scen_table.csv` | Same cause as C1 (two bootstrap runs). The verdict (LOSS) is the same. | Either, with its source. final_tables §1 uses −0.03 (Day 3 table); §4 uses −0.07 (Day 2 file). |
| C3 | A1 vs NominalPlanner, COLLAPSE CI | [−2.27, −0.20]: `results/day2_summary.md:171` | [−2.20, −0.17]: `results/day3_7scen_table.csv`, `results/day3_summary.md:69` | Same cause as C1. Verdict the same (LOSS). | Day 3 table. |
| C4 | Oracle, TUNING (unmet per run) | **12.50**: `results/day3_7scen_table.csv`, `results/day4_summary.md:16,50`, `results/day4_eval/day4_backend_comparison.md:66-67` | **12.67**: `results/headroom.csv`, `results/day2_summary.md:17`, `results/day4_summary.md:11` | 12.67 is the Day 2 Stage A check, before the Oracle move cost was frozen (0.03), with no solver recorded. It is not reproducible: a re-run gives 12.97 on NetworkX (`results/day4_summary.md:17`). | **12.50** (evaluation seeds 0-29, OR-Tools, frozen move cost 0.1). 12.67 is superseded. |
| C4b | Oracle, TUNING | 12.97: `results/day4_eval/networkx/day4_means.csv`, `results/day4_eval/day4_backend_comparison.md:66` | 12.50 (above) | Different backend (NetworkX), same seeds. Both are correct for their backend. | 12.50 with OR-Tools results; 12.97 only with NetworkX results. Never mix. |
| C4c | Oracle, TUNING | 14.97: `results/diag_current_rate_tuningseeds.csv`, `results/day3_summary.md:326`, `README.md:400` | 15.17 (15.167): `results/a2_frozen_config_v1.json`, `results/day4_hypotheses.md:10`, `README.md:110`, `results/unification_report.md:62` | Both use **tuning seeds 1000-1029**, not the evaluation. 14.97 is OR-Tools; 15.17 is NetworkX. | Diagnostic or tuning context only, always named with its seeds and backend. |
| C5 | Current-rate (perfect detection) diagnostic | **19.90**, "~10% of the gap": `results/day3_summary.md:180,326`, `results/day3_text_cd.md:12`, `results/day3_text_tail.md:29`, `README.md:400`, `results/day4_summary.md:16,18` | **20.00**, 8.5% (move cost 0.1, the Oracle's own); 19.90 at move cost 0.05 and 0.25; 20.63 at 0.5: `results/diag_current_rate_tuningseeds.csv` | The quoted value is the **lowest of four move-cost variants**, a selection. | Quote "about 8-10% (20.00 at the Oracle's move cost; 19.90 at the best of four)". final_tables §3. |
| C6 | A2 (selected) tuning-seed unmet | 19.533: `results/a2_frozen_config_v1.json`, `README.md:119` | 19.467 (19.47): `results/day4_tuning_log.csv`, `README.md:110,120`, `results/day4_hypotheses.md:9`, `results/unification_report.md:62,79-80` | Already documented as unexplained (`results/unification_report.md:79-80`). Re-runs give 19.467. | **19.47** (reproduced). Tuning seeds only, no CI; not evidence that A2 is better. |
| C7 | A0_none vs A1, Day 2: number of ties | "indistinguishable … in **5 of 7**": `results/day2_summary.md:218`, `results/day2_interpretation.md:8` | **6 of 7** ties + 1 loss: `results/day2_a1_vs_a0none.csv` (6 intervals contain 0); `results/day3_summary.md:323`; `README.md:394` | Miscount in the Day 2 text. The same paragraph names only one exception (LARGER_SPIKE). | **6 ties, 1 loss.** |
| C8 | Prototype "Tick on refit steps" latency (NetworkX, median / max ms) | 60.5/77.3 (2 pol.), 58.7/80.7 (2+Oracle), 119.0/161.1 (5 pol.), 124.2/161.3 (5+Oracle): `results/prototype_phase5_report.md:204-207` | 58.3/76.0, 64.2/86.0, 118.7/157.5, 126.4/173.6: `prototype/logs/benchmark_networkx_20261208.md:8,25,18,35` | The Step 5 report column came from an earlier, unsaved run; the saved log is a later run. The HTTP-step columns on those lines **do** match the log. | **The saved log.** This was my error in the Step 5 report (not edited, per the Step 6 rules). final_tables §6 uses HTTP-step figures only, from the logs. |
| C9 | A1 vs A0, "won in 2 of 7" | "A1 beat A0 in 2 of 7 scenarios": `results/prototype_phase1_inspection.md:527` | criterion met 2 of 7 (`results/day2_success.csv`); significant fewer unmet than A0 in 4 of 7 (`results/day3_7scen_table.csv`) | Mixes the success criterion with the significance count. | "criterion met in 2 of 7; significantly fewer unmet than A0 in 4 of 7 (Day 3 table)". |
| C10 | A1 repositioning, SHOCK_PLUS_DRIFT | "about 0.4 **units** per run": `prototype/README.md:145` | 0.37 **repositioning trips** per run; 199.7 units moved per run including dispatch: `results/day3_combined_7scen.csv` | Wrong unit name. | "0.37 repositioning trips per run". |
| C11 | Horizon-1 ablation reading | "the longer horizon loses 1" (planning-horizon finding): `results/day3_summary.md:327`, `results/day3_text_tail.md:30` | A1_horizon1 ≡ A0_none in 210/210 runs; `day2_a1_vs_h1.csv` = `day2_a1_vs_a0none.csv` value for value (checked in Step 6) | Same numbers, but the interpretation changes: it is not a horizon comparison. | final_tables §4. |
| C12 | Pooled NominalPlanner, Day 4 | 21.45 (NetworkX) | 21.89 (OR-Tools): `results/day4_eval/{networkx,ortools}/day4_means.csv` | Backend difference (only 45/150 NominalPlanner runs identical; `results/day4_eval/day4_backend_comparison.md`). Not an error. | Quote each with its backend. |

## Checked and consistent (same value everywhere it appears)

- 7-scenario A1 / A0 / A0_none / NominalPlanner / Oracle means (OR-Tools, seeds 0-29): `day2_summary.md`, `day3_summary.md`, `day3_7scen_table.csv`, `README.md:394` and the prototype's recorded results all agree with `day3_combined_7scen.csv`.
- Criterion met 2 of 7 (TUNING, SHOCK_PLUS_DRIFT): `README.md:375`, `day2_summary.md:214`, `day2_success.csv`.
- CUSUM: spike delay 1.6-7.4 steps, 0.4 false alarms per 100 steps on no-shock data (`README.md:400` = `day3_noshock_metrics.csv` 0.40).
- Day 4 H1–H4 diffs and CIs: `day4_summary.md`, `day4_eval/day4_hypothesis_evaluation.md` and both `day4_hypotheses_results.csv` agree.
- Day 4 backend agreement counts (computed in Step 6 from the two metric files) equal `day4_eval/day4_backend_comparison.md` for every policy.
- Prototype HTTP-step latency in `prototype_phase5_report.md:204-207` (first column) equals `prototype/logs/benchmark_networkx_20261208.md`.
- Bundle SHA-256 `a7edb712…` in `prototype_phase5_report.md:238` equals `prototype/dist/LATEST.txt`.

## Test counts (not inconsistencies, but easy to misquote)

116, 148 + 1 skipped, 180, 202, 233, 250, 286, 162, 184 + 5 skipped and 203 + 5 skipped are counts of **different
suites at different commits** (final_tables §6). Each is correct in its own source. Never combine them into one
number or compare them as if they were one suite. The Step 6 re-runs are recorded in
`results/prototype_phase6_report.md`.
