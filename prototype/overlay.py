"""What-if shock overlay: extra demand added to a pre-generated trace, in place.

The evaluated scenarios are the primary option.  This is an exploratory tool, labelled as such in every
state it touches.

Method (superposition).  Demand is ``count[t, z] ~ Poisson(rate[t, z])``.  A multiplier ``m`` on one
zone and a window of future steps turns the rate into ``m * rate``.  The sum of two independent Poisson
variables is Poisson with the summed rate, so adding an independent ``Poisson((m - 1) * rate[t, z])``
draw to the existing count gives exactly ``Poisson(m * rate[t, z])``.  Every cell outside the chosen
zone/window is untouched, which regenerating the whole trace from the seed does not guarantee (Poisson
sampling consumes a variable number of random numbers; the Phase 1 check re-drew 47% of the other zones).

Randomness.  The draw for cell ``(step, zone)`` comes from its own stream
``SeedSequence([seed, SHOCK_STREAM, step, zone, round(1000 * m)])``.  It does not depend on the policies,
on the demand stream, on the order of clicks, or on the window length, and it is the same for every policy
because all policies read the same arrays.  Nothing here touches NumPy's or Python's global random state.
Stacked overlays multiply (the second one uses the already raised rate).
"""
from __future__ import annotations

import numpy as np

from environment.demand_generator import DemandTrace
from environment.travel_matrix import ZONE_NAMES

SHOCK_STREAM = 0x53484F43                     # "SHOC"
WHATIF_LABEL = "what-if shock, not part of the evaluated scenarios"
MAX_MULTIPLIER = 15.0


def _cell_rng(seed: int, step: int, zone: int, multiplier: float) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence(
        [int(seed), SHOCK_STREAM, int(step), int(zone), int(round(1000 * multiplier))]))


def validate(zones, multiplier, duration, start: int, horizon: int) -> tuple[tuple[int, ...], float, int]:
    if start >= horizon:
        raise ValueError("the run has finished; reset first")
    if not isinstance(zones, (list, tuple)) or not zones or any(z not in ZONE_NAMES for z in zones):
        raise ValueError("choose at least one zone between A and H")
    if isinstance(multiplier, bool) or not isinstance(multiplier, (int, float)) \
            or not 1.0 < float(multiplier) <= MAX_MULTIPLIER:
        raise ValueError(f"multiplier must be above 1 and at most {MAX_MULTIPLIER:g}")
    remaining = horizon - start
    if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= remaining:
        raise ValueError(f"duration must be a whole number between 1 and {remaining} steps")
    return tuple(sorted({ZONE_NAMES.index(z) for z in zones})), float(multiplier), int(duration)


def apply_whatif_shock(trace: DemandTrace, seed: int, zones, multiplier, duration, start: int) -> dict:
    """Add the overlay to ``trace`` in place from step ``start`` (the next unprocessed step).

    Returns the overlay record (what was added, per zone).  Raises before changing anything if the
    arguments are invalid.
    """
    horizon = trace.counts.shape[0]
    zone_idx, mult, dur = validate(zones, multiplier, duration, start, horizon)
    end = min(start + dur, horizon)                         # exclusive
    added = {}
    extra_all = np.zeros((end - start, len(zone_idx)), dtype=trace.counts.dtype)
    for j, z in enumerate(zone_idx):
        for k, s in enumerate(range(start, end)):
            lam = (mult - 1.0) * float(trace.rates[s, z])
            extra_all[k, j] = _cell_rng(seed, s, z, mult).poisson(lam)
    for j, z in enumerate(zone_idx):                         # only now mutate (all-or-nothing)
        trace.counts[start:end, z] += extra_all[:, j]
        trace.rates[start:end, z] *= mult
        added[ZONE_NAMES[z]] = int(extra_all[:, j].sum())
    return {"kind": "SPIKE", "what_if": True, "label": WHATIF_LABEL,
            "zones": [ZONE_NAMES[z] for z in zone_idx], "start": int(start), "end": int(end - 1),
            "multiplier": mult, "extra_requests": int(sum(added.values())), "extra_by_zone": added,
            "stream": f"SeedSequence([seed, 0x{SHOCK_STREAM:X}, step, zone, round(1000*multiplier)])"}
