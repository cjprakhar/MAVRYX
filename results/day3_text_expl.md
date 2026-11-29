
**EXPLORATORY - added after seeing the Day-2 results.** Motivation: under exact Poisson demand a Poisson belief is correctly specified, so calibration cannot be expected to help; the hypothesis tested here is that A1's calibrated quantile model + ACI helps when the demand model is wrong.
Same shock pattern as TUNING; only the count distribution changes (mean preserved; `environment/demand_generator.py`, `evaluation/scenarios.py::exploratory_scenarios`):
OVERDISPERSED = negative binomial via Gamma-mixed Poisson (k=1.5, variance = mean + mean^2/1.5); BURSTY = 2-state Markov-modulated Poisson per zone (burst x3 for 20% of the time, mean burst length 5, calm x0.5);
NOISY_RATE = lognormal rate noise (sigma 0.6) per 10-step block and zone. Parameters are illustrative, chosen once, not tuned. Frozen A1 (v1) and detector (v3) reused unchanged; no retuning.

Conclusion: **the hypothesis was not supported** - A1, A1_noACI and A1_cd tie NominalPlanner and A0_none in all three families (A1 beats A0 only in OVERDISPERSED).
ACI does what it is designed to do on calibration (the Poisson-base ablation `A1_noQuantiles` goes from 0.74-0.76 nominal coverage to 0.80 with ACI; the quantile model itself is already ~0.81 because it is trained on observed data), but better coverage did not reduce unmet demand.
BURSTY has the most headroom (Oracle 55.5 vs A0 73.0) and the least capture (A1 gap closed 0.08).
