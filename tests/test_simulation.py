"""Tests 9-12, 14-17, 19: simulator behaviour, dispatch fairness, A0, sanity."""
import numpy as np
import pytest

from environment.policy import RepositionOrder, VehicleStatus
from environment.simulation import InvalidOrderError, RequestState
from evaluation.baseline import A0Policy
from evaluation.experiments import default_scenario, make_trace, run_episode
from evaluation.metrics import compute_metrics
from tests.helpers import make_sim, one_hot_policy, scripted_trace

TT = make_sim(scripted_trace(1, {})).config.travel.travel_time


# 9
def test_vehicle_never_serves_simultaneous_requests():
    # one vehicle, two requests at once -> only one is served
    sim = make_sim(scripted_trace(10, {(0, 0): 2}), fleet=1, max_wait=2)
    res = sim.run(one_hot_policy([0]))
    served = [r for r in res.requests if r.state is RequestState.SERVED]
    assert len(served) == 1 and sum(r.state is RequestState.UNMET for r in res.requests) == 1


def test_no_overlapping_service_intervals_in_random_run():
    sc = default_scenario()
    rec = run_episode(A0Policy(), sc, 3)
    by_vehicle: dict[int, list[tuple[int, int]]] = {}
    for r in rec.result.requests:
        if r.state is RequestState.SERVED:
            by_vehicle.setdefault(r.vehicle_id, []).append(
                (r.assigned_step, r.scene_step + sc.sim.service_duration))
    for ivs in by_vehicle.values():
        ivs.sort()
        for (s1, e1), (s2, e2) in zip(ivs, ivs[1:]):
            assert s2 >= e1, "vehicle assigned a new request before finishing the previous one"


# 10
def test_vehicle_available_at_request_zone_after_service():
    d = TT(0, 3)
    sim = make_sim(scripted_trace(30, {(0, 3): 1}), fleet=1, service=3)
    sim.reset(one_hot_policy([0]).initial_allocation(1, 8))
    seen = {}
    for t in range(30):
        sim.begin_step()
        v = sim.vehicles[0]
        seen[t] = (v.status, v.zone)
        sim.end_step([])
    assert seen[0] == (VehicleStatus.TRAVELLING, 3)
    assert seen[d] == (VehicleStatus.SERVING, 3)
    assert seen[d + 2][0] is VehicleStatus.SERVING
    assert seen[d + 3] == (VehicleStatus.AVAILABLE, 3)       # free exactly at d + service
    req = sim.requests[0]
    assert req.response_time == d and req.waiting_time == 0


# 11
def test_deadline_expiry_counts_unmet():
    sim = make_sim(scripted_trace(20, {(0, 0): 2}), fleet=1, max_wait=2, service=10)
    res = sim.run(one_hot_policy([0]))
    unmet = [r for r in res.requests if r.state is RequestState.UNMET]
    assert len(unmet) == 1 and unmet[0].deadline_step == 2
    # still dispatchable AT the deadline step, expired the step after
    sim = make_sim(scripted_trace(20, {(0, 0): 2}), fleet=1, max_wait=2, service=2)
    res = sim.run(one_hot_policy([0]))          # vehicle frees at step 2 == deadline -> served
    assert all(r.state is RequestState.SERVED for r in res.requests)
    assert res.history["unmet_new"].sum() == 0


# 12
@pytest.mark.parametrize("fleet", [1, 5, 20, 60])
def test_total_identity_every_run(fleet):
    sc = default_scenario().with_fleet(fleet).with_horizon(120)
    for seed in range(3):
        m = run_episode(A0Policy(), sc, seed).metrics
        assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
        assert 0 <= m["vehicle_utilization"] <= 1
        assert all(m[k] >= 0 for k in ("requests_served", "unmet_demand", "pending_at_end", "units_moved"))
        assert sum(m["zone_unmet"].values()) == m["unmet_demand"]
        assert sum(m["zone_served"].values()) == m["requests_served"]


def test_pending_at_end_when_requests_arrive_last_step():
    res = make_sim(scripted_trace(5, {(4, 0): 3}), fleet=1, max_wait=4, service=3).run(
        one_hot_policy([1]))
    m = compute_metrics(res)
    assert m["requests_served"] == 1 and m["pending_at_end"] == 2 and m["unmet_demand"] == 0
    assert m["unmet_including_pending"] == 2


# 14
def test_dispatch_fairness_identical_traces_and_dispatch():
    sc = default_scenario()
    for seed in (1, 2):
        assert make_trace(sc, seed).fingerprint() == make_trace(sc, seed).fingerprint()

    class NoDispatchHack(A0Policy):          # extra "dispatch" must be ignored by the simulator
        def dispatch(self, *a, **k):
            raise AssertionError("policies must never dispatch")

    p_none = A0Policy(rebalance_mode="none")
    p_hack = NoDispatchHack(rebalance_mode="none", name="hack")
    a = run_episode(p_none, sc, 5).result.history
    b = run_episode(p_hack, sc, 5).result.history
    assert a.equals(b)
    # Different policies: same step-0 dispatches (before repositioning can matter)
    s1 = make_sim(make_trace(sc, 5), fleet=20); s1.reset(p_none.initial_allocation(20, 8)); s1.begin_step()
    s2 = make_sim(make_trace(sc, 5), fleet=20); s2.reset(A0Policy().initial_allocation(20, 8)); s2.begin_step()
    assert s1._step_dispatches == s2._step_dispatches


def test_dispatch_rule_nearest_with_deterministic_tiebreak():
    # vehicles in zones 0 and 4 (ids 0,1); request in zone 1 : travel(0,1)=3, travel(4,1)=3 -> lower vehicle id
    sim = make_sim(scripted_trace(5, {(0, 1): 1}), fleet=2)
    sim.reset([1, 0, 0, 0, 1, 0, 0, 0]); sim.begin_step()
    assert sim._step_dispatches == [(0, 0, 3)]
    # nearest wins even if higher id: request in zone 5, vehicles zone 0 (6) and zone 4 (3)
    sim = make_sim(scripted_trace(5, {(0, 5): 1}), fleet=2)
    sim.reset([1, 0, 0, 0, 1, 0, 0, 0]); sim.begin_step()
    assert sim._step_dispatches == [(1, 0, 3)]
    # co-located vehicle: travel time 0
    sim = make_sim(scripted_trace(5, {(0, 4): 1}), fleet=2)
    sim.reset([1, 0, 0, 0, 1, 0, 0, 0]); sim.begin_step()
    assert sim._step_dispatches == [(1, 0, 0)]


def test_earlier_request_served_first_on_equal_travel():
    # one vehicle; older request (step 0, zone 3) vs newer (step 1, zone 3): older first
    sim = make_sim(scripted_trace(8, {(0, 3): 1, (1, 3): 1}), fleet=1, max_wait=4, service=2)
    sim.run(one_hot_policy([3]))
    assert sim.requests[0].assigned_step == 0 and sim.requests[1].assigned_step == 2


# 15
def test_no_recall_rule():
    sim = make_sim(scripted_trace(10, {(0, 3): 1}), fleet=2)
    sim.reset([1, 0, 0, 0, 0, 0, 0, 1]); sim.begin_step()      # vehicle 0 dispatched (to 3)
    assert sim.vehicles[0].status is VehicleStatus.TRAVELLING
    with pytest.raises(InvalidOrderError):
        sim.end_step([RepositionOrder(0, 5)])                    # travelling: cannot redirect
    sim.end_step([RepositionOrder(1, 4)])                        # vehicle 1 is AVAILABLE: ok
    sim.begin_step()
    assert sim.vehicles[1].status is VehicleStatus.TRAVELLING     # repositioning
    with pytest.raises(InvalidOrderError):
        sim.end_step([RepositionOrder(1, 0)])                    # cannot recall a repositioning unit
    # serving vehicle also refused
    sim = make_sim(scripted_trace(10, {(0, 0): 1}), fleet=1, service=5)
    sim.reset([1] + [0] * 7); sim.begin_step()
    assert sim.vehicles[0].status is VehicleStatus.SERVING
    with pytest.raises(InvalidOrderError):
        sim.end_step([RepositionOrder(0, 2)])
    with pytest.raises(InvalidOrderError):
        sim.end_step([RepositionOrder(0, 99)])


def test_travelling_vehicle_not_dispatched_again():
    sim = make_sim(scripted_trace(14, {(0, 3): 1, (1, 3): 1}), fleet=1, max_wait=8, service=3)
    res = sim.run(one_hot_policy([0]))
    assert [r.state for r in res.requests] == [RequestState.SERVED, RequestState.SERVED]
    assert res.requests[1].assigned_step >= res.requests[0].scene_step + 3


# 16
def test_return_home_vs_none():
    # vehicle 0 home=zone 0, vehicle 1 home=zone 1; request in zone 6 served by someone
    trace = scripted_trace(40, {(0, 6): 1})
    out = {}
    for mode in ("return_home", "none"):
        pol = one_hot_policy([0, 1], mode)
        sim = make_sim(trace, fleet=2, max_wait=10)   # feasible under dispatch_feasible_only
        res = sim.run(pol)
        served = res.requests[0]
        v = sim.vehicles[served.vehicle_id]
        out[mode] = (v.zone, v.home_zone, v.status, res.reposition_trips)
    z, home, st, trips = out["return_home"]
    assert z == home and st is VehicleStatus.AVAILABLE and trips == 1
    z, home, st, trips = out["none"]
    assert z == 6 != home and trips == 0


def test_return_home_counts_toward_units_moved():
    trace = scripted_trace(40, {(0, 6): 1})
    m_home = compute_metrics(make_sim(trace, fleet=2, max_wait=10).run(one_hot_policy([0, 1], "return_home")))
    m_none = compute_metrics(make_sim(trace, fleet=2, max_wait=10).run(one_hot_policy([0, 1], "none")))
    assert m_home["units_moved"] == m_none["units_moved"] + 1
    assert m_home["reposition_trips"] == 1 and m_none["reposition_trips"] == 0


# 17
def test_determinism_repeated_runs_identical():
    sc = default_scenario()
    runs = [run_episode(A0Policy(), sc, 9) for _ in range(2)]
    assert runs[0].result.history.equals(runs[1].result.history)
    assert runs[0].metrics == runs[1].metrics


# 19
def test_sanity_huge_and_tiny_fleet():
    sc = default_scenario()
    huge = [run_episode(A0Policy(), sc.with_fleet(100), s).metrics["unmet_including_pending"] for s in range(3)]
    tiny = [run_episode(A0Policy(), sc.with_fleet(1), s).metrics for s in range(3)]
    assert max(huge) == 0
    assert all(m["unmet_including_pending"] / m["total_requests"] > 0.5 for m in tiny)


def test_noshock_unmet_near_zero_and_shock_raises_it():
    sc = default_scenario()
    quiet = np.mean([run_episode(A0Policy(), sc.without_shocks(), s).metrics["unmet_including_pending"]
                     for s in range(5)])
    shock = np.mean([run_episode(A0Policy(), sc, s).metrics["unmet_including_pending"] for s in range(5)])
    assert quiet <= 1.0 and shock > 10 * max(quiet, 1.0)


def test_oracle_hook_exposes_full_trace_but_observation_does_not():
    sc = default_scenario()
    tr = make_trace(sc, 2)
    sim = make_sim(tr, fleet=20)
    assert sim.oracle_demand_trace() is tr
    sim.reset(A0Policy().initial_allocation(20, 8))
    obs = sim.begin_step()
    assert obs.past_arrivals.shape == (1, 8) and obs.step == 0

