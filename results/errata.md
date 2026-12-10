# MAVRYX errata (Step 7, 8 December 2026)

Historical reports and raw results are **not edited**. This file records where an earlier statement is wrong or
misleading, what the stored data support, and the wording to use from now on. The live documents (`README.md`,
`prototype/README.md`, `prototype/RUNBOOK_demo.md`) were corrected in place. Each corrected line carries
"[corrected 8 Dec 2026]"; the diffs are in `results/prototype_phase7_report.md`. Numbers are from
`results/final_numbers.json` / `results/final_tables.md` unless another source is named.

Line numbers refer to the files as they stand on 8 Dec 2026. For `README.md` they are the line numbers **before**
the Step 7 correction.

---

## E1. "About 90% of the Oracle's advantage is anticipation"

**Original statements**
- `README.md:400`: "Diagnostic: *perfect* instantaneous detection recovers only ~10% of the Oracle gap (19.90 vs A0_none 20.47 vs Oracle 14.97) - ~90% of the headroom is foresight." **(corrected in place)**
- `results/day3_summary.md:180` and `results/day3_text_cd.md:12`: "Perfect instantaneous detection closes ~10% of the A0_none -> Oracle gap; **~90% of the Oracle's advantage is anticipating the shock before it starts**".
- `results/day3_summary.md:309` and `results/day3_text_tail.md:12`: "~90% of it is foresight of the shock."
- Related: `results/day3_summary.md:326` and `results/day3_text_tail.md:29` quote "19.90 vs 20.47 vs Oracle 14.97". `results/day4_summary.md:18` computes "(20.47 - 19.90) / (20.47 - 14.97) = 10%". It already says the other 90% is not all anticipation, but it uses the 19.90 variant.

**What the stored data support** (`results/diag_current_rate_tuningseeds.csv`; TUNING; **tuning seeds 1000-1029**, not the evaluation seeds; OR-Tools 9.15.6755; mean unmet per run):

| A0 | A0_none | A1 | NominalPlanner | current-rate Oracle, move cost 0.05 / **0.1** / 0.25 / 0.5 | full Oracle (move cost 0.1) |
|---|---|---|---|---|---|
| 22.93 | 20.47 | 20.37 | 20.30 | 19.90 / **20.00** / 19.90 / 20.63 | 14.97 |

- The current-rate Oracle is a planner told the true **current** demand rate: zero detection delay, no foresight.
- At the full Oracle's own move cost (0.1) it reaches **20.00**. That recovers (20.47 − 20.00) / (20.47 − 14.97) = **8.5%** of the A0_none-to-Oracle gap.
- **19.90** (10.3%) is the best of the four move costs (0.05 and 0.25 tie). It is a selection, not the like-for-like value.
- The rest of the gap (about 90%) is the difference between knowing the current rate and knowing the realised future demand of the run. The full Oracle sees the realised Poisson counts, including random fluctuations in zones and steps with no shock. So that remainder is **not** all "anticipating the shock".
- No experiment separates shock anticipation from knowledge of the Poisson noise.

**Corrected wording.** "On tuning seeds 1000-1029 (TUNING, OR-Tools), a planner told the true current demand rate
(no foresight) recovers about 8.5% of the gap between A0_none and the full Oracle at the Oracle's own move cost
(20.00 vs A0_none 20.47 vs full Oracle 14.97). The best of four move costs gives 19.90, about 10%. The remaining
gap includes the Oracle's knowledge of the realised Poisson noise as well as of the shock, so it must not be called
shock anticipation without that caveat."

---

## E2. "The Day 4 evaluation was not run"

**Original statements**
- `README.md:98`: "`run_day4.py eval` # evaluation seeds 0-29. NOT YET RUN" **(corrected in place)**
- `README.md:99`: "`run_day4.py fa_sweep` # exploratory false-alarm sweep. NOT YET RUN" **(corrected in place)**
- `README.md:111`: "Day 4 pre-registered evaluation (seeds 0-29) | none | **Not run.**" **(corrected in place)**
- `README.md:117-118`: "The Day 4 evaluation on seeds 0-29 and the false-alarm sweep have not been run. … `results/day4_hypotheses.md`, which is not in the repository" **(corrected in place)**
- Related, correct at its date: `results/unification_report.md:78` ("`results/day4_hypotheses.md` … is not in the repository"). That was before commit 0e54504.

**What the stored data support**
- **Preregistration:** the hypotheses were committed in `results/day4_hypotheses.md` at 0e54504, 6 Dec 2026 06:45 (+0530).
- **Evaluation run:** it started at 07:22 the same day (`results/day4_eval/logs/run_networkx.log`).
  - It used `results/day4_eval/scripts/run_eval.py`, not `run_day4.py eval` (`results/day4_eval/day4_reproducibility_report.md`).
  - 6300 runs per backend: NetworkX primary, OR-Tools sensitivity.
- **False-alarm sweep:** 750 runs per backend, labelled EXPLORATORY, run by the same script (`results/day4_eval/{networkx,ortools}/day4_fa_sweep_metrics.csv`, `results/day4_eval/day4_false_alarm_sweep.md`). The OR-Tools log ends with "eval rows 6300, sweep rows 750, solver fallbacks 0 + 0".
- **Outcome:** H1 and H3 are inconclusive on both backends; H2 and H4 are supported (`results/day4_eval/day4_hypothesis_evaluation.md`).

**Corrected wording.** "The preregistered Day 4 evaluation (seeds 0-29) and the exploratory false-alarm sweep were run
on 6 Dec 2026, after the hypotheses were committed. H1 (A2 vs A1) and H3 (A2 vs Nominal_warn) were inconclusive on
both backends. H2 (false alarms cost extra repositioning trips and extra unmet requests) and H4 (lead-0 sanity
check) were supported."

---

## E3. "Multi-step planning beats myopic planning", listed as tested

**Original statements**
- `results/day3_summary.md:327` and `results/day3_text_tail.md:30`: "Multi-step (rolling-horizon) planning beats myopic planning | **Not supported** | A1 vs A1_horizon1: ties in 6/7, the longer horizon loses 1 (`results/day2_a1_vs_h1.csv`)".
- Related, correct but partial: `results/day2_summary.md:219` and `results/day2_interpretation.md:9` ("`A1_horizon1` reproduces A0_none exactly on TUNING").

**What the stored data support** (checked in Step 6 on `results/day2_metrics_rerun_ortools.csv`)
- With a one-step horizon, the frozen A1 makes **0** repositioning trips in all **210** runs (7 scenarios × 30 seeds).
- It is identical to `A0_none` in 210 of 210 runs: unmet, units moved, repositioning trips and requests served.
- `results/day2_a1_vs_h1.csv` contains exactly the same numbers as `results/day2_a1_vs_a0none.csv`.

**What the ablation does show.** A1_horizon1 is `A0_none`, so "A1 vs A1_horizon1" is "A1 vs A0_none". That gives 6
ties and 1 loss (LARGER_SPIKE −1.07 [−2.23, −0.07], uncorrected), i.e. A1's few repositioning trips did not help.

**What it does not show.** Nothing about look-ahead. A one-step planner that never moves a unit cannot separate the
value of a longer horizon from the value of repositioning at all. Multi-step versus myopic planning was **not
tested**.

**Corrected wording.** "Not tested. With a one-step horizon the frozen A1 never repositions and equals A0_none run for
run, so the horizon-1 ablation repeats the comparison with A0_none (6 ties, 1 loss on LARGER_SPIKE). It is not
evidence for or against multi-step planning."

---

## E4. Day 2: "A0_none ties A1 in 5 of 7"

**Original statements.** `results/day2_summary.md:218` and `results/day2_interpretation.md:8`: "A0_none … is
statistically indistinguishable from A1 in 5 of 7 scenarios; it is nominally better in LARGER_SPIKE (A1 worse by
1.07, CI [0.07, 2.23] …) and in the rest within +-0.7."

**What the stored data support** (`results/day2_a1_vs_a0none.csv`)
- 6 of the 7 intervals of (A0_none − A1) contain 0.
- 1 excludes it: LARGER_SPIKE −1.07 [−2.23, −0.07]. The quoted "[0.07, 2.23]" is the same interval with the sign flipped (A1 − A0_none) and is correct.
- The Day 3 table and 10 fixed bootstrap seeds agree: 6 ties and 1 loss (`results/bootstrap_sensitivity.md`).
- The LARGER_SPIKE loss is **borderline**: the upper bound is −0.03 to −0.07 depending on the bootstrap draw.

**Corrected wording.** "A0_none is statistically indistinguishable from A1 in 6 of 7 scenarios; in LARGER_SPIKE
A0_none had 1.07 fewer unmet requests per run (A0_none − A1 = −1.07 [−2.23, −0.07]; borderline)."

---

## E5. Prototype README: "about 0.4 units per run"

**Original statement.** `prototype/README.md:145-146`: "A1 rarely repositions (about 0.4 units per run on
SHOCK_PLUS_DRIFT). On SHOCK_PLUS_DRIFT and TUNING, 30 seeds each, only 2 repositioning moves were made while a spike
was active." **(corrected in place)**

**What the stored data support**
- A1 on SHOCK_PLUS_DRIFT, evaluation seeds 0-29, OR-Tools, made **11 repositioning trips in 30 runs = 0.37 per run**, in 9 of the 30 runs.
  - Sources: `reposition_trips` in `results/day3_combined_7scen.csv` (= `results/day2_metrics_rerun_ortools.csv`); `repo_trips` = 0.3667 in `results/day3_7scen_table.csv`.
- The unit is **repositioning trips**. A1's "units moved" on SHOCK_PLUS_DRIFT is 199.7 per run, because it includes dispatch trips.
- Across the 7 scenarios A1 makes 0.3-4.3 repositioning trips per run (TUNING 1.43, LARGER_SPIKE 1.30, LONG_HORIZON_REPEATED 4.30).
- The second sentence ("only 2 repositioning moves … while a spike was active") **could not be verified**: no stored file gives repositioning by step. It was removed from the prototype README, not replaced.

**Corrected wording.** "A1 rarely repositions: 0.37 repositioning trips per run on SHOCK_PLUS_DRIFT, 0.3-4.3 across
the 7 scenarios (`repo_trips`, `results/day3_7scen_table.csv`)."

---

## E6. Step 5 report: "Tick on refit steps" latency column

**Original statement.** `results/prototype_phase5_report.md:204-207`, column "Tick on refit steps (median / max)",
NetworkX: 2 policies 60.5 / 77.3 ms; 2 policies + Oracle 58.7 / 80.7; 5 policies 119.0 / 161.1; 5 policies + Oracle
124.2 / 161.3. That column came from an earlier run whose output was not saved. The HTTP-step column on the same
lines **does** match the saved log.

**What the saved log supports** (`prototype/logs/benchmark_networkx_20261208.md`, lines 8, 25, 18, 35; 9 refit steps
each; median / max in ms):

| setup | Step 5 report (wrong) | saved log (correct) |
|---|---|---|
| 2 policies | 60.5 / 77.3 | **58.3 / 76.0** |
| 2 policies + Oracle | 58.7 / 80.7 | **64.2 / 86.0** |
| 5 policies | 119.0 / 161.1 | **118.7 / 157.5** |
| 5 policies + Oracle | 124.2 / 161.3 | **126.4 / 173.6** |

**Related live text, corrected in place:** `prototype/RUNBOOK_demo.md:88` said "A step normally takes 20–90 ms, or up
to about 160 ms when a forecaster refits".
- The saved logs give HTTP step medians of 24-49 ms and 95th percentiles of 42-87 ms.
- Refit-step ticks reach **233 ms** (OR-Tools, 5 policies, Step 6 log) and 174 ms on NetworkX.
- All of these are below the page's tick floor for that setup (200 ms for 2 policies, 300 ms for 3-5, 350 ms on NetworkX).

The full refit table, both backends, is in `results/final_tables.md` section 6.

**Corrected wording.** "A step request normally takes 24-49 ms (median; 95th percentile 42-87 ms). Steps where a
forecaster refits take up to about 230 ms. The page then waits for its tick: 200 ms for 2 policies, 300 ms for 3-5,
350 ms on NetworkX."

---

## Not corrected (listed for completeness)

These are recorded in `results/claims_audit.md`. They are not errors of fact and were outside the Step 7 correction
list, so their files were left unchanged:
- `README.md:394`: "A1 beats A0 significantly in 4/7": correct; COLLAPSE is borderline (see `results/bootstrap_sensitivity.md`).
- `README.md:402`: "A1 beats A0_none significantly only at travel x1.3" has no interval in that line.
- `prototype/README.md:143`: "several scenarios" is vague; the count is 4 of 7.
- `results/prototype_phase1_inspection.md:14, 527`: vague, or conflates the criterion with the significance count.
