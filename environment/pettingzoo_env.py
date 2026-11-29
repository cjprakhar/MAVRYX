"""PettingZoo ``ParallelEnv`` wrapper around the core simulator.

The core simulator (``environment.simulation``) does not import this module.

Agents
------
One agent per zone, named ``zone_A`` .. ``zone_H``.

Action (D9)
-----------
``Discrete(fleet_size + 1)``: the agent's **desired number of units in its own
zone** (target count).  The joint targets are converted to repositioning orders
deterministically:

1. Normalise the 8 targets so they sum to ``fleet_size`` with the largest-remainder
   method (all-zero targets -> uniform).
2. For each zone, ``current`` = vehicles *located or heading* there (every vehicle
   counted at its current/destination zone).  ``surplus_z = current_z - target_z``
   (capped by the number of AVAILABLE vehicles in the zone, because only AVAILABLE
   vehicles can move - no-recall rule); ``deficit_z = target_z - current_z``.
3. Repeatedly pick the (surplus zone, deficit zone) pair with the smallest travel
   time (ties: lower source zone, then lower destination zone) and move the
   lowest-id AVAILABLE vehicle of the source zone.

Dispatch stays inside the simulator (D1).

Observation (per agent, ``Box(float32, shape=(6,))``)
-----------------------------------------------------
``[0]`` arrivals in own zone at the current step (just revealed, event 1 of D5)
``[1]`` own-zone pending requests (after dispatch)
``[2]`` own-zone AVAILABLE (idle) vehicles
``[3]`` own-zone vehicles en route to the zone (TRAVELLING with this destination)
``[4]`` fleet-wide idle (AVAILABLE) vehicle count
``[5]`` step index normalised: ``t / horizon`` in ``[0, 1]``
Indices 0-4 are in ``[0, inf)``.

Rewards
-------
``reward[zone] = -(requests of this zone whose deadline expired during the step)``.

Termination / truncation
------------------------
Episodes are **never terminated**; all agents are **truncated** together when the
horizon is reached (after the horizon-th ``step`` call).

Seeding
-------
``reset(seed=s)`` pre-generates the demand trace from ``s`` (stream spawned via
``SeedSequence``).  Without a seed, the last seed is reused (default 0), so runs
are always deterministic.
"""
from __future__ import annotations

import functools
from typing import Any

import numpy as np
from gymnasium import spaces
from pettingzoo import ParallelEnv

from environment.demand_generator import generate_demand_trace
from environment.policy import (RepositionOrder, VehicleStatus, largest_remainder)
from environment.simulation import Simulator
from environment.travel_matrix import ZONE_NAMES

OBS_DIM = 6


def targets_to_orders(targets: np.ndarray, vehicles, travel, fleet_size: int) -> list[RepositionOrder]:
    """Deterministically convert per-zone target counts to repositioning orders."""
    Z = travel.n_zones
    t = np.asarray(targets, dtype=float)
    tgt = largest_remainder(t if t.sum() > 0 else np.ones(Z), fleet_size)
    current = [0] * Z
    avail: list[list[int]] = [[] for _ in range(Z)]
    for v in vehicles:
        current[v.zone] += 1
        if v.status is VehicleStatus.AVAILABLE:
            avail[v.zone].append(v.vehicle_id)
    for lst in avail:
        lst.sort()
    surplus = [min(max(current[z] - tgt[z], 0), len(avail[z])) for z in range(Z)]
    deficit = [max(tgt[z] - current[z], 0) for z in range(Z)]
    orders: list[RepositionOrder] = []
    while any(surplus) and any(deficit):
        best = None
        for s in range(Z):
            if not surplus[s]:
                continue
            for d in range(Z):
                if deficit[d]:
                    key = (travel.travel_time(s, d), s, d)
                    if best is None or key < best:
                        best = key
        _, s, d = best
        orders.append(RepositionOrder(avail[s].pop(0), d))
        surplus[s] -= 1
        deficit[d] -= 1
    return orders


class MavryxParallelEnv(ParallelEnv):
    """Multi-agent (one agent per zone) PettingZoo parallel environment."""

    metadata = {"name": "mavryx_v0", "render_modes": []}

    def __init__(self, scenario=None, initial_policy=None) -> None:
        from evaluation.baseline import A0Policy
        from evaluation.experiments import default_scenario
        self.scenario = scenario or default_scenario()
        self.initial_policy = initial_policy or A0Policy(
            self.scenario.demand.base_rates, rebalance_mode="none")
        self.n_zones = self.scenario.demand.n_zones
        self.fleet_size = self.scenario.sim.fleet_size
        self.horizon = self.scenario.horizon
        self.possible_agents = [f"zone_{ZONE_NAMES[z]}" for z in range(self.n_zones)]
        self.agents: list[str] = []
        self._seed = 0
        self.sim: Simulator | None = None
        self.render_mode = None

    # ---- spaces
    @functools.lru_cache(maxsize=None)
    def observation_space(self, agent: str) -> spaces.Box:
        low = np.zeros(OBS_DIM, dtype=np.float32)
        high = np.array([np.inf] * 5 + [1.0], dtype=np.float32)
        return spaces.Box(low, high, dtype=np.float32)

    @functools.lru_cache(maxsize=None)
    def action_space(self, agent: str) -> spaces.Discrete:
        return spaces.Discrete(self.fleet_size + 1)

    # ---- helpers
    def _obs(self) -> dict[str, np.ndarray]:
        o = self.sim.observation()
        idle_by_zone = np.zeros(self.n_zones)
        for v in o.vehicles:
            if v.status is VehicleStatus.AVAILABLE:
                idle_by_zone[v.zone] += 1
        step_norm = min(self.sim.t / self.horizon, 1.0)
        out = {}
        for z, a in enumerate(self.possible_agents):
            out[a] = np.array([o.arrivals_by_zone[z], o.pending_by_zone[z], idle_by_zone[z],
                               o.enroute_by_zone[z], idle_by_zone.sum(), step_norm],
                              dtype=np.float32)
        return out

    # ---- API
    def reset(self, seed: int | None = None, options: dict | None = None):
        if seed is not None:
            self._seed = int(seed)
        trace = generate_demand_trace(self.scenario.demand, self._seed)
        self.sim = Simulator(self.scenario.sim, trace)
        self.sim.reset(self.initial_policy.initial_allocation(self.fleet_size, self.n_zones))
        self.sim.begin_step()
        self.agents = list(self.possible_agents)
        return self._obs(), {a: {} for a in self.agents}

    def step(self, actions: dict[str, Any]):
        if not self.agents:
            raise RuntimeError("call reset() before step().")
        targets = np.zeros(self.n_zones)
        for z, a in enumerate(self.possible_agents):
            targets[z] = int(actions.get(a, 0)) if a in actions else 0
        if np.any(targets < 0) or np.any(targets > self.fleet_size):
            raise ValueError("actions must be in [0, fleet_size].")
        obs0 = self.sim.observation()
        orders = targets_to_orders(targets, obs0.vehicles, self.sim.config.travel, self.fleet_size)
        self.sim.end_step(orders)
        expired = self.sim._step_expired.copy()
        done = self.sim.done
        if not done:
            self.sim.begin_step()
        observations = self._obs()
        rewards = {a: -float(expired[z]) for z, a in enumerate(self.possible_agents)}
        terminations = {a: False for a in self.possible_agents}
        truncations = {a: done for a in self.possible_agents}
        infos = {a: {} for a in self.possible_agents}
        if done:
            self.agents = []
        return observations, rewards, terminations, truncations, infos

    def render(self) -> None:  # pragma: no cover - no rendering
        return None

    def close(self) -> None:  # pragma: no cover
        return None
