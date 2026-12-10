# MAVRYX claims audit (Step 6, 8 December 2026)

Scope: every file a judge or teammate might read: the prototype page and its JS/Python text sources
(`prototype/static/index.html`, `prototype/static/app.js`, `prototype/results_panel.py`, `prototype/explain.py`,
`prototype/registry.py`, library labels, `prototype/recorded/results.json`), `README.md`, `prototype/README.md`,
`prototype/RUNBOOK_demo.md`, manifests (`prototype/requirements-*.txt`, bundle `MANIFEST`), every `results/*.md`
report, and `results/architecture_figure_notes.md`.
Search patterns: BOCPD; dual price / exact dual; win / wins / outperform / beats; "always"; 90% / anticipation;
fairness; NYC / taxi; A1_cd with A2 together; test counts 116/148/149/233/250/286/162/184/203.
Every corrected number below is quoted from `results/final_numbers.json` / `results/final_tables.md` (section given).

**Rule applied.** Only the prototype page may be edited (wording only). All other hits are listed here and are
**not edited** (results files are historical records; the README's existing sections are not rewritten). The new
README section "Interactive prototype" (appended in Step 6) uses the corrected wording.

## Step 7 update (8 December 2026)

Step 7 allowed corrections to the live front page (`README.md`) and the prototype documentation. Historical
reports stay as written, and `results/errata.md` (E1-E6) records each correction. The Step 6 entries below are
unchanged; this table gives their status now.

| Entry (section 2) | Status after Step 7 |
|---|---|
| #1 `README.md:98-99` "NOT YET RUN" | **Corrected in place** (errata E2) |
| #2 `README.md:111` "Day 4 evaluation: Not run" | **Corrected in place** (E2) |
| #3 `README.md:117-118` open item | **Corrected in place** (E2) |
| #4 `README.md:400` "~90% is foresight" | **Corrected in place** (E1) |
| #5 `README.md:394` "4/7" | Unchanged (correct). COLLAPSE is now known to be **borderline** (`results/bootstrap_sensitivity.md`). The appended README section and `final_tables.md` say so. |
| #6 `README.md:402` travel ×1.3 | Unchanged (outside the Step 7 list); still recommended |
| #7 `README.md:379, 412` old test counts | Unchanged (labelled history) |
| #8, #9 Day 3 "~90%" | Historical; erratum E1 |
| #10 Day 3 horizon-1 row | Historical; erratum E3 |
| #11 Day 2 "5 of 7" | Historical; erratum E4 |
| #12-#16 | Historical; unchanged |
| #17 `prototype/README.md:143` "several scenarios" | Unchanged (not wrong, only vague; outside the Step 7 list) |
| #18 `prototype/README.md:145` "0.4 units" | **Corrected in place** (E5) |
| #19 `prototype/README.md:146` "2 moves while a spike was active" | **Removed** (unverifiable; E5) |
| **New:** `prototype/RUNBOOK_demo.md:88` "up to about 160 ms when a forecaster refits" | **Corrected in place** to "up to about 230 ms" from the saved logs (E6) |
| **New:** the offline bundle `MAVRYX_demo_20261208_194418.zip` | Still contains the old wording of #18, #19 and the runbook line. Not rebuilt (see `results/consistency_report.md`, open item 2). |

The prototype **page** still needed no change. Its results panel shows the stored Day 3 table, including COLLAPSE
vs A0 [+0.03, +3.00] "A1 fewer". The fixed-seed runs agree with it: WIN under all 10 seeds. The page makes no claim
that it is clear-cut, so its text is not wrong.

## 1. The prototype page: no change needed

| Check | Result |
|---|---|
| BOCPD | Appears only as "BOCPD was not implemented" (`index.html:168`); a test enforces it (`tests/test_prototype_ui.py:410-411`). |
| Prices | Labelled "approximate unit prices", a coordinator output, never a planning input (`optimization/coordinator.py:42,83`; schema `benefit` says "not a dual price"). |
| "wins" / "beats" | Not on the page; tests enforce "no ' wins'" (`tests/test_prototype_phase4.py:143`, `test_prototype_ui.py:410`). `engine.evidence()` has internal labels "A1 better / A1 worse" but they are not rendered. |
| "Early warning always helps", "A1 always…", "MAVRYX does better than the Oracle" | Appear only inside the **NOT_ALLOWED** list (`prototype/results_panel.py:35-41`, copied into `prototype/recorded/results.json:686`) and are rendered under a "Not supported by the data" heading. Correct use. |
| A1_cd and A2 | "A1_cd … is a separate variant; A2 is not part of this demonstration and never runs together with CUSUM" (`index.html:168`). |
| Oracle | "clairvoyant benchmark, not a guaranteed lower bound". |
| Fairness / NYC | Not mentioned on the page. |
| Scope | "All results are from simulation with synthetic demand; no real data was used." (`results_panel.py:42`). |

Because no page wording was changed, no prototype test re-run was needed for wording. The full prototype
suite was still re-run in Step 6 (see `results/prototype_phase6_report.md`).

## 2. Hits in other files (listed, not edited)

Severity: **A** = a judge would be misled; **B** = stale or imprecise; **C** = acceptable as written, noted only.

| # | File:line | Current wording (excerpt) | Problem | Corrected wording | Sev |
|---|---|---|---|---|---|
| 1 | `README.md:98-99` | "run_day4.py eval … NOT YET RUN"; "fa_sweep … NOT YET RUN" | Stale: both were run. The evaluation has 6300 runs per backend (`results/day4_eval/`). The false-alarm sweep has 750 runs per backend and is labelled EXPLORATORY (`results/day4_eval/day4_false_alarm_sweep.md`, `results/day4_eval/{networkx,ortools}/day4_fa_sweep_metrics.csv`). | "eval: run 6 Dec 2026, results in `results/day4_eval/` (NetworkX primary, OR-Tools sensitivity). fa_sweep: run, exploratory, `results/day4_eval/day4_false_alarm_sweep.md`." | B |
| 2 | `README.md:111` | "Day 4 pre-registered evaluation (seeds 0-29) \| none \| **Not run.**" | Stale. | "\| `results/day4_eval/day4_hypothesis_evaluation.md` \| H1 and H3 inconclusive on both backends; H2 (false-alarm cost) and H4 (lead-0 sanity check) supported." (final_tables §5) | A |
| 3 | `README.md:117-118` | "The Day 4 evaluation … have not been run … `results/day4_hypotheses.md`, which is not in the repository" | Stale: `results/day4_hypotheses.md` is committed in 0e54504, and the evaluation was run. | Remove the item, or: "Preregistered in `results/day4_hypotheses.md` (commit 0e54504) before the evaluation was run." | B |
| 4 | `README.md:400` | "perfect instantaneous detection recovers only ~10% of the Oracle gap (19.90 vs A0_none 20.47 vs Oracle 14.97) - ~90% of the headroom is foresight." | States the 90% as settled. 19.90 is the best of four move costs (0.05 and 0.25). At the Oracle's own move cost (0.1) it is 20.00, which is 8.5%. The Oracle also knows the realised Poisson counts. Tuning seeds 1000-1029, not the evaluation. | "On tuning seeds 1000-1029 (TUNING, OR-Tools), a planner told the true current rate recovers about 8-10% of the A0_none-to-Oracle gap (20.00 at the Oracle's move cost 0.1; 19.90 at the best of four move costs; A0_none 20.47; Oracle 14.97). The rest is not all anticipation: the Oracle also knows the realised demand counts." (final_tables §3) | A |
| 5 | `README.md:394` | "A1 beats A0 significantly in 4/7 scenarios, but ties A0_none in 6/7 …" | The scenario count is given but no interval, and no table is named. Acceptable, but should cite the table. | "A1 had significantly fewer unmet requests than A0 in 4 of 7 scenarios (paired 95% bootstrap CI, 30 seeds, Day 3 table `results/day3_7scen_table.csv`), tied in 3; tied A0_none in 6 and lost in 1 (LARGER_SPIKE −1.07 [−2.23, −0.03]); tied NominalPlanner in 6 and lost in 1 (COLLAPSE −1.20 [−2.20, −0.17])." | C |
| 6 | `README.md:402` | "A1 beats A0_none significantly only at travel x1.3." | Says "beats" without the interval or the multiple-comparison caveat that `day3_summary.md:300` gives. | "At travel ×1.3 only, A1 had fewer unmet requests than A0_none (+0.43 [0.07, 0.80], one of 7 robustness settings, uncorrected for multiple comparisons)." | B |
| 7 | `README.md:379`, `README.md:412` | "116 tests", "149 tests: 148 passed + 1 skipped" | Historical counts inside dated Day 2 / Day 3 sections; correct for those suites. They must not be quoted as the current count. | No change; current counts per suite are in final_tables §6. | C |
| 8 | `results/day3_summary.md:180`, `results/day3_text_cd.md:12` | "**~90% of the Oracle's advantage is anticipating the shock before it starts**" | Same as #4. Already flagged by `results/day4_summary.md:18` and `results/perceptron_submission_verification.md:195`. | Same as #4. | A |
| 9 | `results/day3_summary.md:309`, `results/day3_text_tail.md:12` | "~90% of it is foresight of the shock." | Same as #4. | Same as #4. | A |
| 10 | `results/day3_summary.md:327`, `results/day3_text_tail.md:30` | "Multi-step (rolling-horizon) planning beats myopic planning \| Not supported \| … the longer horizon loses 1" | The verdict "not supported" stands. But A1_horizon1 is run-for-run identical to A0_none (210 of 210 runs, 0 repositioning trips), and `day2_a1_vs_h1.csv` holds the same numbers as `day2_a1_vs_a0none.csv`. So this is not a test of multi-step vs myopic **planning**; it repeats A1 vs no repositioning. | "Not testable with this ablation: with a one-step horizon the frozen A1 never repositions and equals A0_none run for run, so the comparison repeats A1 vs A0_none (6 ties, 1 loss on LARGER_SPIKE −1.07 [−2.23, −0.07], uncorrected)." (final_tables §4) | A |
| 11 | `results/day2_summary.md:218`, `results/day2_interpretation.md:8` | "A0_none … is statistically indistinguishable from A1 in 5 of 7 scenarios; it is nominally better in LARGER_SPIKE (… CI [0.07, 2.23] …) and in the rest within +-0.7." | Miscount. `results/day2_a1_vs_a0none.csv` gives 6 intervals containing 0 and 1 excluding it (LARGER_SPIKE). The CI [0.07, 2.23] is the sign-flipped form of the file's [−2.23, −0.07]; it is correct. | "… indistinguishable from A1 in 6 of 7 scenarios; in LARGER_SPIKE A0_none had 1.07 fewer unmet (A0_none − A1 = −1.07 [−2.23, −0.07])." | B |
| 12 | `results/day3_summary.md:34` | "the Day-2 evaluation-seed loss (1.07 unmet, CI [0.07, 2.23] …)" | Correct for the Day 2 bootstrap (`day2_report.py`). The Day 3 table re-bootstraps the same runs and gives [−2.23, −0.03] (lower edge differs by 0.04). See consistency report C2. | Quote one convention with its source, e.g. "−1.07 [−2.23, −0.03] (Day 3 table)". | C |
| 13 | `results/day3_summary.md:192`, `results/day3_text_expl.md:7` | "(A1 beats A0 only in OVERDISPERSED)" | Exploratory, post hoc family; "beats" without the interval in the sentence. | "(A1 had significantly fewer unmet than A0 only in OVERDISPERSED; exploratory, post hoc)." | C |
| 14 | `results/prototype_phase1_inspection.md:527` | "use 'A1 beat A0 in 2 of 7 scenarios' wording" | Conflates the pre-set **criterion** (met in 2 of 7, Day 2) with significant differences vs A0 (4 of 7, Day 3 table; 3 of 7 on the Day 2 bootstrap, see C1). | "Say: 'the pre-set success criterion was met in 2 of 7 scenarios; A1 had significantly fewer unmet than A0 in 4 of 7 (Day 3 table) and tied the two strong baselines in 6 of 7.'" | B |
| 15 | `results/prototype_phase1_inspection.md:527` | "lost to A0 on LARGER_SPIKE seed 0 (A0 36, A1 51)" | **Verified in Step 6**: `results/day3_combined_7scen.csv`, LARGER_SPIKE seed 0, unmet incl. pending: A0 36, A0_none 48, A1 51. Correct as a single-seed example. | Keep it, labelled "one seed (seed 0); over 30 seeds A1 vs A0 on LARGER_SPIKE is a tie, −0.17 [−2.83, +2.43]". | C |
| 16 | `results/prototype_phase1_inspection.md:14` | "A1 beats the baselines in few scenarios" | Vague; mixes A0 with the strong baselines. | "A1 has significantly fewer unmet than A0 in 4 of 7 scenarios but never beats A0_none or NominalPlanner (6 ties, 1 loss each)." | B |
| 17 | `prototype/README.md:143` | "A1 had fewer unmet requests than A0 on several scenarios, not on all of them." | Vague; no count or interval. | "A1 had significantly fewer unmet requests than A0 in 4 of 7 scenarios (paired 95% CI, 30 seeds, Day 3 table) and tied in 3." | B |
| 18 | `prototype/README.md:145` | "A1 rarely repositions (about 0.4 units per run on SHOCK_PLUS_DRIFT)" | Wrong unit: 0.37 is **repositioning trips** per run (`reposition_trips`, `results/day3_combined_7scen.csv`). "units_moved" for A1 on SHOCK_PLUS_DRIFT is 199.7, because it includes dispatch. | "A1 rarely repositions (0.37 repositioning trips per run on SHOCK_PLUS_DRIFT; 0.3-4.3 across the 7 scenarios)." | B |
| 19 | `prototype/README.md:146` | "only 2 repositioning moves were made while a spike was active" | **Unverified in Step 6**: no stored file found that gives this count. | Remove, or recompute from the per-step logs before quoting. | B |
| 20 | `results/perceptron_submission_verification.md:80` | "one agent … that outperforms it when demand suddenly shifts" | A quotation of the competition brief's task statement, not a result claim. | No change. | C |
| 21 | `results/submission_verification.md:76-77, 173` | BOCPD, "exact dual prices", "90% anticipation" in `Downloads/*.docx` | These are files **outside the repository**. The verification file already flags them as needing correction. Not audited here. | Fix in the external documents before submission (not part of this repo). | C (external) |
| 22 | `results/day4_eval/day4_hypothesis_evaluation.md:17`, `results/day4_summary.md:39` | "H3 … A2 beats Nominal_warn \| … **Inconclusive**" | The hypothesis title, with the verdict and CI next to it. Correct. | No change. | C |
| 23 | `README.md:130, 318, 357`; `results/day3_summary.md:312, 329`; `results/perceptron_submission_verification.md:150-172` | BOCPD / fairness / NYC taxi | All say "not implemented", "out of scope" or "not built". Correct. | No change. | C |

### Searched and found clean
- `prototype/RUNBOOK_demo.md`: "BOCPD was **not** implemented; never say A1 'wins'" (line 69). Clean.
- `results/architecture_figure_notes.md`: separate variants; BOCPD and dual-price corrections in its table (lines 9, 46-47). Clean.
- `results/prototype_phase2_report.md` … `prototype_phase5_report.md`: BOCPD only as "not implemented"; the "Not allowed" claims appear as a list of forbidden claims. Clean.
- Test-count mentions in the reports each carry their suite (e.g. "250 passed (pre-existing)", "203 passed, 5 skipped (prototype)"). The only combined count, 286, is labelled "incl. 36 prototype tests". Clean.
- Fairness in `tests/test_simulation.py` refers to **dispatch** fairness (identical traces), not a fairness objective. Not a claim.

## 3. Wording to use (for the deck, one-pager and talk)

- "A1 had significantly fewer unmet requests than the return-home baseline A0 in 4 of 7 scenarios (paired 95% bootstrap CI, 30 seeds) and tied in 3. One of the four, COLLAPSE, is borderline. Against the two strong baselines, no repositioning (A0_none) and a nominal-forecast planner, it tied in 6 of 7 and lost in 1. The pre-set success criterion was met in 2 of 7." *(Step 7: COLLAPSE borderline added.)*
- "Knowing the true current rate recovers about 8.5% of the gap to the Oracle on tuning seeds (at the Oracle's move cost). The rest includes the Oracle's knowledge of random demand, not only of the shock." *(Step 7: replaces the "8-10%" bullet below.)*
- "Early warning (A2, Day 4): the preregistered test H1 (A1 − A2, moderate warnings, lead 5, pooled) was inconclusive on both backends: +0.42 [−0.54, +1.39] (NetworkX) and −0.11 [−1.07, +0.84] (OR-Tools). False alarms have a measurable cost (H2 supported)."
- "Change detection: a Poisson CUSUM (not BOCPD) detects spikes 1.6-7.4 steps after onset, with 0.17-0.40 false alarms per 100 steps, and gave no gain in unmet requests."
- "Prices are approximate per-zone unit prices, output by the coordinator; they are not exact dual prices and are not a planning input."
- "A1_cd (CUSUM) and A2 (early warning) are separate variants of A1; no configuration runs both."
- "Knowing the true current rate recovers about 8-10% of the gap to the Oracle on tuning seeds; the rest is not attributable to anticipation alone."
- Never: "A1 always beats A0", "A1 beats the strong baselines", "A2 beats A1 / the nominal planner", "ACI improves allocation", "early warning always helps", "MAVRYX beats the Oracle".
