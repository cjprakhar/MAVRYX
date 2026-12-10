"""Figures for the MAVRYX complete technical report.

READ-ONLY with respect to the project: this script reads stored result files under ``results/`` and
writes PNG files only to ``results/report/figures/``.  It runs no simulation, no policy and no solver.

Run from the project root:
    .venv-ortools\\Scripts\\python.exe results\\report\\scripts\\make_report_figures.py

Each figure's source file is printed and also written into ``results/report/figures/SOURCES.txt``.
Colours: the categorical reference palette (fixed slot order), light mode, for print.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results"
OUT = RES / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

SLOT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
SCEN = ["TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "COLLAPSE", "GRADUAL_DRIFT",
        "SHOCK_PLUS_DRIFT", "LONG_HORIZON_REPEATED"]
SHORT = {"TUNING": "TUNING", "LARGER_SPIKE": "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS": "MULTI_ZONE",
         "COLLAPSE": "COLLAPSE", "GRADUAL_DRIFT": "GRADUAL_DRIFT", "SHOCK_PLUS_DRIFT": "SHOCK+DRIFT",
         "LONG_HORIZON_REPEATED": "LONG_HORIZON"}
SOURCES: list[str] = []

plt.rcParams.update({"font.size": 9, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.titlesize": 10, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100})


def save(fig, name: str, src: str, note: str) -> None:
    fig.text(0.01, 0.005, f"Source: {src}. {note}", fontsize=7, color=TEXT2, ha="left", va="bottom")
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    SOURCES.append(f"{name}: {src} | {note}")
    print("wrote", name, "<-", src)


def grid(ax, axis="x"):
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------------- F1 A1 vs references, 7 scenarios
def fig_forest():
    t = pd.read_csv(RES / "day3_7scen_table.csv")
    a1 = t[t.policy == "A1"].set_index("scenario").loc[SCEN]
    refs = [("vs_A0", "A1 vs A0 (return-home)"), ("vs_A0_none", "A1 vs A0_none (no repositioning)"),
            ("vs_NominalPlanner", "A1 vs NominalPlanner")]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
    y = range(len(SCEN))[::-1]
    for ax, (col, title) in zip(axes, refs):
        for yi, s in zip(y, SCEN):
            m, lo, hi = a1.loc[s, col], a1.loc[s, col + "_lo"], a1.loc[s, col + "_hi"]
            verdict = "WIN" if lo > 0 else ("LOSS" if hi < 0 else "tie")
            filled = verdict != "tie"
            ax.plot([lo, hi], [yi, yi], color=SLOT[0], lw=2, solid_capstyle="round")
            ax.plot(m, yi, "o", ms=6, color=SLOT[0] if filled else "white", mec=SLOT[0], mew=1.6)
            ax.text(hi + 0.15, yi, verdict, va="center", fontsize=7, color=TEXT)
        ax.axvline(0, color=TEXT2, lw=1)
        ax.set_title(title, loc="left")
        ax.set_xlabel("reference − A1, unmet per run\n(positive = A1 had fewer unmet)")
        grid(ax)
    axes[0].set_yticks(list(y))
    axes[0].set_yticklabels([SHORT[s] for s in SCEN])
    fig.suptitle("A1 against three baselines: paired mean difference and 95% bootstrap CI "
                 "(OR-Tools 9.15.6755, evaluation seeds 0-29)", x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    save(fig, "fig01_a1_vs_baselines_forest.png", "results/day3_7scen_table.csv (rows policy=A1)",
         "5,000 resamples, rng 99. Filled marker = CI excludes 0. COLLAPSE vs A0 and LARGER_SPIKE vs A0_none "
         "are borderline (results/bootstrap_sensitivity.md).")


# ---------------------------------------------------------------------- F2 unmet means and Oracle
def fig_unmet_bars():
    t = pd.read_csv(RES / "day3_7scen_table.csv")
    pols = ["A0", "A0_none", "NominalPlanner", "A1", "Oracle"]
    colors = [SLOT[1], SLOT[2], SLOT[6], SLOT[0], "#9a9a9a"]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    w = 0.16
    for i, (p, c) in enumerate(zip(pols, colors)):
        vals = [t[(t.scenario == s) & (t.policy == p)].unmet.iloc[0] for s in SCEN]
        xs = [k + (i - 2) * (w + 0.01) for k in range(len(SCEN))]
        ax.bar(xs, vals, width=w, color=c, label=p, hatch="//" if p == "Oracle" else None,
               edgecolor="white", linewidth=0.6)
    ax.set_xticks(range(len(SCEN)))
    ax.set_xticklabels([SHORT[s] for s in SCEN])
    ax.set_ylabel("unmet requests incl. pending, mean per run")
    grid(ax, "y")
    ax.legend(ncol=5, frameon=False, loc="upper left", fontsize=8)
    ax.set_title("Mean unmet requests per run by policy (OR-Tools 9.15.6755, evaluation seeds 0-29, 30 paired seeds)",
                 loc="left")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "fig02_unmet_by_policy_with_oracle.png", "results/day3_7scen_table.csv (column unmet)",
         "Oracle = clairvoyant benchmark (hatched), not a deployable policy and not a guaranteed lower bound per seed. "
         "LONG_HORIZON has 600 steps, the others 200.")


# ---------------------------------------------------------------------- F3 CUSUM detection
def fig_cusum():
    d = pd.read_csv(RES / "day3_detection.csv")
    d = d[d.policy == "A1_cd"].set_index("scenario").loc[SCEN]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.3), sharey=True)
    y = list(range(len(SCEN)))[::-1]
    sd = d.SPIKE_delay_mean
    a.barh([yy for yy, s in zip(y, SCEN) if pd.notna(sd[s])], [sd[s] for s in SCEN if pd.notna(sd[s])],
           color=SLOT[0], height=0.55)
    for yy, s in zip(y, SCEN):
        a.text((sd[s] if pd.notna(sd[s]) else 0) + 0.1, yy,
               f"{sd[s]:.2f}" if pd.notna(sd[s]) else "no spike", va="center", fontsize=7, color=TEXT)
    a.set_title("Spike detection delay (mean steps after onset)", loc="left")
    a.set_xlabel("steps")
    grid(a)
    fa = d.false_alarms_per_100_steps_all_zones
    b.barh(y, [fa[s] for s in SCEN], color=SLOT[1], height=0.55)
    for yy, s in zip(y, SCEN):
        b.text(fa[s] + 0.005, yy, f"{fa[s]:.2f}", va="center", fontsize=7, color=TEXT)
    b.set_title("False alarms per 100 steps (all 8 zones)", loc="left")
    grid(b)
    a.set_yticks(y)
    a.set_yticklabels([SHORT[s] for s in SCEN])
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "fig03_cusum_detection.png", "results/day3_detection.csv (rows policy=A1_cd)",
         "Poisson CUSUM, frozen in results/a1_frozen_config_v3.json; OR-Tools, evaluation seeds 0-29. "
         "Collapse branch disabled.")


# ---------------------------------------------------------------------- F4 Day 4 lead time
def fig_lead():
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    for ax, preset in zip(axes, ["clean", "moderate", "poor"]):
        for k, (bk, c, off) in enumerate([("networkx", SLOT[0], -0.15), ("ortools", SLOT[1], 0.15)]):
            t = pd.read_csv(RES / "day4_eval" / bk / "day4_lead_time_table.csv")
            t = t[(t.scenario == "POOLED_4_SHOCK") & (t.preset == preset)].sort_values("lead")
            xs = [i + off for i in range(len(t))]
            for x, (_, r) in zip(xs, t.iterrows()):
                ax.plot([x, x], [r.lo_A1, r.hi_A1], color=c, lw=2, solid_capstyle="round")
                ax.plot(x, r.diff_vs_A1, "o" if k == 0 else "s", ms=5, color=c,
                        label=("NetworkX (primary)" if k == 0 else "OR-Tools (sensitivity)") if x == xs[0] else None)
            ax.set_xticks(range(len(t)))
            ax.set_xticklabels([f"lead {L}" for L in t.lead])
        ax.axhline(0, color=TEXT2, lw=1)
        ax.set_title(f"{preset} warnings", loc="left")
        grid(ax, "y")
        if preset == "moderate":
            ax.annotate("preregistered\nprimary cell (H1)", xy=(2, 1.39), xytext=(2.3, 2.0), fontsize=7,
                        color=TEXT, arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.8))
    axes[0].set_ylabel("A1 − A2 unmet per run, pooled 4 shock scenarios\n(positive = A2 had fewer unmet)")
    axes[0].legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "fig04_day4_lead_time_a2_vs_a1.png",
         "results/day4_eval/{networkx,ortools}/day4_lead_time_table.csv (scenario POOLED_4_SHOCK)",
         "Evaluation seeds 0-29, 5,000 resamples, seed 2026, no multiplicity correction; only moderate lead 5 was preregistered.")


# ---------------------------------------------------------------------- F5 false-alarm sweep (exploratory)
def fig_fa():
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.3))
    for bk, c, mk in [("networkx", SLOT[0], "o"), ("ortools", SLOT[1], "s")]:
        t = pd.read_csv(RES / "day4_eval" / bk / "day4_fa_sweep_table.csv")
        ns = t[t.scenario == "NO_SHOCK"].sort_values("false_alarm_rate")
        a.plot(ns.false_alarm_rate, ns.extra_moves, marker=mk, color=c, lw=2, ms=5,
               label="NetworkX (primary)" if bk == "networkx" else "OR-Tools")
        sh = t[t.scenario != "NO_SHOCK"].groupby("false_alarm_rate").A2_unmet.mean()
        b.plot(sh.index, sh.values, marker=mk, color=c, lw=2, ms=5)
    a.set_title("NO_SHOCK: extra moves of A2 vs A1 per run", loc="left")
    a.set_xlabel("false-alarm rate (per zone per 100 steps)")
    b.set_title("A2 unmet, mean of the 4 shock scenarios", loc="left")
    b.set_xlabel("false-alarm rate (per zone per 100 steps)")
    for ax in (a, b):
        grid(ax, "y")
    a.legend(frameon=False, fontsize=7)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "fig05_false_alarm_sweep.png", "results/day4_eval/{networkx,ortools}/day4_fa_sweep_table.csv",
         "EXPLORATORY: clean preset, lead 5, estimator refitted per rate; seeds 0-29. The H2 test itself is in "
         "day4_hypotheses_results.csv.")


# ---------------------------------------------------------------------- F6 Day 4B simulated reviewers
def fig_review():
    t = pd.read_csv(RES / "day4b_review_table.csv")
    t = t[(t.policy == "A1") & (t.reviewer != "none")]
    revs = ["approve_all", "threshold_0.4", "threshold_0.55", "threshold_0.7", "delay_1"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 2.9), sharey=True)
    y = list(range(len(revs)))[::-1]
    for ax, sc in zip(axes, ["TUNING", "LARGER_SPIKE"]):
        s = t[t.scenario == sc].set_index("reviewer").loc[revs]
        for yy, r in zip(y, revs):
            lo, hi, m = s.loc[r, "unmet_including_pending_lo"], s.loc[r, "unmet_including_pending_hi"], \
                s.loc[r, "unmet_including_pending_diff"]
            ax.plot([lo, hi], [yy, yy], color=SLOT[2], lw=2, solid_capstyle="round")
            ax.plot(m, yy, "o", ms=6, color=SLOT[2])
        ax.axvline(0, color=TEXT2, lw=1)
        ax.set_title(f"{sc}: A1 reviewed − A1 unreviewed", loc="left")
        ax.set_xlabel("unmet per run (negative = fewer unmet with review)")
        grid(ax)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(revs)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "fig06_day4b_simulated_reviewers.png", "results/day4b_review_table.csv (policy A1)",
         "EXPLORATORY; scripted reviewers, not humans; NetworkX 3.6.1; seeds 0-29.")


if __name__ == "__main__":
    for f in (fig_forest, fig_unmet_bars, fig_cusum, fig_lead, fig_fa, fig_review):
        f()
    (OUT / "SOURCES.txt").write_text("\n".join(SOURCES) + "\n", encoding="utf-8")
