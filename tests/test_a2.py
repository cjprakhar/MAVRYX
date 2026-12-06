"""Day 4, Stage 3: A2, Nominal_warn, RiskHeuristic."""
from __future__ import annotations

import numpy as np
import pytest

from earlywarn.config import preset
from earlywarn.estimator import H
from earlywarn.evaluate import count_unnecessary, episode_row, run_job, surge_mask
from earlywarn.policies import (RiskHeuristicPolicy, WarningHarness, load_estimator, make_warning_policy)
from earlywarn.signals import WarningObservation, generate_warnings
from environment.policy import VehicleStatus
from environment.simulation import Simulator
from evaluation.experiments import make_trace, run_episode
from evaluation.scenarios import tuning
from evaluation.suite import make_policy

MIX = dict(strength=1.0, threshold=0.05, amp_scale=1.0, alert_move_cost=0.1, persist=5)
RISK = dict(threshold=0.1, units=4, persist=5)
KINDS = ("A2", "Nominal_warn", "RiskHeuristic")


def short(h=110):
    return tuning().with_horizon(h)


def build(kind):
    return make_warning_policy(kind, load_estimator("clean", 5), RISK if kind == "RiskHeuristic" else MIX)


class Recorder:
    """Wraps a policy and keeps every order list and warning observation handed to it."""

    def __init__(self, inner):
        self.inner, self.name = inner, inner.name
        self.orders, self.obs = [], []

    def initial_allocation(self, *a):
        return self.inner.initial_allocation(*a)

    def reposition(self, obs):
        o = self.inner.reposition(obs)
        self.obs.append(obs)
        self.orders.append(list(o))
        return o


@pytest.mark.parametrize("kind", KINDS)
def test_available_only_moves_conservation_and_backend(kind):
    sc = short()
    sig = generate_warnings(sc.demand, 1000, preset("clean", 5))
    rec = Recorder(WarningHarness(build(kind), sig))
    r = run_episode(rec, sc, 1000)                 # simulator raises InvalidOrderError on a recall
    for obs, orders in zip(rec.obs, rec.orders):
        for o in orders:
            assert obs.vehicles[o.vehicle_id].status is VehicleStatus.AVAILABLE
    m = r.metrics
    assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
    assert sum(map(len, rec.orders)) > 0
    if kind != "RiskHeuristic":
        s = rec.inner.episode_stats()
        assert s["solver_backend"] in ("networkx", "ortools") and s["solver_version"] and s["alert_steps"] > 0


@pytest.mark.parametrize("kind,base", [("A2", "A1"), ("Nominal_warn", "NominalPlanner")])
def test_reduces_to_base_policy_without_signals_or_alerts(kind, base):
    sc = short()
    ref = Recorder(make_policy(base))
    run_episode(ref, sc, 1001)
    no_signals = Recorder(WarningHarness(build(kind), None))
    run_episode(no_signals, sc, 1001)
    assert no_signals.orders == ref.orders
    never = make_warning_policy(kind, load_estimator("clean", 5), {**MIX, "threshold": 1.01})
    silent = Recorder(WarningHarness(never, generate_warnings(sc.demand, 1001, preset("clean", 5))))
    run_episode(silent, sc, 1001)
    assert silent.orders == ref.orders


@pytest.mark.parametrize("kind", KINDS)
def test_policy_only_ever_receives_past_warning_values(kind):
    sc = short(60)
    sig = generate_warnings(sc.demand, 3, preset("moderate", 5))
    pol = build(kind)
    target = pol if kind == "RiskHeuristic" else pol.belief
    seen, orig = [], target.observe_warning
    target.observe_warning = lambda w: (seen.append(w), orig(w))
    run_episode(WarningHarness(pol, sig), sc, 3)
    assert [w.step for w in seen] == list(range(60))
    assert all(type(w) is WarningObservation and w.rain.shape == (w.step + 1, 8) and w.rain.base is None
               for w in seen)
    # nothing reachable from the policy holds the full signals, the shock schedule or the scenario
    stack, visited = [pol], set()
    while stack:
        o = stack.pop()
        if id(o) in visited:
            continue
        visited.add(id(o))
        assert type(o).__name__ not in ("WarningSignals", "Shock", "Scenario", "DemandConfig",
                                        "DemandTrace", "PrecursorTruth")
        if isinstance(o, dict):
            stack += list(o.values())
        elif isinstance(o, (list, tuple, set)):
            stack += list(o)
        elif hasattr(o, "__dict__") and not isinstance(o, type):
            stack += list(vars(o).values())


def test_mixture_belief_is_a_distribution_and_shifts_mass_up():
    sc = short(100)
    sig = generate_warnings(sc.demand, 1000, preset("clean", 5))
    pol = build("A2")
    sim = Simulator(sc.sim, make_trace(sc, 1000))
    sim.reset(pol.initial_allocation(20, 8))
    h = WarningHarness(pol, sig)
    for _ in range(100):
        obs = sim.begin_step()
        orders = h.reposition(obs)
        b = pol.belief
        pm, base = b.step_pmfs(obs, H), b.base.step_pmfs(obs, H)
        assert np.allclose(pm.sum(axis=2), 1.0) and np.all(pm >= -1e-12)
        k = np.arange(pm.shape[2])
        up = b.pi > 0
        assert np.allclose(pm[~up], base[~up])
        mean_shock = np.repeat((b.shocked @ k)[:, None], H, axis=1)
        expect = (1 - b.pi) * (base @ k) + b.pi * mean_shock
        assert np.allclose((pm @ k)[up], expect[up])
        sim.end_step(orders)
    assert pol.belief.n_alert_steps > 0


def test_persisted_alert_is_shifted_in_time():
    from earlywarn.belief import AlertTracker

    class Fake:
        def __init__(self):
            self.calls = 0

        def predict(self, obs):
            self.calls += 1
            c = np.zeros((8, H))
            if self.calls == 1:
                c[0, 3:] = 0.9                 # onset expected 4 steps ahead
            return c

    class W:
        def __init__(self, step):
            self.step = step

    tr = AlertTracker(Fake(), persist=3)
    out = []
    for t in range(6):
        tr.observe(W(t))
        out.append(tr.update(t, 8)[0].copy())
    assert out[1].tolist() == [0, 0, .9, .9, .9, .9]
    assert out[3].tolist() == [.9] * H
    assert out[4].max() == 0                    # older than persist
    with pytest.raises(ValueError):
        tr.update(9, 8)                         # stale observation


def test_unnecessary_moves_definition():
    m = surge_mask(tuning())
    assert m[80, 4] and not m[79, 4] and m[199, 2] and not m[:, 0].any()
    moves = [(73, 0, 0, 4), (74, 1, 0, 4), (100, 2, 4, 0)]
    assert count_unnecessary(moves, m) == 2     # step 73 is 7 steps early; zone A never surges


def test_job_runner_same_demand_for_all_policies():
    sc = short(90)
    a = run_job(sc, 1002, ("A0_none", "-", -1))
    b = run_job(sc, 1002, ("RiskHeuristic", "clean", 5), params=RISK)
    assert a["total_requests"] == b["total_requests"] and a["unnecessary_moves"] == 0
    assert b["unnecessary_moves"] <= b["reposition_trips"]
