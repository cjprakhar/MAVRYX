"""Assembles results/day3_summary.md from the Day-3 CSVs (+ hand-written text in results/day3_text_*.md)."""
import pandas as pd
from evaluation.day3_report import verdicts

R = "results/"
def md(df, nd=2):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join((f"{v:.{nd}f}" if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(out)

def main_table(t, pols):
    t = t[t.policy.isin(pols)]
    cols = ["scenario", "policy", "unmet", "repo_trips", "vs_A0", "vs_A0_lo", "vs_A0_hi", "vs_A0_none", "vs_A0_none_lo",
            "vs_A0_none_hi", "vs_NominalPlanner", "vs_NominalPlanner_lo", "vs_NominalPlanner_hi", "gap_closed", "adapt_first_censored"]
    t = t[[c for c in cols if c in t.columns]].copy()
    t.columns = [c.replace("vs_", "vs ").replace("_lo", " lo").replace("_hi", " hi") for c in t.columns]
    return md(t)

t7 = pd.read_csv(R + "day3_7scen_table.csv"); te = pd.read_csv(R + "day3_exploratory_table.csv")
tr = pd.read_csv(R + "day3_robust_table.csv")
parts = [open(R + "day3_text_head.md", encoding="utf-8").read()]
parts += ["\n## 3. Original 7 scenarios, seeds 0-29 (OR-Tools 9.15, frozen v1 A1, frozen v3 change detector)\n",
          "`vs X` = paired mean of (X - policy) unmet: **positive = the policy has fewer unmet requests than X**; lo/hi = 95% paired bootstrap CI. "
          "A0 / A0_none / NominalPlanner / A1 / Oracle are the stored Day-2 policies (re-run, identical); A1_cd / Nominal_cd are NEW.\n",
          main_table(t7, ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Nominal_cd", "Oracle"]),
          "\n### Win / tie / loss (CI excludes 0), original 7 scenarios\n"]
for pol, ref in (("A1", "A0"), ("A1", "A0_none"), ("A1", "NominalPlanner"), ("A1_cd", "A1"), ("A1_cd", "A0_none"), ("Nominal_cd", "NominalPlanner")):
    if f"vs_{ref}" not in t7.columns:
        continue
    parts += [f"\n**{pol} vs {ref}**\n", md(verdicts(t7, pol, ref))] if ref != "A1" else []
det = pd.read_csv(R + "day3_detection.csv")
det = det[det.policy == "A1_cd"][["scenario", "false_alarms_per_100_steps_all_zones", "detections_per_episode", "SPIKE_detected_frac", "SPIKE_delay_mean", "SPIKE_delay_median", "RAMP_detected_frac", "RAMP_delay_mean"]]
parts += ["\n## 4. Change-detection statistics (seeds 0-29; detector is identical in A1_cd and Nominal_cd)\n", md(det),
          open(R + "day3_text_cd.md", encoding="utf-8").read(),
          "\n## 5. EXPLORATORY (post-hoc) misspecified-demand family, seeds 0-29\n", open(R + "day3_text_expl.md", encoding="utf-8").read(),
          "\n**Headroom (A0 vs Oracle) - checked before evaluating, no scenario edits were needed:**\n", md(pd.read_csv(R + "headroom_exploratory.csv")),
          "\n**EXPLORATORY results:**\n", main_table(te, ["A0", "A0_none", "NominalPlanner", "A1", "A1_noACI", "A1_noQuantiles", "A1_cd", "Nominal_cd", "Oracle"])]
for pol, ref in (("A1", "NominalPlanner"), ("A1", "A0_none"), ("A1_cd", "NominalPlanner")):
    parts += [f"\n**EXPLORATORY: {pol} vs {ref}**\n", md(verdicts(te, pol, ref))]
rob = tr.pivot_table(index="scenario", columns="policy", values="unmet")[["A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Oracle"]].reset_index()
parts += ["\n## 6. Robustness (TUNING scenario, seeds 0-29, no re-tuning; one factor at a time)\n", md(rob),
          "\nPaired differences vs A0_none (positive = policy better):\n",
          md(tr[tr.policy.isin(["NominalPlanner", "A1", "A1_cd"])][["scenario", "policy", "vs_A0_none", "vs_A0_none_lo", "vs_A0_none_hi"]]),
          open(R + "day3_text_tail.md", encoding="utf-8").read()]
open(R + "day3_summary.md", "w", encoding="utf-8").write("\n".join(parts))
