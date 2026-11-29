"""Generic belief-driven planner policy: belief -> marginal-value bids -> min-cost flow.

``PlannerPolicy`` is the single planner shared by every comparator: the Oracle, the Nominal
planner (A1-lite) and the full A1 differ ONLY in the belief provider they are given.  It
implements :class:`environment.policy.AllocationPolicy`.

Initial allocation = the same historical-share apportionment as A0 (all policies start from the
same layout).  Planner policies do not return home; the coordinator decides every move.
"""
from __future__ import annotations

import numpy as np

from environment.demand_generator import DEFAULT_BASE_RATES
from environment.policy import RepositionOrder, StepObservation, VehicleStatus, largest_remainder
from optimization.bidding import marginal_values, pending_credit
from optimization.coordinator import Coordinator, CoordinatorConfig


class PlannerPolicy:
    def __init__(self, belief, coordinator_cfg: CoordinatorConfig | None = None,
                 name: str = "planner", historical_shares=DEFAULT_BASE_RATES) -> None:
        self.belief = belief
        self.coordinator = Coordinator(coordinator_cfg or CoordinatorConfig())
        self.name = name
        self.shares = np.asarray(historical_shares, dtype=float)
        self.last_plan = None
        self.price_log: list[np.ndarray] = []

    @property
    def horizon(self) -> int:
        return self.coordinator.cfg.horizon

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        self.belief.reset(n_zones)
        self.coordinator.reset_stats()
        self.price_log = []
        return largest_remainder(self.shares, fleet_size)

    def bids(self, obs: StepObservation) -> np.ndarray:
        H = self.horizon
        pmf = self.belief.step_pmfs(obs, H)
        pend = pending_credit(obs.pending_deadlines, obs.step, H)
        return marginal_values(pmf, H, len(obs.vehicles), pend)

    def reposition(self, obs: StepObservation) -> list[RepositionOrder]:
        self.belief.update(obs)
        mcf = getattr(self.belief, "move_cost_factor", None)
        mc = None if mcf is None else self.coordinator.cfg.move_cost * mcf(obs.step)
        plan = self.coordinator.plan(obs, self.bids(obs), mc)
        self.last_plan = plan
        self.price_log.append(plan.prices)
        return plan.orders

    def episode_stats(self) -> dict:
        c = self.coordinator
        st = np.asarray(c.solve_times) if c.solve_times else np.zeros(1)
        import sys
        out = {"solver_backend": c.backend, "solver_version": c.version,
               "python_version": sys.version.split()[0], "n_solves": c.n_solves, "solver_fallbacks": c.n_fallbacks,
               "solve_time_mean": float(st.mean()), "solve_time_max": float(st.max())}
        if hasattr(self.belief, "episode_stats"):
            out.update(self.belief.episode_stats())
        return out


class OraclePolicy(PlannerPolicy):
    """Clairvoyant benchmark: coordinator + OracleBelief (true future counts)."""

    def __init__(self, coordinator_cfg: CoordinatorConfig | None = None, name: str = "Oracle",
                 **kw) -> None:
        from forecasting.belief import OracleBelief
        super().__init__(OracleBelief(), coordinator_cfg, name, **kw)

    def bind_oracle(self, trace) -> None:
        """Called by the harness with ``Simulator.oracle_demand_trace()`` (explicit oracle path)."""
        self.belief.bind(trace)


class CurrentRateOraclePolicy(OraclePolicy):
    """DIAGNOSTIC: perfect instantaneous detection (true current rate), no foresight."""

    def __init__(self, coordinator_cfg: CoordinatorConfig | None = None, name: str = "CurrentRateOracle", **kw):
        from forecasting.belief import CurrentRateOracleBelief
        PlannerPolicy.__init__(self, CurrentRateOracleBelief(), coordinator_cfg, name, **kw)


class NominalPlannerPolicy(PlannerPolicy):
    """Stage B / A1-lite: coordinator + Poisson(sliding-window rate) beliefs."""

    def __init__(self, window: int = 20, coordinator_cfg: CoordinatorConfig | None = None,
                 name: str = "NominalPlanner", cd=None, **kw) -> None:
        from forecasting.belief import NominalBelief
        belief = NominalBelief(window=window)
        if cd is not None:                       # Nominal_cd: same planner + change detection
            from forecasting.change_detection import ChangeDetectionBelief
            belief = ChangeDetectionBelief(belief, cd)
        super().__init__(belief, coordinator_cfg, name, **kw)


class GreedyDemandPolicy:
    """Heuristic comparator: send idle units toward the zones with the highest recent demand.

    Target layout = fleet apportioned (largest remainder) to the mean demand of the last
    ``window`` steps (+ half the pending requests); idle vehicles in surplus zones are sent to
    the nearest deficit zone.  No forecasting model, no uncertainty, no optimisation.
    """

    def __init__(self, window: int = 10, name: str = "GreedyDemand",
                 historical_shares=DEFAULT_BASE_RATES) -> None:
        self.window = window
        self.name = name
        self.shares = np.asarray(historical_shares, dtype=float)

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        return largest_remainder(self.shares, fleet_size)

    def reposition(self, obs: StepObservation) -> list[RepositionOrder]:
        past = obs.past_arrivals
        recent = past[-self.window:].mean(axis=0) if len(past) else self.shares
        w = np.asarray(recent, dtype=float) + 0.5 * obs.pending_by_zone + 1e-6
        target = np.asarray(largest_remainder(w, len(obs.vehicles)))
        have = np.zeros(obs.n_zones, dtype=int)
        for v in obs.vehicles:
            have[v.zone] += 1                         # busy vehicles counted at destination
        deficit = np.maximum(target - have, 0)
        idle = sorted((v for v in obs.vehicles if v.status is VehicleStatus.AVAILABLE),
                      key=lambda v: v.vehicle_id)
        surplus_left = {z: int(max(have[z] - target[z], 0)) for z in range(obs.n_zones)}
        orders = []
        for v in idle:
            if surplus_left.get(v.zone, 0) <= 0:
                continue
            cands = [z for z in range(obs.n_zones) if deficit[z] > 0]
            if not cands:
                break
            z = min(cands, key=lambda z: (obs.travel.travel_time(v.zone, z), z))
            deficit[z] -= 1
            surplus_left[v.zone] -= 1
            orders.append(RepositionOrder(v.vehicle_id, z))
        return orders
