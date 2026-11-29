"""dispatch_feasible_only: True (default) vs False (Day-1 behaviour)."""
from environment.simulation import RequestState
from tests.helpers import make_sim_cfg, one_hot_policy, scripted_trace

# vehicle at zone A(0); request in zone F(5): travel A->F = 6 > max_wait 4.


def test_default_is_feasible_only():
    from environment.simulation import SimConfig
    assert SimConfig().dispatch_feasible_only is True


def test_infeasible_request_expires_when_feasible_only():
    trace = scripted_trace(30, {(0, 5): 1})
    sim = make_sim_cfg(trace, fleet_size=1, max_wait=4, dispatch_feasible_only=True)
    res = sim.run(one_hot_policy([0], "none"))
    assert res.requests[0].state is RequestState.UNMET
    assert res.dispatch_trips == 0


def test_infeasible_request_served_late_when_not_feasible_only():
    trace = scripted_trace(30, {(0, 5): 1})
    sim = make_sim_cfg(trace, fleet_size=1, max_wait=4, dispatch_feasible_only=False)
    res = sim.run(one_hot_policy([0], "none"))
    r = res.requests[0]
    assert r.state is RequestState.SERVED and r.response_time == 6 > 4


def test_feasible_only_waits_for_nearer_vehicle():
    # two vehicles: A(0) far, C(2)->F(5) is 3 away; request in F must go to the C vehicle.
    trace = scripted_trace(30, {(0, 5): 1})
    sim = make_sim_cfg(trace, fleet_size=2, max_wait=4, dispatch_feasible_only=True)
    res = sim.run(one_hot_policy([0, 2], "none"))
    r = res.requests[0]
    assert r.state is RequestState.SERVED and r.response_time == 3
    assert sim.vehicles[r.vehicle_id].home_zone == 2


def test_feasible_only_reachable_request_unchanged():
    trace = scripted_trace(30, {(0, 1): 1})   # A->B = 3 <= 4
    for flag in (True, False):
        sim = make_sim_cfg(trace, fleet_size=1, max_wait=4, dispatch_feasible_only=flag)
        res = sim.run(one_hot_policy([0], "none"))
        assert res.requests[0].state is RequestState.SERVED


def test_expired_last_step_public_accessor():
    trace = scripted_trace(30, {(0, 5): 1})
    sim = make_sim_cfg(trace, fleet_size=1, max_wait=2, dispatch_feasible_only=True)
    sim.reset([1, 0, 0, 0, 0, 0, 0, 0])
    total = 0
    while not sim.done:
        sim.begin_step()
        total += int(sim.expired_last_step().sum())
        sim.end_step([])
    assert total == 1
