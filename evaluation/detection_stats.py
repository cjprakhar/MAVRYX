"""Detection delay / false-alarm statistics from the per-episode ``cd_log`` ("step:zone:dir;...").

Ground truth = the scenario's shock list.  A detection counts as TRUE if it lies in a shock's zone within
``[start, start + duration + grace)``; every other detection is FALSE.  Delay = first 'up' detection in an
affected zone inside ``[start, start + duration)`` minus ``start`` (reported separately for abrupt SPIKE shocks
and for gradual RAMPs, where "start" is less meaningful).  ``None`` = missed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from environment.demand_generator import ShockType

GRACE = 30


def parse_log(s) -> list[tuple[int, int, str]]:
    if not isinstance(s, str) or not s:
        return []
    out = []
    for item in s.split(";"):
        t, z, d = item.split(":")
        out.append((int(t), int(z), d))
    return out


def episode_stats(log, scenario) -> dict:
    shocks = scenario.demand.shocks
    true_d, delays = [], {"SPIKE": [], "RAMP": [], "COLLAPSE": []}
    for t, z, d in log:
        ok = any(z in s.zones and s.start <= t < s.start + s.duration + GRACE for s in shocks)
        true_d.append(ok)
    for s in shocks:
        ts = [t for t, z, d in log if z in s.zones and s.start <= t < s.start + s.duration and d == "up"]
        delays[s.kind.value].append(min(ts) - s.start if ts else None)
    return {"n_detections": len(log), "n_false": int(len(log) - sum(true_d)), "delays": delays}


def summarise(df: pd.DataFrame, scenario) -> dict:
    """Aggregate over the rows of ONE (scenario, policy) group."""
    T = scenario.horizon
    eps = [episode_stats(parse_log(s), scenario) for s in df["cd_log"].fillna("")]
    nz = scenario.demand.n_zones
    out = {"episodes": len(eps), "false_alarms_per_100_steps_all_zones": 100.0 * np.mean([e["n_false"] for e in eps]) / T,
           "detections_per_episode": float(np.mean([e["n_detections"] for e in eps]))}
    for kind in ("SPIKE", "RAMP", "COLLAPSE"):
        vals = [v for e in eps for v in e["delays"][kind]]
        if vals:
            got = [v for v in vals if v is not None]
            out[f"{kind}_detected_frac"] = len(got) / len(vals)
            out[f"{kind}_delay_mean"] = float(np.mean(got)) if got else float("nan")
            out[f"{kind}_delay_median"] = float(np.median(got)) if got else float("nan")
    return out
