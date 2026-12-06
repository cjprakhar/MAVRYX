"""Day-4 policies and the harness that feeds them warnings.

* ``A2``            frozen A1 + :class:`WarningMixtureBelief` (a wrapper, no copy of A1).
* ``Nominal_warn``  frozen NominalPlanner + the same wrapper, parameters and coordinator.
* ``RiskHeuristic`` moves idle vehicles toward the zones with the highest p_t; no optimisation.

Frozen parameters: ``results/a2_frozen_config_v1.json``.  Estimator coefficients:
``results/day4_estimators.json``.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from earlywarn.belief import AlertTracker, MixtureParams, WarningMixtureBelief
from earlywarn.estimator import ShockProbabilityEstimator, setting_key
from earlywarn.signals import WarningSignals
from environment.demand_generator import DEFAULT_BASE_RATES
from environment.policy import RepositionOrder, StepObservation, VehicleStatus, largest_remainder

RESULTS = Path(__file__).resolve().parent.parent / "results"
ESTIMATOR_FILE = RESULTS / "day4_estimators.json"
FROZEN_FILE = RESULTS / "a2_frozen_config_v1.json"
WARNING_POLICIES = ("Nominal_warn", "RiskHeuristic", "A2")


def load_estimator(preset_name: str, lead: int, path: Path = ESTIMATOR_FILE) -> ShockProbabilityEstimator:
    return ShockProbabilityEstimator(json.loads(path.read_text())["coef"][setting_key(preset_name, lead)])


def load_frozen(path: Path = FROZEN_FILE) -> dict:
    return json.loads(path.read_text())


class RiskHeuristicPolicy:
    """If a zone has p_t >= threshold it should hold ``units`` vehicles; idle vehicles are pulled from
    zones that are not alerted (nearest first).  Highest p_t is filled first.  No other repositioning."""

    def __init__(self, estimator, threshold: float = 0.1, units: int = 3, persist: int = 5,
                 name: str = "RiskHeuristic", historical_shares=DEFAULT_BASE_RATES) -> None:
        self.tracker = AlertTracker(estimator, persist)
        self.threshold = float(threshold)
        self.units = int(units)
        self.name = name
        self.shares = np.asarray(historical_shares, dtype=float)

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        self.tracker.reset()
        return largest_remainder(self.shares, fleet_size)

    def observe_warning(self, wobs) -> None:
        self.tracker.observe(wobs)

    def reposition(self, obs: StepObservation) -> list[RepositionOrder]:
        p = self.tracker.update(obs.step, obs.n_zones)[:, -1]
        alerted = [int(z) for z in np.argsort(-p, kind="stable") if p[z] >= self.threshold]
        have = np.zeros(obs.n_zones, dtype=int)
        for v in obs.vehicles:
            have[v.zone] += 1                                 # busy vehicles count at their destination
        idle = [v for v in obs.vehicles if v.status is VehicleStatus.AVAILABLE and v.zone not in alerted]
        orders = []
        for z in alerted:
            while have[z] < self.units and idle:
                v = min(idle, key=lambda v: (obs.travel.travel_time(v.zone, z), v.vehicle_id))
                idle.remove(v)
                have[v.zone] -= 1
                have[z] += 1
                orders.append(RepositionOrder(v.vehicle_id, z))
        return orders


def make_warning_policy(kind: str, estimator: ShockProbabilityEstimator, params: dict | None = None):
    """``params``: the parameter block for ``kind`` (default: from the frozen config).  Passing
    ``params`` is only for tuning and tests."""
    if params is None:
        params = load_frozen()["RiskHeuristic" if kind == "RiskHeuristic" else "mixture"]
    if kind == "RiskHeuristic":
        return RiskHeuristicPolicy(estimator, **params)
    from evaluation.suite import make_policy
    if kind == "A2":
        pol = make_policy("A1")                               # frozen A1 v1
    elif kind == "Nominal_warn":
        pol = make_policy("NominalPlanner")
    else:
        raise KeyError(f"unknown warning policy {kind!r}")
    pol.name = kind
    pol.belief = WarningMixtureBelief(pol.belief, estimator, MixtureParams(**params),
                                      base_move_cost=pol.coordinator.cfg.move_cost)
    return pol


class WarningHarness:
    """Simulator-side adapter.  It owns the pre-generated signals and hands the wrapped policy only a
    :class:`WarningObservation` for the current step.  It also records the executed moves."""

    def __init__(self, policy, signals: WarningSignals | None = None) -> None:
        self.policy = policy
        self.signals = signals
        self.name = policy.name
        self.moves: list[tuple[int, int, int, int]] = []      # (step, vehicle, from_zone, to_zone)
        if hasattr(policy, "bind_oracle"):
            self.bind_oracle = policy.bind_oracle

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        self.moves = []
        return self.policy.initial_allocation(fleet_size, n_zones)

    def _receiver(self):
        for target in (self.policy, getattr(self.policy, "belief", None)):
            if hasattr(target, "observe_warning"):
                return target
        return None

    def reposition(self, obs: StepObservation) -> list[RepositionOrder]:
        target = self._receiver()
        if target is not None and self.signals is not None:
            target.observe_warning(self.signals.observation(obs.step))
        orders = self.policy.reposition(obs)
        zone = {v.vehicle_id: v.zone for v in obs.vehicles}
        self.moves += [(obs.step, o.vehicle_id, zone[o.vehicle_id], o.target_zone)
                       for o in orders if zone[o.vehicle_id] != o.target_zone]
        return orders

    def episode_stats(self) -> dict:
        return self.policy.episode_stats() if hasattr(self.policy, "episode_stats") else {}
