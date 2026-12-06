"""EXPLORATORY: A2 as a function of the false-alarm rate alone (needed for H2, because the presets change
several quality parameters together).  Clean miss rate, noise and leak; frozen A2 parameters; one
estimator per rate fitted on the training seeds 2000-2099."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

from earlywarn.config import preset
from earlywarn.estimator import TRAIN_SEEDS, ShockProbabilityEstimator, dataset
from earlywarn.evaluate import episode_row
from earlywarn.policies import WarningHarness, make_warning_policy
from earlywarn.signals import generate_warnings
from evaluation.experiments import make_trace
from evaluation.metrics import paired_bootstrap_ci


def sweep_config(rate: float, lead: int):
    return replace(preset("clean", lead), false_alarm_rate=float(rate), preset=f"clean_fa{rate}")


def _cell(args) -> list[dict]:
    scenario, seed, items, lead = args
    trace = make_trace(scenario, seed)
    rows = []
    for rate, coef in items:
        cfg = sweep_config(rate, lead)
        sig = generate_warnings(scenario.demand, seed, cfg, scenario.sim.travel)
        pol = make_warning_policy("A2", ShockProbabilityEstimator(coef))
        row, _ = episode_row(WarningHarness(pol, sig), scenario, seed, trace)
        rows.append({"scenario": scenario.name, "policy": "A2", "false_alarm_rate": rate, "lead": lead,
                     "seed": seed, **row})
    return rows


def run_sweep(scenarios, rates, lead: int, seeds, workers: int) -> pd.DataFrame:
    items = [(r, ShockProbabilityEstimator.fit(*dataset(sweep_config(r, lead), TRAIN_SEEDS)).coef)
             for r in rates]
    cells = [(sc, int(s), items, lead) for sc in scenarios for s in seeds]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return pd.DataFrame([row for rows in ex.map(_cell, cells) for row in rows])


def summarise(sweep: pd.DataFrame, main: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (scn, rate), g in sweep.groupby(["scenario", "false_alarm_rate"], sort=False):
        a1 = main[(main.scenario == scn) & (main.policy == "A1")].set_index("seed")
        g = g.set_index("seed").sort_index()
        a1 = a1.loc[g.index]
        mean, lo, hi = paired_bootstrap_ci((a1.unmet_including_pending - g.unmet_including_pending).values,
                                           5000, 0.05, np.random.default_rng(2026))
        rows.append({"scenario": scn, "false_alarm_rate": rate, "A2_unmet": g.unmet_including_pending.mean(),
                     "A1_unmet": a1.unmet_including_pending.mean(), "diff_A1_minus_A2": mean, "ci_lo": lo,
                     "ci_hi": hi, "extra_moves": float((g.reposition_trips - a1.reposition_trips).mean()),
                     "verdict": "WIN" if lo > 0 else ("LOSS" if hi < 0 else "tie")})
    return pd.DataFrame(rows)
