# MAVRYX: research submission verification

Date of checks: 6 December 2026. Inspection only. This file is the only thing the task created. Nothing was committed or pushed. A Day 4 evaluation run, started under an earlier task, was still writing to `results/day4_eval/` during these checks.

Paths starting `Downloads/` mean `C:/Users/ASUS/Downloads/`. Hashes are the first 12 characters of SHA-256.

## Summary

| Item | Status |
|---|---|
| Git state and tags | Verified |
| Test count of a submission tag | **Not verifiable: no submission tag exists** |
| Test count at `integration-v1` | Verified: 233 passed, 0 failed, 0 skipped |
| Earliest and latest abstract | Verified among the files available; a still earlier draft is referred to but was not found |
| Suhaib's role | **Not established** |
| Hackathon for the MAVRYX research (Theme 4, Problem 7) | **Organiser not identified** |
| CODERED'26 rules (a separate proposal found in Downloads) | Official pages and documents read |

## 1. Git and test count

### Verified

| Fact | Value |
|---|---|
| Current branch | `master` |
| HEAD | `0e54504fd376b7913af399376a8d2c706c5e93dd` (6 Dec 06:45:51 +0530) |
| Remote | None configured |
| Tags | One: `integration-v1` (annotated) |
| `integration-v1` tag object | `333d3c6d0ef0a2725efc4607d3c5dc99921168ca` |
| Commit it points to | `35ba56b411f03843904eb52448d75fd59ae0c5c5` (6 Dec 06:40:33 +0530) |
| Tag message | "Merge of day4b-review-replay into master (233 tests passed)" |
| Other branches | `day4b-review-replay`, `backup/master-before-day4b-merge`, `backup/day4b-before-merge` |
| Untracked files | `results/architecture_figure_notes.md`, `results/fig_mavryx_architecture.{pdf,png,svg}`, `results/day4_eval/` |

**Tests at `35ba56b`:** 233 passed, 0 failed, 0 skipped. Measured on 6 December from a `git archive` export of that commit, using the `.venv-ortools` environment (Python 3.12.10, OR-Tools 9.15.6755). The count applies to that commit and environment only.

### Limits

- `integration-v1` is an integration checkpoint, created by Claude during the integration work. It is **not** a submission tag. No `submission-v1` or similar exists.
- HEAD is one commit ahead of the tag. The test counts of other states are not substitutes for the tagged one.
- The two final reports and the update report in Downloads state 148 passed and 1 skipped. That describes an earlier state of the code, not `integration-v1`.

## 2. Abstract versions

No abstract, PDF or Word document appears anywhere in Git history, so the history rests on files on disk and their own dates.

| Order | File | Hash | Date evidence | Notes |
|---|---|---|---|---|
| 1 | `Downloads/Theme 4 · Problem 7 — Abstract Review and Revised Abstract.docx` | `2a1841e19e5d` | Byline "Oct 31, 2026"; file time 31 Oct 23:05 | Review notes plus a revised abstract. Placeholders for team name and ID. Looks like a Claude Docs export |
| 2 | `Downloads/MAVRYX_Abstract.pdf` | `0ef6fd79841a` | PDF created 31 Oct 17:44:48 UTC | 2 pages. Team ID blank |
| 3 | `Downloads/MAVRYX_Abstract_Fixed.pdf` | `370cbdae5012` | PDF created 31 Oct 17:58:59 UTC | Team ID filled, team names and roles changed |
| 4 | `../MAVRYX-writing/MAVRYX_Abstract_Revised.pdf` and `.md` | `4a728d9a1dd2` (PDF) | 6 Dec | Latest. Drafted by Claude |

- **Earliest identifiable text:** version 1. It says it reviews an earlier "Uncertainty-Aware abstract", which was **not found**. So `MAVRYX_Abstract_Fixed.pdf` is not the original, and version 1 may not be either.
- **Which version was submitted to organisers:** no evidence found.

### Changes between versions

- **1 to 2:** title and team header added; ID placeholder; the opening "With known demand, allocation is largely a transport problem…" replaced by "The challenge has four parts."; Proposed Approach reorganised into four numbered stages; milestone punctuation; architecture caption rewritten around colours.
- **2 to 3:** Team ID `TM-AD14F050A4F` filled in; team names and roles changed.
- **3 to 4:** rewritten to match the code and measured results. Line by line in `../MAVRYX-writing/abstract_changelog.md`.

### Word counts (section bodies, excluding the architecture section)

| Version | Words | Including architecture section |
|---|---|---|
| 1 | 900 (the document says 899) | 961 |
| 2 | 900 | 968 |
| 3 | 904 | 972 |
| 4 | **950** | 1026 |

Version 1 records a limit of 600–900 words. No official source for that limit was found. If it applies, versions 3 and 4 exceed it.

### Outdated architecture terminology

- **Version 3** still presents BOCPD (as optional), exact dual prices and an organiser-environment adapter.
- **Version 4** corrects these in its text, but **still embeds the old architecture figure** (BOCPD box, "dual prices = unit prices", adapter) with a correcting caption. The corrected figure, `results/fig_mavryx_architecture.pdf`, is not in it.
- **Version 4 still has `[PENDING]` markers**, including "Suhaib — [PENDING: role]". It is not ready to submit.

## 3. Suhaib's role

### Evidence found

- The byline "Oct 31, 2026 · @Syed Suhaib" on version 1 of the abstract. This shows a link to that document, not what Suhaib contributed or in what capacity.
- The brief for the 6 December writing task named Suhaib as a team member and gave no role. This was an instruction in a working session, not a project file. It led to the entries in `MAVRYX-writing` (abstract, report and deck skeletons, changelog, open questions).

### Where Suhaib does not appear

- No tracked file in any revision of the repository, and no commit message.
- Git authors are `cjprakhar` (14 commits) and `mavryx` (10).
- Versions 2 and 3 of the abstract, both final reports (including the team responsibility appendix), the update report and the CODERED proposal.
- No correspondence or acknowledgements section naming Suhaib was found in the files searched.

### Other names

- Versions 2 and 3 and the reports list three members. Version 3 gives: Prakhar Singh (Forecasting, Optimization & Technical Development), Mamata Biradar (Environment, Simulation & Integration), Tanushri M P (Evaluation, Testing & Visualization).
- Version 1 spells two names differently ("Mamta", "Tanushree") and assigns different roles.

**Conclusion:** the evidence is not enough to call Suhaib an author, collaborator, mentor or contributor, or to describe a contribution. Suhaib and the team need to confirm it.

## 4. Hackathon rules

### 4.1 The MAVRYX research event (Theme 4, Problem 7)

The documents give theme "Agents That Compete, Cooperate, and Adapt", problem "Splitting a Shared Resource When Demand Keeps Changing" and Team ID `TM-AD14F050A4F`. **They do not name the organiser or the event.** Two web searches on the theme and problem wording found no match.

So page limits, figure and format rules, AI-tool disclosure, authorship and originality rules, submission format and deadlines are all **unverified** for this event. The folder name "iitb project" is not evidence of the organiser. The 14 December date given in the writing brief has no official source here.

### 4.2 CODERED'26 (applies only to the separate proposal, unless the team says otherwise)

`Downloads/MAVRYX_CODERED26_Round1_Proposal.pptx` (`bb5b147bc520`) is a 6-slide proposal for "Track 3 · Agnes AI · PS1", "Adaptive Disaster Response Intelligence". It describes a different design (Agnes API, FastAPI, React) and states its numbers are development targets, not achieved results.

Official sources:

- Site: <https://www.codered26.xyz/>
- Problem statement: <https://www.codered26.xyz/tracks/track-3/problems/ps-1>
- Rules and Regulations (8-page PDF, read in full): <https://drive.google.com/file/d/13_zR4bGDjwPU8PPCKhnSlRMRSZaqko2p/view>
- Code of Conduct (9-page PDF, read): <https://drive.google.com/file/d/1070UEDM2SBFnZslMTouiNqFGEwVws3Aq/view>
- PPT template (6 slides): <https://docs.google.com/presentation/d/1vkKQvK9kMDYdVxp7_KhpW1tkRy79J-gI>

| Topic | What the sources say |
|---|---|
| Page or slide limit | No stated limit found. The template has 6 slides: outline, idea/approach, technology stack, novelty, flow chart or block diagram, team details |
| Figures and format | Round 1 idea is submitted as a PPT. The template asks for a process flow chart, block diagram or relevant image. No other figure rules found |
| AI-tool disclosure | **No requirement found.** This is not permission; the organiser can add instructions (Rules §1, §10, §12) |
| Originality | Code of Conduct §6: all work must be original; plagiarism or submitting pre-built solutions as original work may lead to disqualification |
| Accuracy of authorship | Code of Conduct §8: submissions must accurately represent the team's work and contributions. Rules §2: falsified or incomplete details may lead to rejection |
| Pre-existing projects | Site FAQ: "No." The PS-1 page says "A new product or a clearly explained enhancement is welcome" and "If enhancing an existing product, identify your new contribution." These pull in different directions |
| Agnes use | PS-1: at least one Agnes model must be used meaningfully in the product; coding assistance alone does not count |
| Team | 3 or 4 members. No additions, removals or substitutions after registration (Rules §2, §3) |
| Deliverables (PS-1) | Accessible GitHub repository with README, reproducible test case with baseline and limitations, short working demo |
| Evaluation | Rules §9: innovation, creativity, originality, implementation. PS-1 says final judging rules remain to be confirmed |
| Dates | Registration and Round 1 PPT closed 4 December; results 5 December; Round 2 online 12–13 December; finale 28–29 December; VentureX 30 December |
| Fee | Round 3 confirmation fee Rs. 1500; earlier rounds free |
| Attendance | Four-member team: at least three on campus. Three-member team: all |

### How the current MAVRYX code compares, if it were used for CODERED

- No tracked file in the repository mentions Agnes. The Agnes requirement is not met.
- The earliest commit is dated 29 November and an abstract is dated 31 October. The research work may count as pre-existing. Only the organiser can decide.
- The repository has no remote, so reviewers cannot access it.

## 5. AI assistance on record

Useful for any disclosure or originality question:

- 14 commits carry a `Co-Authored-By: Claude Sonnet 5.5` line.
- Abstract version 1 looks like a Claude Docs document.
- Claude also produced the revised abstract, the report and deck skeletons, the corrected architecture figure, the Day 4 hypotheses file, some code and tests, and this report.
- No AI-tool disclosure statement was found in the reports. The "Disclosure" column in one report concerns deviations from the proposal, not AI use.

## 6. Unresolved questions

1. Which event and organiser is "Theme 4, Problem 7"? Please supply the invitation, portal link or rules.
2. Which document is being submitted, to which event, and by what date?
3. Is the CODERED proposal a live entry? Was the team shortlisted on 5 December? (Shortlists were not checked.)
4. What is Suhaib's contribution and role? Is Suhaib registered as a team member?
5. Is there an earlier abstract than the 31 October review document?
6. Which abstract, if any, has already been sent to organisers?
7. Is the 600–900 word limit official, and does it include captions or the architecture section?
8. Does the event require AI-tool disclosure?
9. Which commit should be tagged for submission?

## 7. Recommended corrections before submission

None of these has been applied.

1. **Get the official rules** for the Theme 4 event before changing length or format.
2. **Cut abstract version 4 to the limit** (950 words against a recorded 900) if that limit is confirmed.
3. **Replace the old figure** in version 4 with the corrected one, and revise the caption.
4. **Resolve every `[PENDING]` marker** in version 4 and the skeletons.
5. **Settle the author list and roles** with everyone named.
6. **Correct the "~90% anticipation" wording.** `Downloads/MAVRYX_Final_Project_Report (1).docx` says "The other 90% requires anticipating what happens next." `Downloads/MAVRYX_Final_Project_Report.docx` words it more softly but still ties it to anticipation. `results/day4_summary.md` (line 18) records that the gap also includes knowledge of random demand counts, so it is not all anticipation.
7. **Choose one final report.** Two different files exist (`7929d0c032c5` and `2cdef1abaa59`).
8. **Update test counts** to those of the commit actually submitted, with passed, skipped and failed shown separately.
9. **Create a submission tag** after the content is final, and run the tests on that tag.
10. **Add an AI-assistance statement** unless the rules say otherwise.
11. **Do not present the research code as the CODERED product** without Agnes integration and a clear statement of what existed before.
