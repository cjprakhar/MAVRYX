"""Parallel multi-scenario / multi-seed evaluation suite.

Every (scenario, seed) cell is run by one worker process; inside a cell all policies see the
SAME pre-generated trace (asserted via the fingerprint, as in ``run_paired``).  Policies are
created inside the worker from a registry name so nothing unpicklable crosses processes.

Per-run row = scalar metrics from ``compute_metrics`` + planner stats + per-shock adaptation time
(``adapt_<shock_start>``; ``-1`` = never recovers, ``NaN`` = not applicable) + belief coverage stats.
"""
from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, Sequence

import numpy as np
import pandas as pd

from evaluation.experiments import Scenario, make_trace, run_episode
from evaluation.metrics import adaptation_time

# name -> zero-arg factory.  Filled by `register_policy` (see evaluation/policies_registry.py).
POLICY_FACTORIES: dict[str, Callable[[], object]] = {}


def register_policy(name: str, factory: Callable[[], object]) -> None:
    POLICY_FACTORIES[name] = factory


def _ensure_registry() -> None:
    if not POLICY_FACTORIES:
        import evaluation.policies_registry  # noqa: F401  (populates POLICY_FACTORIES)


def make_policy(name: str):
    """Registry name -> policy.  Names of the form ``Nominal(w=10,mc=0.03,H=6)`` are parsed."""
    _ensure_registry()
    if name in POLICY_FACTORIES:
        return POLICY_FACTORIES[name]()
    from evaluation.policies_registry import parse_parametrised
    return parse_parametrised(name)


def adaptation_columns(history: pd.DataFrame, shock_starts: Sequence[int]) -> dict:
    out = {}
    unmet = history["unmet_new"].to_numpy(dtype=float)
    for s in shock_starts:
        pre = min(20, s)
        if pre < 1 or s >= len(unmet):
            out[f"adapt_{s}"] = float("nan")
            continue
        a = adaptation_time(unmet, s, pre_window=pre)
        out[f"adapt_{s}"] = -1.0 if a is None else float(a)
    return out


def run_cell(args) -> list[dict]:
    """One (scenario, seed): run every named policy on the shared trace."""
    scenario, seed, policy_names, keep_history = args
    _ensure_registry()
    trace = make_trace(scenario, seed)
    fp = trace.fingerprint()
    starts = sorted({s.start for s in scenario.demand.shocks})
    rows = []
    for pn in policy_names:
        pol = make_policy(pn)
        rec = run_episode(pol, scenario, seed, trace=trace)
        assert rec.trace.fingerprint() == fp
        row = {"scenario": scenario.name, "policy": pn, "seed": seed}
        row.update({k: v for k, v in rec.metrics.items() if not isinstance(v, dict)})
        row.update(adaptation_columns(rec.result.history, starts))
        if keep_history:
            row["_history"] = rec.result.history
        rows.append(row)
    return rows


def run_suite(scenarios: Sequence[Scenario], policy_names: Sequence[str], seeds: Sequence[int],
              workers: int = 6, keep_history: bool = False, progress: bool = True) -> pd.DataFrame:
    cells = [(sc, s, tuple(policy_names), keep_history) for sc in scenarios for s in seeds]
    rows: list[dict] = []
    t0 = time.perf_counter()
    if workers <= 1:
        for i, c in enumerate(cells):
            rows.extend(run_cell(c))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for i, r in enumerate(ex.map(run_cell, cells, chunksize=1)):
                rows.extend(r)
                if progress and (i + 1) % 30 == 0:
                    print(f"  ... {i + 1}/{len(cells)} cells, {time.perf_counter() - t0:.0f}s", flush=True)
    return pd.DataFrame(rows)
