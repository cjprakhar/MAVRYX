# MAVRYX architecture figure: notes

Files: `fig_mavryx_architecture.png` (600 dpi), `.svg` (editable text), `.pdf` (vector). Drawn 7.2 in wide.
Reflects the code at commit `0e54504`. All inputs are simulated. The figure makes no performance claim.

## How to read it

Solid dark lines run in every step of the base planner, **A1**. Orange dashed lines are what **A1_cd** adds.
Violet dashed lines are what **A2** adds. **A1_cd and A2 are separate variants of A1**: no configuration runs both,
and CUSUM output does not feed A2.

## Components

| Component | What it does | Where in the code |
|---|---|---|
| Observed demand | Arrivals per zone and step; Poisson counts with shocks, generated before the episode and independent of actions | `environment/demand_generator.py` |
| Early-warning signals | Synthetic rain, water level, flood flag, road flag, incident counts; seen only by warning-informed policies | `earlywarn/signals.py` |
| Resource state | Vehicle zone, status and time free; travel-time matrix; pending requests | `environment/policy.py` (`StepObservation`) |
| Demand belief (A1) | Linear quantile regression, ACI, reliability monitor blending a Poisson fallback | `forecasting/`, `agents/zone_agent.py` |
| Poisson CUSUM | Detects a rate change from observed arrivals; for a hold period replaces that zone's forecast with a fast Poisson rate. Surge detection only in the frozen configuration | `forecasting/change_detection.py` |
| Shock-probability estimator | Per-zone logistic regression on warning features: P(spike starts within k steps), k = 1..6 | `earlywarn/estimator.py` |
| Per-zone demand distributions | The distributions the bids are computed from; the point where the two variants act | `earlywarn/belief.py`, `forecasting/change_detection.py` |
| Marginal-value bids | Value of the u-th unit, P(demand + pending > u) | `optimization/bidding.py`, `agents/a1.py` |
| Min-cost-flow coordinator | Time-expanded network, 6-step horizon, one step executed then replanned; OR-Tools or NetworkX | `optimization/coordinator.py` |
| Allocation decisions | Repositioning orders for idle vehicles only | `agents/planner_policy.py` |
| Human review (optional) | Approve, modify, delay or reject each move; absent in the main evaluations | `review/reviewer.py` |
| Simulator | Executes moves; dispatches the nearest free vehicle to requests (not a policy decision) | `environment/simulation.py` |
| Approximate Unit Prices | Per zone, the value of the lowest-value bid arc carrying flow | `optimization/coordinator.py` (`Plan.prices`) |
| Outcomes and metrics | Unmet demand, response time, utilization, units moved, paired bootstrap CIs | `evaluation/metrics.py`, `evaluation/experiments.py` |

## Connections

1. Arrivals → demand belief → distributions → bids → coordinator → decisions (every step).
2. Pending requests → bids (added to demand). Vehicle state and travel times → coordinator.
3. A1_cd: arrivals → CUSUM → distributions (override on alarm). The detector can also scale the move penalty;
   the frozen factor is 1.0, so no arrow is drawn.
4. A2: warning signals → estimator → distributions (mixture), and a lower move penalty while any zone is alerted.
   The estimator does not read demand.
5. Coordinator → unit prices (output only).
6. Decisions → optional review → simulator → outcomes. The next step's observation returns to the planner.

## Corrections relative to the original figure

| Original | Now | Reason |
|---|---|---|
| Dashed "optional · BOCPD" box | "Poisson CUSUM change detection", A1_cd only | BOCPD was never implemented |
| "dual prices = unit prices" | "Approximate Unit Prices", an output | Neither backend exposes exact duals |
| No early warning | Early-warning input and estimator (A2) | Added after the original abstract |
| "or organiser env via adapter" | Removed | No adapter for an organiser environment is in the code |
| "OR-Tools min-cost flow" | OR-Tools or NetworkX | Both backends exist; recorded Day 4/4B outputs use NetworkX |

## Where this differs from the requested layout

* **Unit prices are not an input.** The coordinator computes them after solving. They are logged and can be shown on
  recommendation cards; nothing reads them to plan. Drawing them as an input would be wrong.
* **CUSUM and early warning are parallel variants, not a chain.**
* "Resource constraints" appear inside the coordinator (fleet limits, travel delays, no recall).

## Assumptions and limits

* Comparators are not drawn. `Nominal_cd` and `Nominal_warn` apply the same two add-ons to a nominal Poisson belief;
  A0, GreedyDemand, RiskHeuristic and the clairvoyant Oracle do not follow this pipeline.
* With A2, review cards currently list moves only (no A2 review adapter), so they show no unit prices for A2.
* A2 is implemented and parameter-tuned, but its evaluation on seeds 0-29 has **not been completed**.
  The figure shows structure, not effectiveness.
