"""Day-2 figures (static Matplotlib).  Colour follows the policy (fixed slots), never its rank.

Palette: reference categorical slots (blue, orange, aqua, magenta, violet, ...) plus neutral grey for the
baselines.  Every chart has a legend; bars/lines are also separable by lightness/marker, not hue alone.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from evaluation.scenarios import EVAL_SEEDS, all_scenarios
from evaluation.suite import run_suite

COL = {"A0": "#666666", "A0_none": "#9c9c9c", "GreedyDemand": "#f2a600", "NominalPlanner": "#f47230",
       "A1": "#257de0", "A1_noACI": "#84b9f3", "Oracle": "#008a17"}
MARK = {"A0": "o", "A0_none": "s", "NominalPlanner": "^", "A1": "D", "Oracle": "v"}
BAR_POLICIES = ["A0", "A0_none", "GreedyDemand", "NominalPlanner", "A1", "A1_noACI", "Oracle"]
INK, GRID = "#191919", "#e3e3e3"


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#666666")


def bars(df: pd.DataFrame, out: Path) -> Path:
    scs = list(df.scenario.unique())
    fig, axes = plt.subplots(2, 4, figsize=(17, 7.5), sharey=False)
    for ax, scn in zip(axes.ravel(), scs):
        g = df[df.scenario == scn]
        for i, p in enumerate(BAR_POLICIES):
            v = g[g.policy == p].unmet_including_pending.values
            m, se = v.mean(), 1.96 * v.std(ddof=1) / np.sqrt(len(v))
            ax.bar(i, m, 0.7, color=COL[p], yerr=se, ecolor=INK, capsize=2, label=p,
                   hatch="//" if p == "Oracle" else None, edgecolor="white", lw=1)
        ax.set_title(scn, fontsize=10, color=INK, loc="left")
        ax.set_xticks([])
        _style(ax)
    ax = axes.ravel()[-1]
    ax.axis("off")
    h, l = axes.ravel()[0].get_legend_handles_labels()
    ax.legend(h, l, loc="center", frameon=False, fontsize=10, title="policy")
    fig.suptitle("Unmet demand incl. pending per run (mean, 95% CI of mean; seeds 0-29; lower is better)",
                 x=0.01, ha="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    plt.close(fig)
    return out


def timeseries(out: Path, scenarios=("TUNING", "LARGER_SPIKE", "SHOCK_PLUS_DRIFT"), workers: int = 6) -> Path:
    scs = all_scenarios()
    pols = ["A0", "A1", "Oracle"]
    fig, axes = plt.subplots(1, len(scenarios), figsize=(6 * len(scenarios), 4.2))
    for ax, scn in zip(axes, scenarios):
        d = run_suite([scs[scn]], pols, list(EVAL_SEEDS), workers, keep_history=True, progress=False)
        onsets = sorted({s.start for s in scs[scn].demand.shocks})
        for p in pols:
            hs = [h.unmet_new.values for h in d[d.policy == p]._history]
            y = np.mean(hs, axis=0)
            y = np.convolve(y, np.ones(5) / 5, mode="same")
            ax.plot(y, color=COL[p], lw=2, label=p, marker=MARK[p], markevery=25, ms=5)
        for o in onsets:
            ax.axvline(o, color="#999999", ls=":", lw=1)
        ax.set_title(f"{scn} (dotted = shock onsets)", fontsize=10, loc="left")
        ax.set_xlabel("step")
        ax.set_ylabel("unmet per step (mean over 30 seeds, 5-step avg)")
        _style(ax)
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    plt.close(fig)
    return out


def calibration(df: pd.DataFrame, out: Path) -> Path:
    a1 = df[df.policy == "A1"].groupby("scenario", sort=False)[["cov_calibrated", "cov_nominal"]].mean()
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(a1))
    ax.bar(x - 0.2, a1.cov_nominal, 0.38, color="#84b9f3", label="quantile model, no ACI (nominal 80% interval)")
    ax.bar(x + 0.2, a1.cov_calibrated, 0.38, color="#257de0", label="A1 after ACI (interval actually used)",
           hatch="//", edgecolor="white")
    ax.axhline(0.8, color=INK, ls="--", lw=1, label="target 0.80")
    ax.set_xticks(x)
    ax.set_xticklabels([s.replace("_", "\n") for s in a1.index], fontsize=8)
    ax.set_ylim(0.5, 1.0)
    ax.set_ylabel("empirical coverage (randomized PIT, all h)")
    ax.set_title("A1 interval coverage vs target (mean over seeds 0-29)", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    _style(ax)
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    plt.close(fig)
    return out


def long_horizon(df: pd.DataFrame, out: Path, n_cal_seeds: int = 8) -> Path:
    from evaluation.experiments import run_episode
    from evaluation.suite import make_policy
    sc = all_scenarios()["LONG_HORIZON_REPEATED"]
    pols = ["A0", "A0_none", "NominalPlanner", "A1", "Oracle"]
    d = run_suite([sc], pols, list(EVAL_SEEDS), 6, keep_history=True, progress=False)
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    for p in pols:
        hs = np.mean([h.unmet_new.values for h in d[d.policy == p]._history], axis=0)
        a.plot(np.cumsum(hs), color=COL[p], lw=2, label=p, marker=MARK[p], markevery=60, ms=5)
    onsets = sorted({s.start for s in sc.demand.shocks})
    for o in onsets:
        a.axvline(o, color="#999999", ls=":", lw=1)
        b.axvline(o, color="#999999", ls=":", lw=1)
    a.set_ylabel("cumulative unmet (mean of 30 seeds)")
    a.set_title("LONG_HORIZON_REPEATED (dotted = shock onsets)", loc="left", fontsize=10)
    a.legend(frameon=False, ncol=5)
    _style(a)
    T, W = sc.horizon, 50
    err_aci, err_nom = np.full((n_cal_seeds, T), np.nan), np.full((n_cal_seeds, T), np.nan)
    for i, seed in enumerate(EVAL_SEEDS[:n_cal_seeds]):
        pol = make_policy("A1")
        run_episode(pol, sc, seed)
        log = np.array([(t, c, n) for ag in pol.belief.agents for (t, h, c, n) in ag.eval_log if h == 1], float)
        for t in range(W, T):
            m = (log[:, 0] > t - W) & (log[:, 0] <= t)
            if m.sum():
                err_aci[i, t] = abs(log[m, 1].mean() - 0.8)
                err_nom[i, t] = abs(log[m, 2].mean() - 0.8)
    b.plot(np.nanmean(err_nom, 0), color="#84b9f3", lw=2, label="quantile model, no ACI")
    b.plot(np.nanmean(err_aci, 0), color="#257de0", lw=2, label="A1 (ACI)")
    b.set_ylabel("|rolling coverage - 0.80|\n(h=1, 50-step window, 8 seeds)")
    b.set_xlabel("step")
    b.legend(frameon=False)
    _style(b)
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    plt.close(fig)
    return out
