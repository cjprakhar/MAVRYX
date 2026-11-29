"""Coordinator, bids, leak guard (Stage A/B tests)."""
from __future__ import annotations

import numpy as np
import pytest

from agents.planner_policy import NominalPlannerPolicy, OraclePolicy, PlannerPolicy
from environment.policy import StepObservation, VehicleStatus, VehicleView
from environment.simulation import SimConfig, Simulator
from environment.travel_matrix import TravelMatrix
from forecasting.belief import K_MAX, NominalBelief, OracleBelief
from optimization.bidding import (assert_nonincreasing, marginal_values, pending_credit,
                                  point_mass, poisson_pmf, survival)
from optimization.coordinator import Coordinator, CoordinatorConfig, SolverError
from tests.helpers import make_sim, scripted_trace

Z = 8
TM = TravelMatrix()


def make_obs(vehicles, step=10, pending=None, deadlines=None):
    pend = np.zeros(Z, dtype=int) if pending is None else np.asarray(pending)
    return StepObservation(
        step=step, horizon=200, vehicles=tuple(vehicles), pending_by_zone=pend,
        arrivals_by_zone=np.zeros(Z, dtype=int), past_arrivals=np.zeros((step + 1, Z), dtype=int),
        enroute_by_zone=np.zeros(Z, dtype=int), travel=TM,
        pending_deadlines=deadlines if deadlines is not None else tuple(() for _ in range(Z)))


def V(i, zone, status=VehicleStatus.AVAILABLE, free=0, home=None):
    return VehicleView(i, zone, status, zone if home is None else home, free)


def deterministic_values(rates_by_zone, H=6, n_units=10):
    """Point-mass demand: zone z has rates_by_zone[z] requests every step."""
    pmf = np.zeros((Z, H, K_MAX + 1))
    for z in range(Z):
        for h in range(H):
            pmf[z, h] = point_mass(int(rates_by_zone[z]), K_MAX)
    return marginal_values(pmf, H, n_units)


# ---------------------------------------------------------------------------------- bids
def test_bids_nonincreasing_and_valid_probabilities():
    for lam in (0.0, 0.3, 2.0, 15.0):
        pm = poisson_pmf(lam, K_MAX)
        assert pm.sum() == pytest.approx(1.0) and np.all(pm >= 0)
        s = survival(pm, 30)
        assert np.all(np.diff(s) <= 1e-12) and np.all((s >= 0) & (s <= 1))
    pmf = np.stack([[poisson_pmf(0.5 * (z + 1), K_MAX)] * 8 for z in range(Z)])
    vals = marginal_values(pmf, 6, 12)
    assert_nonincreasing(vals)
    with pytest.raises(AssertionError):
        assert_nonincreasing(np.array([[0.1, 0.2]]))


def test_bids_zero_demand():
    pmf = np.zeros((Z, 6, K_MAX + 1)); pmf[..., 0] = 1.0
    assert np.all(marginal_values(pmf, 6, 5) == 0)


def test_pending_credit_counted_once_at_latest_reachable_step():
    pc = pending_credit(((), (13, 11), (), (), (), (), (), ()), t0=10, horizon=6)
    assert pc[1].sum() == 2 and pc[1, 3] == 1 and pc[1, 1] == 1
    assert pending_credit(((9,),) + ((),) * 7, 10, 6).sum() == 0     # already expired


# ------------------------------------------------------------------------- coordinator core
def plan_for(vehicles, rates, **cfg):
    obs = make_obs(vehicles)
    c = Coordinator(CoordinatorConfig(backend="networkx", **cfg))
    return obs, c, c.plan(obs, deterministic_values(rates))


def test_moves_toward_concentrated_known_demand():
    # 6 idle units spread out, deterministic demand of 4/step in zone E (index 4) only
    vehicles = [V(i, z) for i, z in enumerate([0, 1, 2, 3, 5, 6])]
    rates = [0] * Z; rates[4] = 4
    obs, c, plan = plan_for(vehicles, rates)
    assert not plan.fallback and plan.status == "optimal"
    assert len(plan.orders) >= 3 and all(o.target_zone == 4 for o in plan.orders)


def test_symmetric_demand_moves_almost_nothing():
    vehicles = [V(i, z) for i, z in enumerate(range(Z))]       # one unit per zone
    obs, c, plan = plan_for(vehicles, [1] * Z)
    assert len(plan.orders) == 0


def test_orders_only_available_and_vehicle_conservation():
    vehicles = [V(0, 0), V(1, 1), V(2, 4, VehicleStatus.SERVING, free=12),
                V(3, 5, VehicleStatus.TRAVELLING, free=13), V(4, 2)]
    rates = [0] * Z; rates[6] = 3
    obs, c, plan = plan_for(vehicles, rates)
    ids = [o.vehicle_id for o in plan.orders]
    assert set(ids) <= {0, 1, 4}                      # never the SERVING/TRAVELLING ones
    assert len(ids) == len(set(ids))                  # no duplicate orders
    from optimization.coordinator import build_network
    net = build_network(obs, deterministic_values(rates), c.cfg)
    assert net.supply[-1] == -5 and sum(net.supply) == 0   # all 5 vehicles are supply (conserved)


def test_flows_nonnegative_within_capacity():
    from optimization.coordinator import _solve_networkx, build_network
    obs = make_obs([V(i, i % Z) for i in range(10)])
    rates = [1] * Z; rates[2] = 5
    net = build_network(obs, deterministic_values(rates), CoordinatorConfig())
    flow = _solve_networkx(net)
    assert all(0 <= f <= cap for f, cap in zip(flow, net.caps))
    inflow = np.zeros(net.n_nodes); outflow = np.zeros(net.n_nodes)
    for f, u, v in zip(flow, net.tails, net.heads):
        outflow[u] += f; inflow[v] += f
    assert np.array_equal(outflow - inflow, np.array(net.supply))      # flow conservation


def test_no_recall_busy_vehicle_is_fixed_supply_not_reassigned():
    v_busy = V(7, 3, VehicleStatus.SERVING, free=14)
    rates = [0] * Z; rates[0] = 5
    obs, c, plan = plan_for([v_busy, V(1, 5)], rates)
    assert all(o.vehicle_id != 7 for o in plan.orders)


def test_deterministic_plans():
    vehicles = [V(i, z) for i, z in enumerate([0, 0, 1, 1, 2, 5, 6, 7])]
    rates = [0] * Z; rates[4] = 3; rates[3] = 2
    a = plan_for(vehicles, rates)[2].orders
    b = plan_for(vehicles, rates)[2].orders
    assert a == b


def test_prices_are_labelled_approximate_and_nonnegative():
    vehicles = [V(i, z) for i, z in enumerate([0, 1, 2, 3])]
    rates = [0] * Z; rates[4] = 4
    plan = plan_for(vehicles, rates)[2]
    assert plan.prices.shape == (Z,) and np.all(plan.prices >= 0) and plan.prices[4] > 0


def test_solver_failure_falls_back_and_is_counted():
    def bad(_net):
        raise SolverError("boom")
    c = Coordinator(CoordinatorConfig(), solver=bad)
    obs = make_obs([V(0, 0), V(1, 1), V(2, 2)])
    rates = [0] * Z; rates[4] = 5
    plan = c.plan(obs, deterministic_values(rates))
    assert plan.fallback and c.n_fallbacks == 1 and c.n_solves == 1
    assert all(o.vehicle_id in (0, 1, 2) for o in plan.orders)
    assert len(plan.orders) >= 1                        # greedy still repositions toward demand


def test_time_budget_exceeded_counts_as_fallback():
    import time

    def slow(net):
        time.sleep(0.02)
        from optimization.coordinator import _solve_networkx
        return _solve_networkx(net)
    c = Coordinator(CoordinatorConfig(time_budget_s=0.001), solver=slow)
    plan = c.plan(make_obs([V(0, 0)]), deterministic_values([0] * Z))
    assert plan.fallback and c.n_fallbacks == 1


@pytest.mark.skipif(not __import__("optimization.coordinator", fromlist=["x"]).ortools_available(),
                    reason="OR-Tools native library unavailable/blocked in this environment")
def test_ortools_backend_matches_networkx():       # pragma: no cover - skipped here
    from optimization.coordinator import _solve_networkx, _solve_ortools, build_network
    obs = make_obs([V(i, i % Z) for i in range(10)])
    net = build_network(obs, deterministic_values([1] * Z), CoordinatorConfig())
    cost = lambda f: sum(a * b for a, b in zip(f, net.costs))
    assert cost(_solve_ortools(net)) == cost(_solve_networkx(net))


# -------------------------------------------------------------------------------- leak guard
def test_observation_has_no_future_fields():
    names = set(StepObservation.__dataclass_fields__)
    assert not any("future" in n or "forecast" in n or "trace" in n or "rate" in n for n in names)
    sim = make_sim(scripted_trace(20, {(5, 2): 3}), fleet=2)
    sim.reset([1, 1, 0, 0, 0, 0, 0, 0])
    obs = sim.begin_step()                              # step 0
    assert obs.past_arrivals.shape[0] == 1              # only the present step is visible


def test_nonoracle_policy_cannot_see_the_future():
    """Orders up to step s must be identical when only the demand AFTER s changes."""
    base = np.zeros((60, Z), dtype=np.int64); base[:, 4] = 1
    alt = base.copy(); alt[40:, 2] = 9                   # future-only change
    from environment.demand_generator import DemandTrace
    logs = []
    for counts in (base, alt):
        tr = DemandTrace(counts, counts.astype(float), None)
        sim = Simulator(SimConfig(fleet_size=6), tr)
        pol = NominalPlannerPolicy()
        sim.reset(pol.initial_allocation(6, Z))
        orders = []
        while not sim.done and sim.t < 40:
            obs = sim.begin_step()
            o = pol.reposition(obs); orders.append(tuple(o)); sim.end_step(o)
        logs.append(orders)
    assert logs[0] == logs[1]


def test_nonoracle_policies_have_no_oracle_hook_and_oracle_does():
    assert not hasattr(NominalPlannerPolicy(), "bind_oracle")
    assert hasattr(OraclePolicy(), "bind_oracle")
    with pytest.raises(RuntimeError):
        OracleBelief().step_pmfs(make_obs([V(0, 0)]), 3)          # unbound oracle is unusable


def test_oracle_belief_reads_true_future():
    tr = scripted_trace(30, {(12, 3): 4})
    ob = OracleBelief(); ob.bind(tr)
    pm = ob.step_pmfs(make_obs([V(0, 0)], step=10), 4)
    assert pm[3, 1, 4] == 1.0                             # step 12 = t0 + 2


# ------------------------------------------------------------------------ determinism/identity
def test_planner_trajectories_reproducible():
    from evaluation.experiments import default_scenario, run_episode
    sc = default_scenario().with_horizon(60)
    r1 = run_episode(NominalPlannerPolicy(), sc, 3)
    r2 = run_episode(NominalPlannerPolicy(), sc, 3)
    assert r1.result.history.equals(r2.result.history)


@pytest.mark.parametrize("make", [lambda: NominalPlannerPolicy(), lambda: OraclePolicy()])
def test_total_identity_for_planner_policies(make):
    from evaluation.experiments import default_scenario, run_episode
    m = run_episode(make(), default_scenario().with_horizon(80), 1).metrics
    assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
    assert m["solver_fallbacks"] == 0


# ------------------------------------------------------------------ Day 3: explicit backend
def test_backend_explicit_unknown_raises():
    with pytest.raises(ValueError):
        Coordinator(CoordinatorConfig(backend="nope"))


def test_unavailable_ortools_raises_not_silent(monkeypatch):
    import optimization.coordinator as oc
    from optimization.coordinator import BackendUnavailableError
    monkeypatch.setattr(oc, "ortools_available", lambda: False)
    with pytest.raises(BackendUnavailableError):
        oc.Coordinator(CoordinatorConfig(backend="ortools"))
    assert oc.Coordinator(CoordinatorConfig(backend="networkx")).backend == "networkx"


def test_backend_recorded_in_episode_metrics():
    from evaluation.experiments import default_scenario, run_episode
    m = run_episode(NominalPlannerPolicy(), default_scenario().with_horizon(30), 0).metrics
    assert m["solver_backend"] in ("ortools", "networkx") and m["solver_version"] and m["python_version"]
