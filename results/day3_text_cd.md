
**Detector** (`forecasting/change_detection.py`): one-sided Poisson CUSUM per zone (surge ratio 3, threshold h=8, slow EWMA baseline, 20-step warm-up). On alarm the zone's belief is replaced for 20 steps by a fast Poisson rate
(mean since the estimated onset, last 5 steps); every detection is logged. Collapse detection is implemented but disabled (too slow/noisy at these sparse rates; a ratio-2 / h=4 detector produced ~19 false alarms per 200 steps in synthetic checks).
Settings were chosen on tuning seeds (`results/a1_frozen_config_v3.json`, tuning log inside).

* **Detection delay (spike shocks, steps after true start): 1.6-7.4 mean across scenarios, 100% of spikes detected** (TUNING 2.2, LARGER_SPIKE 1.6, LONG 2.9, MULTI_ZONE 6.8, SHOCK_PLUS 5.8, COLLAPSE's relocation spike 7.4). Slower where the post-shock rate is low
  (a x4 spike on a 0.24/step zone is only ~1 request/step). Ramps are detected ~40 steps after their start (as expected for slow drifts; 68% in GRADUAL_DRIFT). Collapses: 0% (detector disabled).
* **False alarms:** 0.17-0.40 per 100 steps (all 8 zones pooled) in shock scenarios; **0.40 per 100 steps (0.8 per 200-step run) on no-shock demand, 20 of 30 runs have at least one** (`results/day3_noshock_metrics.csv`).
* **Effect on unmet / adaptation:** none distinguishable from zero, and one small harm. A1_cd vs A1: unmet changes between -0.4 and +0.2 (all ties); first-shock adaptation time 23.07 -> 23.27 (TUNING), 43.1 -> 41.8 (LARGER_SPIKE), others within 0.3.
  Nominal_cd vs NominalPlanner: TUNING **worse** by 1.2 (17.27 -> 18.47; CI [0.47, 2.00] in Nominal's favour), all other scenarios ties. Lowering the move penalty during an alert made things worse (tuning log in the v3 file).
* **Why - diagnostic on tuning seeds** (`python diag_current_rate.py`, `results/diag_current_rate_tuningseeds.csv`): a diagnostic oracle that knows the TRUE CURRENT rate (zero detection delay, no foresight) reaches **19.90** unmet vs A0_none 20.47, A1 20.37 and the full-foresight Oracle **14.97**.
  Perfect instantaneous detection closes ~10% of the A0_none -> Oracle gap; **~90% of the Oracle's advantage is anticipating the shock before it starts**, which no detector or forecaster trained on past demand can do (travel of 3-6 steps vs max_wait 4 makes any reaction after onset structurally late).
  The Day-2 interpretation "the remaining headroom is detection and reaction speed" is therefore **not supported** in this simulator.
