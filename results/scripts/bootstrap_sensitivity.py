"""Bootstrap sensitivity of the Day 2-3 paired comparisons (Step 7, 8 Dec 2026).

Reads stored per-seed data only and writes two NEW files:
  results/bootstrap_sensitivity.csv   one row per (bootstrap seed, scenario, comparison)
  results/bootstrap_sensitivity.md    the summary

Run from the project root:  python results/scripts/bootstrap_sensitivity.py

1. Reproduction check: the stored tables are recomputed with the project's own code
   (evaluation.day2_report.summarise / success_table / head_to_head and evaluation.day3_report.paired_table)
   on the stored per-seed files, and compared with day2_success.csv, day2_a1_vs_*.csv and day3_7scen_table.csv.
   Those reports share ONE random generator across all cells (Day 2: seed 2026, also used for gap-closed
   draws; Day 3: seed 99), so each cell's interval depends on how many draws came before it.
2. Sensitivity: evaluation.metrics.paired_bootstrap_ci on the same per-seed differences, 20,000 resamples,
   a FRESH generator per cell for each of 10 bootstrap seeds (order-independent).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from evaluation.day2_report import head_to_head, success_table, summarise  # noqa: E402
from evaluation.day3_report import paired_table  # noqa: E402
from evaluation.metrics import paired_bootstrap_ci  # noqa: E402
from evaluation.scenarios import all_scenarios  # noqa: E402

R = ROOT / "results"
N_BOOT = 20_000
BOOT_SEEDS = list(range(10))                     # 0..9
REFS = ("A0", "A0_none", "NominalPlanner")
POLS = ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Nominal_cd", "Oracle"]
SCN_ORDER = ["TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "COLLAPSE", "GRADUAL_DRIFT",
             "SHOCK_PLUS_DRIFT", "LONG_HORIZON_REPEATED"]


def reproduce() -> list[str]:
    out = []
    d2 = pd.read_csv(R / "day2_metrics.csv")
    succ = success_table(summarise(d2)).set_index("scenario")
    st = pd.read_csv(R / "day2_success.csv").set_index("scenario")
    for c in ("diff_A0_minus_A1", "ci_lo", "ci_hi", "adapt_A0_minus_A1"):
        ok = np.allclose(succ.loc[st.index, c].astype(float), st[c].astype(float), atol=1e-9)
        out.append(f"day2_success.csv `{c}`: {'reproduced exactly' if ok else 'DIFFERS'}")
    ok = (succ.loc[st.index, "PASS"].astype(bool) == st["PASS"].astype(bool)).all()
    out.append(f"day2_success.csv `PASS`: {'reproduced exactly' if ok else 'DIFFERS'}")
    for ref, fn in (("A0_none", "day2_a1_vs_a0none.csv"), ("NominalPlanner", "day2_a1_vs_nominal.csv")):
        h, s = head_to_head(d2, "A1", ref), pd.read_csv(R / fn)
        ok = np.allclose(h.iloc[:, 1:].values.astype(float), s.iloc[:, 1:].values.astype(float), atol=1e-9)
        out.append(f"{fn}: {'reproduced exactly' if ok else 'DIFFERS'}")
    d3 = pd.read_csv(R / "day3_combined_7scen.csv")
    t = paired_table(d3, all_scenarios(), POLS)
    s = pd.read_csv(R / "day3_7scen_table.csv")
    cols = [c for c in s.columns if c.startswith("vs_")]
    ok = np.allclose(t[cols].values.astype(float), s[cols].values.astype(float), atol=1e-9, equal_nan=True)
    out.append(f"day3_7scen_table.csv (all vs_* columns): {'reproduced exactly' if ok else 'DIFFERS'}")
    # the four policies compared here have identical per-seed unmet in both files
    k = ["scenario", "policy", "seed"]
    m = d2[k + ["unmet_including_pending"]].merge(d3[k + ["unmet_including_pending"]], on=k)
    m = m[m.policy.isin(["A0", "A0_none", "NominalPlanner", "A1"])]
    same = int((m.unmet_including_pending_x == m.unmet_including_pending_y).sum())
    out.append(f"per-seed unmet of A0, A0_none, NominalPlanner, A1: day2_metrics.csv vs day3_combined_7scen.csv "
               f"identical in {same} of {len(m)} runs")
    return out


def sensitivity() -> pd.DataFrame:
    d3 = pd.read_csv(R / "day3_combined_7scen.csv")
    rows = []
    for scn in SCN_ORDER:
        piv = d3[d3.scenario == scn].pivot(index="seed", columns="policy", values="unmet_including_pending")
        for ref in REFS:
            d = (piv[ref] - piv["A1"]).values
            for bs in BOOT_SEEDS:
                m, lo, hi = paired_bootstrap_ci(d, N_BOOT, 0.05, np.random.default_rng(bs))
                rows.append({"boot_seed": bs, "scenario": scn, "reference": ref, "n_seeds": len(d),
                             "diff_ref_minus_A1": m, "lo": lo, "hi": hi,
                             "verdict": "WIN" if lo > 0 else ("LOSS" if hi < 0 else "tie")})
    return pd.DataFrame(rows)


def one_sided(d3: pd.DataFrame, scn: str, ref: str) -> float:
    """Share of 200,000 bootstrap means <= 0 (seed 12345): how close the interval is to touching 0."""
    piv = d3[d3.scenario == scn].pivot(index="seed", columns="policy", values="unmet_including_pending")
    d = (piv[ref] - piv["A1"]).values
    idx = np.random.default_rng(12345).integers(0, len(d), size=(200_000, len(d)))
    mb = d[idx].mean(axis=1)
    return float((mb <= 0).mean()) if d.mean() > 0 else float((mb >= 0).mean())


def main() -> None:
    rep = reproduce()
    df = sensitivity()
    df.to_csv(R / "bootstrap_sensitivity.csv", index=False)
    d3 = pd.read_csv(R / "day3_combined_7scen.csv")
    stored3 = pd.read_csv(R / "day3_7scen_table.csv").query("policy == 'A1'").set_index("scenario")
    stored2 = pd.read_csv(R / "day2_success.csv").set_index("scenario")
    L = []
    w = L.append
    w("# Bootstrap sensitivity of the A1 comparisons (Days 2-3 data)\n")
    w("Generated by `results/scripts/bootstrap_sensitivity.py` (Step 7, 8 Dec 2026) from stored per-seed data only. "
      "Machine-readable: `results/bootstrap_sensitivity.csv`.\n")
    w(f"Data: `results/day3_combined_7scen.csv`, unmet requests including pending at the end, OR-Tools 9.15.6755, "
      f"evaluation seeds 0-29 (30 paired seeds per cell). Interval: `evaluation.metrics.paired_bootstrap_ci`, "
      f"95% percentile, **{N_BOOT:,} resamples**, a fresh `numpy.random.default_rng(seed)` for every cell, "
      f"bootstrap seeds {BOOT_SEEDS[0]}-{BOOT_SEEDS[-1]}. Difference = reference - A1 (positive = A1 had fewer unmet). "
      "WIN = lower bound > 0, LOSS = upper bound < 0, otherwise tie (a bound exactly 0 is a tie, as in "
      "`evaluation/day2_report.py`).\n")
    w("## 1. Reproduction of the stored tables (project code, stored data)\n")
    for x in rep:
        w(f"- {x}")
    w("\nWhy the stored tables disagree on COLLAPSE: `day2_report.summarise` draws from one generator (seed 2026) "
      "for all cells, interleaved with gap-closed draws; `day3_report.paired_table` draws from another (seed 99) for "
      "all cells in table order; both use 5,000 resamples. The two COLLAPSE A1-vs-A0 intervals are therefore two "
      "different random draws of the same quantity, not two different analyses.\n")
    w("## 2. Ranges over 10 bootstrap seeds\n")
    w("| scenario | reference | mean diff | lower bound: min .. max | upper bound: min .. max | WIN / tie / LOSS seeds | "
      "stored Day 3 (5k, rng 99) | stored Day 2 (5k, rng 2026) | share of bootstrap means on the other side of 0 |")
    w("|---|---|---|---|---|---|---|---|---|")
    cls = {}
    for scn in SCN_ORDER:
        for ref in REFS:
            g = df[(df.scenario == scn) & (df.reference == ref)]
            vc = g.verdict.value_counts()
            n_ex = int(vc.get("WIN", 0) + vc.get("LOSS", 0))
            cls[(scn, ref)] = "every" if n_ex == len(g) else ("some" if n_ex else "none")
            s3 = f"[{stored3.loc[scn, f'vs_{ref}_lo']:+.2f}, {stored3.loc[scn, f'vs_{ref}_hi']:+.2f}]"
            s2 = (f"[{stored2.loc[scn, 'ci_lo']:+.2f}, {stored2.loc[scn, 'ci_hi']:+.2f}]" if ref == "A0" else "–")
            p = one_sided(d3, scn, ref)
            mark = " **borderline**" if cls[(scn, ref)] == "some" or min(abs(g.lo).min(), abs(g.hi).min()) < 0.05 else ""
            w(f"| {scn} | {ref} | {g.diff_ref_minus_A1.iloc[0]:+.2f} | {g.lo.min():+.3f} .. {g.lo.max():+.3f} | "
              f"{g.hi.min():+.3f} .. {g.hi.max():+.3f} | {vc.get('WIN', 0)} / {vc.get('tie', 0)} / {vc.get('LOSS', 0)}"
              f"{mark} | {s3} | {s2} | {p:.4f} |")
    w("\n'Share of bootstrap means on the other side of 0' = fraction of 200,000 bootstrap means <= 0 when the mean "
      "difference is positive (>= 0 when negative), rng seed 12345. Below 0.025 the 95% interval excludes 0; values "
      "near 0.025 are borderline. **borderline** = the verdict changes between bootstrap seeds, or a bound lies within "
      "0.05 of 0.\n")
    w("## 3. Counts: scenarios whose interval excludes 0\n")
    w("| comparison | under every seed | under some seeds (borderline) | under no seed |")
    w("|---|---|---|---|")
    for ref in REFS:
        ev = [s for s in SCN_ORDER if cls[(s, ref)] == "every"]
        so = [s for s in SCN_ORDER if cls[(s, ref)] == "some"]
        no = [s for s in SCN_ORDER if cls[(s, ref)] == "none"]
        w(f"| A1 vs {ref} | {len(ev)} ({', '.join(ev) or '–'}) | {len(so)} ({', '.join(so) or '–'}) | {len(no)} |")
    w("")
    w("Direction of each 'every seed' cell: " + "; ".join(
        f"{s} vs {r}: {df[(df.scenario == s) & (df.reference == r)].verdict.iloc[0]}"
        for s in SCN_ORDER for r in REFS if cls[(s, r)] == "every") + ".\n")
    co = df[(df.scenario == "COLLAPSE") & (df.reference == "A0")]
    w("**Reading.** With 30 paired seeds of integer unmet counts, every bootstrap mean is a multiple of 1/30 "
      "(0.033), so the bounds move in steps of 0.033: the stored 0.00 (Day 2) and 0.03 (Day 3) are one step apart. "
      f"Under all {len(BOOT_SEEDS)} fixed seeds with {N_BOOT:,} resamples the COLLAPSE A1-vs-A0 lower bound is "
      f"{co.lo.min():+.3f} to {co.lo.max():+.3f}, so the interval excludes 0 each time, but only just: "
      f"{one_sided(d3, 'COLLAPSE', 'A0'):.4f} of the bootstrap means are <= 0, against the 0.025 cut-off. "
      "The Day 2 value (5,000 resamples, shared stream) is the only run found in which the bound touches 0. "
      "Quote: **A1 had fewer unmet requests than A0 with a 95% interval excluding 0 in 4 of 7 scenarios; COLLAPSE "
      "is borderline (lower bound 0.00-0.07 depending on the bootstrap draw)**. The other borderline cells are "
      "LARGER_SPIKE vs A0_none (LOSS under every seed; upper bound -0.03 to -0.07) and SHOCK_PLUS_DRIFT vs A0_none "
      "(tie under every seed; upper bound +0.03 to +0.07). No verdict changed between the 10 seeds.\n")
    # criterion
    w("## 4. Pre-set success criterion (C1 and C2)\n")
    c2 = stored2["C2_recovers_faster"].astype(bool)
    per = []
    for bs in BOOT_SEEDS:
        g = df[(df.boot_seed == bs) & (df.reference == "A0")].set_index("scenario")
        c1 = g.lo > 0
        per.append(sorted(s for s in SCN_ORDER if c1[s] and c2[s]))
    uniq = {tuple(p) for p in per}
    w("C2 (faster mean adaptation after the first shock) has no random component; stored values: " +
      ", ".join(f"{s} {'yes' if c2[s] else 'no'}" for s in SCN_ORDER) + ".")
    w("C1 re-evaluated with each bootstrap seed; criterion met (C1 and C2) in: " +
      "; ".join(f"{len(p)} of 7 ({', '.join(p)})" for p in sorted(uniq)) +
      f" (same set under all {len(BOOT_SEEDS)} seeds: {'yes' if len(uniq) == 1 else 'NO'}).")
    w("COLLAPSE has C2 = no, so its borderline C1 cannot change the criterion count.\n")
    w("## 5. The prototype results panel\n")
    w("The panel (`prototype/results_panel.py`, `per_scenario()`) displays the **stored Day 3 table** "
      "(`results/day3_7scen_table.csv`: 5,000 resamples, one generator with seed 99 shared across all cells) and the "
      "per-seed counts from `results/day3_combined_7scen.csv`; it does not resample. Its COLLAPSE A1-vs-A0 row therefore "
      f"shows [{stored3.loc['COLLAPSE', 'vs_A0_lo']:+.2f}, {stored3.loc['COLLAPSE', 'vs_A0_hi']:+.2f}], read as 'A1 fewer'. "
      "See section 2 for how that compares with the fixed-seed runs.")
    (R / "bootstrap_sensitivity.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(rep))
    print("wrote results/bootstrap_sensitivity.md and .csv")


if __name__ == "__main__":
    main()
