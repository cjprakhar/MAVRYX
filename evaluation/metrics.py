"""Metrics and statistical helpers.

Conventions
-----------
* Every request ends SERVED / UNMET / PENDING, and ``total = served + unmet +
  pending_at_end`` is asserted in :func:`compute_metrics`.
* ``unmet_demand`` counts deadline-expired requests only; ``unmet_including_pending``
  adds requests still queued at the horizon.  **A0-vs-A1 comparisons use
  ``unmet_including_pending``** so a policy cannot look good by leaving requests pending.
* Undefined averages (e.g. response time with zero served requests, rates with
  zero requests) are returned as ``float('nan')`` (``null`` in JSON), never 0.
* ``units_moved`` = dispatch trips with travel time > 0 + repositioning trips
  (a trip where origin == destination is not counted).
* ``vehicle_utilization`` = (vehicle-steps in SERVING or TRAVELLING) / (fleet x horizon),
  measured on the state recorded at the end of each step (after dispatch and repositioning).
* ``worst_zone_unmet_share`` = max over zones of (unmet + pending) / requests in the
  zone; zones with zero requests contribute 0.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
import pandas as pd

from environment.simulation import RequestState, SimulationResult
from environment.travel_matrix import ZONE_NAMES

NAN = float("nan")


def _safe_div(a: float, b: float) -> float:
    return a / b if b else NAN


def zone_table(result: SimulationResult) -> pd.DataFrame:
    """Per-zone request counts and unmet shares."""
    Z = result.n_zones
    rows = []
    for z in range(Z):
        rs = [r for r in result.requests if r.zone == z]
        served = [r for r in rs if r.state is RequestState.SERVED]
        unmet = sum(r.state is RequestState.UNMET for r in rs)
        pend = sum(r.state is RequestState.PENDING for r in rs)
        rt = [r.response_time for r in served]
        rows.append({
            "zone": ZONE_NAMES[z] if z < len(ZONE_NAMES) else str(z),
            "requests": len(rs), "served": len(served), "unmet": unmet, "pending": pend,
            "unmet_including_pending": unmet + pend,
            "unmet_share": _safe_div(unmet + pend, len(rs)) if rs else 0.0,
            "avg_response_time": float(np.mean(rt)) if rt else NAN,
        })
    return pd.DataFrame(rows)


def compute_metrics(result: SimulationResult) -> dict:
    """Scalar metrics for one episode (see module docstring for definitions)."""
    reqs = result.requests
    served = [r for r in reqs if r.state is RequestState.SERVED]
    unmet = sum(r.state is RequestState.UNMET for r in reqs)
    pending = sum(r.state is RequestState.PENDING for r in reqs)
    total = len(reqs)
    if total != len(served) + unmet + pending:  # pragma: no cover - guard
        raise AssertionError("total != served + unmet + pending")
    rt = np.array([r.response_time for r in served], dtype=float)
    wt = np.array([r.waiting_time for r in served], dtype=float)
    zt = zone_table(result)
    h = result.history
    fleet = result.config.fleet_size
    steps = result.horizon
    busy = float((h["travelling"] + h["serving"]).sum()) if len(h) else 0.0
    return {
        "simulation_steps": steps,
        "total_zones": result.n_zones,
        "total_ambulances": fleet,
        "total_requests": total,
        "requests_served": len(served),
        "unmet_demand": unmet,
        "pending_at_end": pending,
        "unmet_including_pending": unmet + pending,
        "service_rate": _safe_div(len(served), total),
        "unmet_rate": _safe_div(unmet, total),
        "unmet_including_pending_rate": _safe_div(unmet + pending, total),
        "avg_response_time": float(rt.mean()) if len(rt) else NAN,
        "p95_response_time": float(np.percentile(rt, 95)) if len(rt) else NAN,
        "avg_waiting_time": float(wt.mean()) if len(wt) else NAN,
        "units_moved": result.dispatch_trips + result.reposition_trips,
        "dispatch_trips": result.dispatch_trips,
        "reposition_trips": result.reposition_trips,
        "vehicle_utilization": _safe_div(busy, fleet * steps) if fleet * steps else NAN,
        "worst_zone_unmet_share": float(zt["unmet_share"].max()) if len(zt) else NAN,
        "zone_unmet": {r.zone: int(r.unmet) for r in zt.itertuples()},
        "zone_served": {r.zone: int(r.served) for r in zt.itertuples()},
    }


def to_jsonable(obj):
    """Recursively convert NaN -> None and numpy scalars -> Python for JSON."""
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if math.isnan(float(obj)) else float(obj)
    return obj


# --------------------------------------------------------------- comparison helpers
def improvement_percent(a0_unmet: float, a1_unmet: float) -> float:
    """(A0 - A1) / A0 x 100.

    If A0 == 0 the ratio is undefined: returns 0.0 when A1 is also 0 (no change),
    and ``-inf`` when A1 > 0 (strictly worse than a perfect baseline).
    """
    if a0_unmet == 0:
        return 0.0 if a1_unmet == 0 else float("-inf")
    return (a0_unmet - a1_unmet) / a0_unmet * 100.0


def gap_closed(a0: float, a1: float, clairvoyant: float, eps: float = 1e-12) -> float:
    """(A0 - A1) / (A0 - clairvoyant); NaN when A0 equals the clairvoyant value."""
    denom = a0 - clairvoyant
    if abs(denom) <= eps:
        return NAN
    return (a0 - a1) / denom


def adaptation_time(unmet_series: Sequence[float], shock_step: int, pre_window: int,
                    tolerance: float = 0.10, smoothing_window: int = 5) -> int | None:
    """Steps after ``shock_step`` until smoothed unmet returns to its pre-shock level.

    * ``pre_level`` = mean of ``unmet_series[shock_step-pre_window : shock_step]``.
    * Smoothing is a trailing moving average of ``smoothing_window`` steps.
    * "Within tolerance" means ``|smoothed - pre_level| <= tolerance * pre_level``
      (when ``pre_level == 0`` the smoothed series must be exactly 0).
    * The series must first leave the band at some step ``j >= shock_step``; the
      result is ``i - shock_step`` for the first ``i > j`` back inside the band.
      If it never leaves the band the shock caused no measurable degradation: 0.
    * Returns ``None`` if it never recovers within the series.
    """
    x = np.asarray(unmet_series, dtype=float)
    if pre_window < 1 or smoothing_window < 1:
        raise ValueError("pre_window and smoothing_window must be >= 1.")
    if shock_step < pre_window or shock_step >= len(x):
        raise ValueError("need pre_window <= shock_step < len(unmet_series).")
    pre = float(x[shock_step - pre_window: shock_step].mean())
    band = tolerance * abs(pre)
    csum = np.concatenate([[0.0], np.cumsum(x)])
    sm = np.array([(csum[i + 1] - csum[max(0, i + 1 - smoothing_window)])
                   / (i + 1 - max(0, i + 1 - smoothing_window)) for i in range(len(x))])
    inside = np.abs(sm - pre) <= band + 1e-12
    out = np.nonzero(~inside[shock_step:])[0]
    if len(out) == 0:
        return 0
    j = shock_step + int(out[0])
    back = np.nonzero(inside[j + 1:])[0]
    return None if len(back) == 0 else int(j + 1 + back[0] - shock_step)


def paired_bootstrap_ci(diffs: Sequence[float], n_boot: int = 10_000, alpha: float = 0.05,
                        rng: np.random.Generator | None = None) -> tuple[float, float, float]:
    """Mean of paired differences and a percentile bootstrap (1-alpha) CI.

    Returns ``(mean, lo, hi)``; all NaN for empty input.
    """
    d = np.asarray(diffs, dtype=float)
    if len(d) == 0:
        return NAN, NAN, NAN
    rng = rng if rng is not None else np.random.default_rng(0)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(d.mean()), float(lo), float(hi)
