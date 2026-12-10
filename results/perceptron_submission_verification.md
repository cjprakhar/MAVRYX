# MAVRYX: submission verification for IIT Bombay Techfest Perceptron Hackathon 2026

Checked on 6 December 2026. This report replaces the event findings in `results/submission_verification.md`, which is kept as a record: it did not identify the event, and it examined rules from an unrelated competition. None of that competition's findings are used here.

Event: **Perceptron Hackathon 2026**, presented by the IITB-Optiver AI Innovation Lab at Techfest, IIT Bombay. Theme 4, Problem 7. Team MAVRYX, Team ID `TM-AD14F050A4F`.

## Read this first

1. **Round 1 is over.** The abstract deadline was 31 October. A revised abstract has no submission slot, and the rules warn that multiple submissions may lead to disqualification. **Do not upload `MAVRYX_Abstract_Revised` without written permission from the organisers.**
2. **MAVRYX appears in the published Round 1 results:** rank 5 in Theme 4, score 4.8 out of 5, same Team ID. Confirm finalist status from the organisers' message to the team leader.
3. **The next stage is the in-person final, 15–18 December**, which needs working code.
4. **Teams have at most 3 members.** The revised abstract and the report and deck skeletons name four people. This must be corrected or cleared with the organisers.

## Sources

| Ref | Source | Notes |
|---|---|---|
| S1 | Problem statement and rules PDF: <https://techfest.org/media/compiProbStatement/Perceptron_Hackathon_by_optive_PS.pdf> | Official. 11 pages, SHA-256 starts `4bf6082cfb2a` |
| S2 | Competition page: <https://techfest.org/competitions/perceptron-hackathon> | Official. The page loads its text and results from <https://techfest.org/api/compis/perceptron-hackathon/> |
| S3 | Listing: <https://unstop.com/hackathons/perceptron-hackathon-2026-iit-bombay-1761822> | Posted under IIT Bombay on a third-party platform |

## Part 1. Verified Perceptron information

### Round 1 abstract

| Requirement | Detail | Source |
|---|---|---|
| Length | 600–900 words, roughly 1–1.5 pages (S1 calls it "suggested") | S1 p.7, S2, S3 |
| Diagram | Optional, 1 page | S1, S2, S3 |
| Content | Problem and theme; understanding of the challenge; proposed approach naming techniques, tools and data; Minimum Viable; stretch ambitions; novelty; evaluation plan; feasibility, risks and team fit | S1 p.8 |
| Not required | Code, results or a prototype | S1, S2 |
| Submission | Online through the Techfest website, by the Team Leader only; one submission | S1 p.10, S2 |

### Round 1 evaluation criteria (S1 p.9, S2)

| Criterion | Weight |
|---|---|
| Technical soundness and feasibility | 25% |
| Problem understanding and relevance | 20% |
| Innovation and novelty | 20% |
| Impact and rigor of the evaluation plan | 15% |
| Clarity and structure of the abstract | 10% |
| Team fit and readiness | 10% |

Each is scored from 1 to 5.

### Later stages

| Stage | Requirement | Source |
|---|---|---|
| Midway Check, 1 December | 1-page progress report from shortlisted teams, confirming they have not stalled or pivoted from their plan. Not scored. Submitted on the Techfest website by the Team Leader | S1 p.7 and p.10, S2 |
| Finals | In person at IIT Bombay. Bring working code or a prototype showing the Minimum Viable scope and any stretch goals attempted; present and demo it | S1 p.7, S2 |
| Judging | Joint panel from Optiver and IIT Bombay; scores normalised across teams; top 3 overall win | S1, S2 |

### Team, originality and communication

| Rule | Source |
|---|---|
| Maximum 3 members per team (S3 gives a minimum of 1) | S1 p.6, S2, S3 |
| Open to students with a valid institution ID; cross-institution teams encouraged | S1, S2 |
| "Solutions must be original and not protected by patents, copyrights, or publications" | S1 rule 4, S2 rule 4 |
| Techfest may verify participant details | S1 rule 2 |
| Queries go through the Doubt section of the competition portal, not by email | S1 rule 6, S2 |

### Dates (S1 p.10, S2, S3)

| Event | Date in 2026 |
|---|---|
| Registration closes | 15 October |
| Round 1 submission | 31 October |
| Shortlist | 10 November |
| Midway Check | 1 December |
| Finals | 15–18 December |

### Problem 7, as published (S1 pp.4–5)

- **Context:** fleets, compute clusters or robot swarms divide limited resources while demand shifts unpredictably.
- **Challenge:** a multi-agent system that reallocates resources as demand shifts, using some form of look-ahead.
- **Starter resources:** an open multi-agent simulation environment (for example a grid-world dispatch simulator or PettingZoo-based environment) provided or pointed to by organisers.
- **Minimum Viable:** a rule-based baseline allocator; one agent (RL or planning-based) that outperforms it when demand suddenly shifts.
- **Stretch goals:** an abrupt shock and a gradual drift in one run; evaluation over long horizons.

### Published Round 1 result (S2 results data)

MAVRYX, Team ID `TM-AD14F050A4F`, submission 939, Theme 4, rank 5, score 4.8. The team leader is listed as Prakhar. The list has five ranked teams in each of six themes (30), plus further unranked entries whose status is not explained.

## Part 2. Not verified or not found

"Not found" means not found in S1, S2 or S3. It is not permission.

| Topic | Status |
|---|---|
| AI-assistance or AI-tool disclosure | **Not found** |
| Final presentation: slides, duration, format, template | **Not found** |
| Final report or code submission, repository access, upload deadline | **Not found** |
| Round 2 scoring criteria and weights | **Not found** (the table above is for Round 1) |
| Authorship, acknowledgement or non-member contribution rules | **Not found** beyond team size and originality |
| Whether organisers provided or named a simulation environment | **Not found** |
| Exact file uploaded for Round 1 | Not visible. `MAVRYX_Abstract_Fixed.pdf` is used here as the original proposal on the team's statement |
| Whether the Midway report was submitted | Not visible. A 1-page update report dated 1 December exists in Downloads |
| Names registered on the team | Needs the team's portal login |

### Inconsistencies between sources

- S3's registration window ends **10 October**; the timeline text on S1, S2 and S3 says **15 October**.
- S2's results data records a Round 1 deadline of `2026-10-31T21:50:56Z` (03:20 IST on 1 November); the published text says 31 October.
- S2 says 25–30 finalists; S1 also refers to normalising across "all 30 teams".

## Part 3. Questions needing official confirmation

Ask through the portal's Doubt section unless the team already has a written answer.

1. Is MAVRYX confirmed as a finalist, and who must attend?
2. How many members are registered? Can anyone else be named as a contributor, and how?
3. Is AI assistance in code or writing allowed, and must it be disclosed?
4. How long is the final presentation and demo, and is there a slide template or limit?
5. Must slides, code or a report be uploaded before the finals? By when?
6. What are the Round 2 judging criteria?
7. May the demo run from recorded outputs, and what hardware and network are available?
8. Was an organiser environment intended for Problem 7?

## Part 4. Proposal compared with the implementation

Proposal: `C:/Users/ASUS/Downloads/MAVRYX_Abstract_Fixed.pdf`. Status words: **Implemented**, **Modified** (built differently), **Replaced**, **Partly**, **Not built**.

### Core system

| Proposed | Status | What exists |
|---|---|---|
| PettingZoo parallel grid-world, 8 zones, finite fleet, travel-time matrix | Modified | A custom simulator with a separate PettingZoo wrapper (`environment/`). Evaluations run on the simulator |
| Count demand with spikes, collapses, ramps | Implemented | `environment/demand_generator.py` |
| Thin adapter for an organiser environment | Not built | |
| Quantile forecasting: one pooled model, sliding-window retraining | Implemented, modified | **Linear** quantile regression in NumPy (not gradient boosting). Lag, moving-average, trend and horizon features; no clock or calendar features. `forecasting/quantile_forecaster.py` |
| Poisson fallback at cold start | Implemented | `forecasting/poisson_fallback.py` |
| ACI calibration | Implemented | One state per zone and horizon. `forecasting/calibration.py` |
| Reliability monitoring | Implemented | Blends the forecast toward the Poisson fallback |
| Marginal-value bids, P(D > u) | Implemented | `optimization/bidding.py`. Zone agents bid to one central coordinator and do not communicate with each other |
| Rolling-horizon min-cost flow in OR-Tools | Implemented, extended | Time-expanded network with convex arc costs; OR-Tools and NetworkX backends. `optimization/coordinator.py` |
| Dual prices as per-zone unit prices | **Modified** | Prices are approximate and are **not dual variables** |
| Repositioning cost, no recall of units in transit | Implemented | |
| Greedy fallback for solver trouble | Implemented | No fallbacks occurred in the Day 2 runs |

### Comparators, metrics and protocol

| Proposed | Status | What exists |
|---|---|---|
| A0 historical-share baseline with nearest-unit dispatch | Implemented | Plus `A0_none` (no repositioning), added later. Dispatch is shared by all policies |
| Greedy nearest-demand dispatch | Modified | `GreedyDemand` repositions toward recent demand |
| Nominal forecast plus planner; A1 without ACI; horizon-1; clairvoyant | Implemented | |
| BOCPD-enhanced A1 | **Not built** | See CUSUM below |
| Unmet demand, response time, units moved, adaptation time, gap closed | Implemented | `evaluation/metrics.py` |
| Worst-zone share, interval coverage, solve time | Implemented | |
| BOCPD detection metrics | Replaced | CUSUM delay and false-alarm statistics |
| At least 30 paired seeds, bootstrap intervals, held-out shock families | Implemented | Tuning seeds 1000–1029, evaluation seeds 0–29 |
| Stress tests over location, onset, magnitude, ramp, duration, with worst cases | Partly | Scenario families differ in these, and fleet, travel time and wait limit were varied. No systematic sweep or worst-case report was found |
| Side-by-side replay of A0 and A1 with live metrics | Partly | Static side-by-side frames show A0, NominalPlanner, A1_cd and Oracle, not plain A1. `replay.run` accepts a `--policies` option, but its default set has neither A0 nor A1. No A0-versus-A1 replay was found |
| NYC TLC replay | Not built | |

### Stretch and optional items

| Proposed | Status | Note |
|---|---|---|
| (i) Abrupt shock plus gradual drift in one run | Implemented | TUNING and SHOCK_PLUS_DRIFT |
| (ii) Long-horizon repeated shifts | Implemented | LONG_HORIZON_REPEATED, 600 steps |
| (iii) BOCPD with a Gamma-Poisson model | **Not implemented** | |
| (iv) Max-min fairness constraint | Not built | |

### Added or substituted since the proposal

| Item | Relation to proposal | Evidence status |
|---|---|---|
| **CUSUM** per-zone Poisson change detector | Takes the change-detection role proposed for BOCPD. It is **not** BOCPD | Detects spikes; no measured gain in unmet demand |
| Synthetic early-warning signals | New | Synthetic only |
| **A2**: logistic shock-probability estimator and warning-mixture belief | New; separate from CUSUM | The Day 4 evaluation is **still running**. No performance claim yet |
| `Nominal_warn`, `RiskHeuristic` comparators | New | As above |
| Recommendation cards, approve/override/reject, replay | New | Scripted reviewers only; no human study. A2 has no review adapter |
| Exploratory non-Poisson demand | New, added after seeing results | Exploratory |

### Measured results the final presentation must respect

From `results/day2_summary.md` and `results/day3_summary.md` (30 paired seeds):

- **Pre-set criterion** (fewer unmet than A0 and faster recovery): passed in **2 of 7** scenarios.
- **A1 against A0:** significantly better in 4, tied in 3.
- **A1 against `A0_none`:** no wins, 6 ties, 1 loss. Most of the gain over A0 comes from not sending idle units home.
- **A1 against the nominal planner:** no wins, 6 ties, 1 loss.
- **ACI:** coverage 0.80–0.82 against a 0.80 target, with no reduction in unmet demand.
- **Look-ahead:** horizon 1 is not worse than the rolling horizon.

**Against the official Minimum Viable:**

- **Baseline allocator:** met.
- **Agent that beats it under a sudden shift:** met against A0 on TUNING (2.90 fewer unmet, 95% interval 1.60 to 4.27) and SHOCK_PLUS_DRIFT (4.10, 2.40 to 5.80). **Not shown** on LARGER_SPIKE or MULTI_ZONE_SIMULTANEOUS, which are also sudden shifts. Judges should be told this.

**"~90% of the gap is anticipation" is overstated.** `results/day4_summary.md` records that the clairvoyant benchmark also knows random demand counts.

## Part 5. Recommended actions before the finals

None has been applied.

1. Settle the team of three and any other person's standing, in writing.
2. Send the questions in Part 3.
3. Treat the original abstract as the submitted record. Present changes openly as deviations: no BOCPD, linear quantile model, approximate prices, no adapter, no fairness constraint, no TLC data.
4. The 1 December update report lists next steps (move-penalty retuning, a travel-time map). Later work went to early warning (A2). Explain that change.
5. Build and rehearse a demo showing A0 and A1 side by side on a sudden shift.
6. Test the demo on the machine to be used. OR-Tools has been blocked intermittently on the development machine.
7. Add Day 4 results only after the run completes and is checked.
8. Update `README.md`, which still describes Day 4 as not run, after that check.
