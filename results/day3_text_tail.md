
Reading: the ranking is stable across fleet size, travel scale and max_wait - A0 (return-home) is nearly always worst; A0_none, NominalPlanner, A1 and A1_cd stay within ~1 unmet of each other; the Oracle is always far ahead.
A1 / A1_cd beat A0_none significantly only at travel x1.3 (A1 +0.43 [0.07, 0.80]; A1_cd +0.77 [0.27, 1.33]); NominalPlanner beats A0_none only at max_wait=6 (+1.13 [0.20, 2.10]). With 7 settings x several comparisons, these isolated wins should not be over-read. No re-tuning was done.

## 7. What this does and does not show

**Shows (in this simulator, with these illustrative parameters):**
* Planned repositioning with the min-cost-flow coordinator beats the return-home baseline A0 in most settings (A1 vs A0: significant win in 4/7 scenarios, tie in 3; never a loss).
* **But most of that gain is simply "do not send idle vehicles home".** `A0_none` (no repositioning at all) is a strong, simple baseline: A1 ties it in 6/7 scenarios and loses in 1 (LARGER_SPIKE); the Poisson-belief NominalPlanner ties A1 in 6/7 and beats it in 1 (COLLAPSE).
* ACI keeps interval coverage at the target (0.80-0.82 across all scenarios, including misspecified demand). Calibration works as a calibration tool.
* Detection works (2-7 step delay on spikes, ~0.4 false alarms per 100 steps) but, like calibration, does not translate into fewer unmet requests.
* The Oracle shows large headroom (21-50% vs A0) and ~90% of it is foresight of the shock.

**Does not show:** that quantile forecasting, ACI, reliability monitoring, zone-agent bidding or change detection improve outcomes over a simple Poisson planner or a no-return baseline; that A1 helps under misspecified demand (tested post-hoc: no); that results transfer to other cities (one simulator, illustrative travel times and rates, simulated demand, no real data).
Also not tested: BOCPD (a CUSUM was used), fairness constraints, time-varying travel times, multiple resource types.

## 8. Abstract-to-result mapping

**Note:** the text of the submitted abstract was not available to me (only the task descriptions and README). The rows below are the claims implied by those documents; please paste the abstract so the wording can be matched exactly.

| Claim (as implied) | Verdict | Evidence |
|---|---|---|
| A multi-agent system of zone agents with min-cost-flow coordination can allocate a shared fleet | **Supported** (implemented and run; 0 solver fallbacks in all 3,630 planner episodes recorded with the backend) | `results/day2_summary.md`, `agents/zone_agent.py`, `optimization/coordinator.py` |
| Quantile forecasting with ACI gives calibrated uncertainty | **Supported** | coverage 0.80-0.82 vs target 0.80 in all 7 scenarios + 3 exploratory (`day2_summary.md` s3, `day3_exploratory_table.csv`); ACI unit tests; `fig_long_horizon.png` |
| Uncertainty-aware A1 reduces unmet demand vs the baseline (A0) | **Partly supported** | significant in 4/7 scenarios (TUNING, COLLAPSE (borderline: CI lower bound 0.03 here, 0.00 in the Day-2 bootstrap), GRADUAL_DRIFT, SHOCK_PLUS_DRIFT), ties in 3; the Day-2 criterion incl. faster recovery passed in 2/7 (`day2_success.csv`). The gain is mostly attributable to not returning home |
| A1 outperforms a good simple baseline / a nominal-forecast planner | **Not supported** | vs A0_none: 6 ties + 1 loss; vs NominalPlanner: 6 ties + 1 loss (`day3_7scen_table.csv`) |
| Uncertainty/calibration matters when demand is misspecified or volatile | **Not supported** (post-hoc, exploratory) | OVERDISPERSED / BURSTY / NOISY_RATE: ties with NominalPlanner and A0_none (`day3_exploratory_table.csv`) |
| Reliability monitoring improves robustness | **Not supported / not distinguishable** | A1_noReliability within noise in all scenarios (`day2_summary.md`) |
| Fast adaptation to abrupt shocks (change detection) | **Not supported** | detection works but no unmet/adaptation gain (`day3_cd_metrics.csv`); perfect-detection diagnostic: 19.90 vs 20.47 vs Oracle 14.97 |
| Multi-step (rolling-horizon) planning beats myopic planning | **Not supported** | A1 vs A1_horizon1: ties in 6/7, the longer horizon loses 1 (`results/day2_a1_vs_h1.csv`) |
| Results hold across conditions | **Partly supported** | ranking stable across fleet/travel/max_wait (`day3_robust_table.csv`); single demand family, illustrative parameters |
| BOCPD, fairness | **Not tested** | a CUSUM was used; no fairness objective |

## 9. Suggested wording

*Instead of* "A1 outperforms the baseline", say: "In a simulator of 8 zones and 20 ambulances, rolling-horizon min-cost-flow repositioning reduced unmet requests versus a return-to-home policy by about 1.5-4.2 requests per 200 steps (statistically significant in 4 of 7 shock scenarios); a no-repositioning baseline and a simple Poisson-forecast planner achieved statistically indistinguishable results."

*Instead of* "uncertainty-aware allocation adapts to changing demand", say: "ACI-calibrated quantile forecasts kept 80% interval coverage within 0.80-0.82 under shocks, drift and misspecified demand, but better calibration did not translate into fewer unmet requests; about 90% of the achievable improvement required foresight of the shock, which no online method has."

Pitch: lead with the honest finding - a clean, reproducible testbed that separates *how much headroom exists* (Oracle), *how much is easy* (do not recall vehicles home) and *what sophistication adds* (here: calibration, but not outcomes) - and present the diagnostics (perfect-detection bound, misspecification test, backend cross-check) as the contribution.

## 10. Known limitations

One simulator with illustrative travel times and rates (nothing calibrated to a real city); fleet size varied only in the robustness check (14/20/26); purely simulated demand, no real data; one-service-opportunity bid approximation;
linear (NumPy) quantile model because scikit-learn cannot be loaded on this machine (a gradient-boosted model might behave differently); Poisson shock scenarios favour the Poisson belief; the exploratory scenarios and their parameters were chosen after seeing Day-2 results;
robustness tables use 7 settings x several comparisons without multiplicity correction; CIs are percentile bootstrap over 30 paired seeds (borderline verdicts such as COLLAPSE depend on the bootstrap seed); OR-Tools/networkx tie-breaking changes exact trajectories; the CUSUM thresholds were tuned on a single scenario.
