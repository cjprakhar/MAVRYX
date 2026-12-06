"""Day-4 episode runner and metrics.

One *job* = (policy, preset, lead).  Policies that do not read warnings use preset "-", lead -1 and are
run once per (scenario, seed).  All jobs of a (scenario, seed) cell share the same demand trace.

Metrics added to the Day-2 ones
-------------------------------
* ``unmet_post20``       requests expiring in the 20 steps after a SPIKE onset (union of the windows,
                         all zones); NaN for scenarios without a SPIKE.
* ``unnecessary_moves``  repositioning moves whose destination zone has no demand-increasing shock
                         (SPIKE, or upward RAMP including its held level) active or starting within the
                         next 6 steps.
* ``recovery_first``     steps to recover after the first shock onset (Day-2 definition, censored at
                         horizon - onset).
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from earlywarn.config import preset
from earlywarn.estimator import H
from earlywarn.policies import WARNING_POLICIES, WarningHarness, load_estimator, make_warning_policy
from earlywarn.signals import generate_warnings
from environment.demand_generator import ShockType
from evaluation.experiments import Scenario, make_trace, run_episode
from evaluation.scenarios import no_shock, tuning, all_scenarios
from evaluation.suite import adaptation_columns, make_policy

POST_WINDOW = 20


def day4_scenarios() -> dict[str, Scenario]:
    s = all_scenarios()
    out = {k: s[k] for k in ("TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "SHOCK_PLUS_DRIFT")}
    out["NO_SHOCK"] = no_shock()
    return out


def surge_mask(scenario: Scenario) -> np.ndarray:
    """``[T, Z]`` True where a demand-increasing shock is active."""
    T, Z = scenario.demand.horizon, scenario.demand.n_zones
    m = np.zeros((T, Z), dtype=bool)
    for s in scenario.demand.shocks:
        up = s.kind is ShockType.SPIKE or (s.kind is ShockType.RAMP and s.end_multiplier > s.start_multiplier)
        if up:
            m[:, list(s.zones)] |= (s.multiplier_series(T) > 1.0)[:, None]
    return m


def count_unnecessary(moves, mask: np.ndarray, horizon_k: int = H) -> int:
    return int(sum(not mask[t: t + horizon_k + 1, to].any() for t, _, _, to in moves))


def post_shock_unmet(history: pd.DataFrame, scenario: Scenario) -> float:
    onsets = [s.start for s in scenario.demand.shocks if s.kind is ShockType.SPIKE]
    if not onsets:
        return float("nan")
    win = np.zeros(len(history), dtype=bool)
    for t in onsets:
        win[t: t + POST_WINDOW] = True
    return float(history["unmet_new"].to_numpy()[win].sum())


def episode_row(harness: WarningHarness, scenario: Scenario, seed: int, trace) -> tuple[dict, object]:
    rec = run_episode(harness, scenario, seed, trace=trace)
    row = {k: v for k, v in rec.metrics.items() if not isinstance(v, dict)}
    hist = rec.result.history
    row["unmet_post20"] = post_shock_unmet(hist, scenario)
    row["unnecessary_moves"] = count_unnecessary(harness.moves, surge_mask(scenario))
    onsets = sorted({s.start for s in scenario.demand.shocks})
    if onsets:
        a = adaptation_columns(hist, onsets[:1])[f"adapt_{onsets[0]}"]
        row["recovery_first"] = scenario.horizon - onsets[0] if a < 0 else a
    else:
        row["recovery_first"] = float("nan")
    return row, rec


def run_job(scenario: Scenario, seed: int, job: tuple, trace=None, signals_cache: dict | None = None,
            params: dict | None = None) -> dict:
    name, pname, lead = job[:3]
    trace = trace if trace is not None else make_trace(scenario, seed)
    signals = None
    if name in WARNING_POLICIES:
        key = (pname, lead)
        cache = signals_cache if signals_cache is not None else {}
        if key not in cache:
            cache[key] = generate_warnings(scenario.demand, seed, preset(pname, lead), scenario.sim.travel)
        signals = cache[key]
        pol = make_warning_policy(name, load_estimator(pname, lead), params)
    else:
        pol = make_policy(name)
    row, _ = episode_row(WarningHarness(pol, signals), scenario, seed, trace)
    return {"scenario": scenario.name, "policy": name, "preset": pname, "lead": lead, "seed": seed, **row}


def _cell(args) -> list[dict]:
    scenario, seed, jobs = args
    trace = make_trace(scenario, seed)
    fp = trace.fingerprint()
    cache: dict = {}
    rows = []
    for job in jobs:                      # job = (policy, preset, lead[, params, tag])
        params = job[3] if len(job) > 3 else None
        row = run_job(scenario, seed, job, trace=trace, signals_cache=cache, params=params)
        if len(job) > 4:
            row["tag"] = job[4]
        rows.append(row)
    assert trace.fingerprint() == fp
    return rows


def run_jobs(scenarios, jobs, seeds, workers: int = 10, progress: bool = False) -> pd.DataFrame:
    cells = [(sc, int(s), jobs) for sc in scenarios for s in seeds]
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for i, r in enumerate(ex.map(_cell, cells, chunksize=1)):
            rows += r
            if progress and (i + 1) % 15 == 0:
                print(f"  ... {i + 1}/{len(cells)} cells", flush=True)
    return pd.DataFrame(rows)
