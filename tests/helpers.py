"""Shared test helpers."""
from __future__ import annotations

import numpy as np

from environment.demand_generator import DemandTrace
from environment.simulation import SimConfig, Simulator
from environment.travel_matrix import TravelMatrix
from evaluation.baseline import A0Policy

Z = 8


def scripted_trace(horizon: int, events: dict[tuple[int, int], int]) -> DemandTrace:
    """Trace with ``events[(step, zone)] = count`` arrivals and nothing else."""
    counts = np.zeros((horizon, Z), dtype=np.int64)
    for (t, z), n in events.items():
        counts[t, z] = n
    return DemandTrace(counts=counts, rates=counts.astype(float), seed=None)


def one_hot_policy(zones: list[int], mode: str = "none", name: str = "test") -> A0Policy:
    """A0 whose historical shares put the fleet in the given zones (equal split)."""
    shares = [0.0] * Z
    for z in zones:
        shares[z] += 1.0
    return A0Policy(shares, rebalance_mode=mode, name=name)


def make_sim(trace: DemandTrace, fleet: int = 1, max_wait: int = 4, service: int = 3) -> Simulator:
    return Simulator(SimConfig(fleet_size=fleet, max_wait=max_wait, service_duration=service,
                               travel=TravelMatrix()), trace)


def make_sim_cfg(trace: DemandTrace, **cfg_kwargs) -> Simulator:
    """Simulator with arbitrary SimConfig fields (e.g. dispatch_feasible_only)."""
    return Simulator(SimConfig(travel=TravelMatrix(), **cfg_kwargs), trace)
